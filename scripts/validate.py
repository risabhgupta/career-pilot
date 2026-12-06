#!/usr/bin/env python3
"""Validate the repo: bot/routine/candidate schemas, skill frontmatter (Agent Skills spec),
cross-references, placeholder syntax, and the personal-data scan. Exit 1 on any error."""
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parent.parent
errors = []


def err(msg):
    errors.append(msg)
    print("ERROR", msg)


def load_schema(name):
    return json.loads((ROOT / "schemas" / name).read_text())


schemas = {n: load_schema(n) for n in ("bot.schema.json", "routine.schema.json", "candidate_profile.schema.json",
                                       "cv_version.schema.json", "application_policy.schema.json")}
registry = Registry().with_resources(
    [(s["$id"], Resource.from_contents(s)) for s in schemas.values()]
    + [(n, Resource.from_contents(s)) for n, s in schemas.items()]
)


def check(instance, schema_name, where):
    sch = schemas[schema_name]
    for e in Draft202012Validator(sch, registry=registry).iter_errors(instance):
        err(f"{where}: {'/'.join(map(str, e.path)) or '<root>'}: {e.message}")


NAME_RX = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
PLACEHOLDER_RX = re.compile(r"\{\{\s*([^}]*)\s*\}\}")

# skills
skills = {}
for sk in sorted((ROOT / "skills").iterdir()):
    if not sk.is_dir():
        continue
    md = sk / "SKILL.md"
    if not md.exists():
        err(f"{sk.name}: missing SKILL.md")
        continue
    text = md.read_text()
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        err(f"{md}: missing YAML frontmatter")
        continue
    fm = yaml.safe_load(m.group(1)) or {}
    name, desc = fm.get("name"), fm.get("description")
    if not isinstance(name, str) or not NAME_RX.match(name) or len(name) > 64 or "--" in name:
        err(f"{md}: invalid name {name!r}")
    elif name != sk.name:
        err(f"{md}: name {name!r} must match folder {sk.name!r}")
    if not isinstance(desc, str) or not (1 <= len(desc) <= 1024):
        err(f"{md}: description must be 1-1024 chars")
    if "compatibility" in fm and len(str(fm["compatibility"])) > 500:
        err(f"{md}: compatibility > 500 chars")
    if len(text.splitlines()) > 500:
        err(f"{md}: keep SKILL.md under 500 lines; move detail to references/")
    skills[sk.name] = fm
print(f"skills ok: {', '.join(skills)}")

# bots
for bot_dir in sorted((ROOT / "bots").iterdir()):
    by = bot_dir / "bot.yaml"
    if not by.exists():
        continue
    bot = yaml.safe_load(by.read_text())
    check(bot, "bot.schema.json", str(by.relative_to(ROOT)))
    if bot.get("id") != bot_dir.name:
        err(f"{by}: id must equal folder name")
    for s in bot.get("skills", []):
        if s not in skills:
            err(f"{by}: unknown skill {s}")
    for key in ("routines", "knowledge", "templates"):
        for rel in bot.get(key, []):
            p = bot_dir / rel
            if not p.exists():
                err(f"{by}: {key} path missing: {rel}")
    for rel in bot.get("routines", []):
        p = bot_dir / rel
        if p.exists():
            r = yaml.safe_load(p.read_text())
            check(r, "routine.schema.json", str(p.relative_to(ROOT)))
            if r.get("bot") != bot["id"]:
                err(f"{p}: bot must be {bot['id']}")
            for s in r.get("skills", []):
                if s not in skills:
                    err(f"{p}: unknown skill {s}")
            known = set(r.get("parameters", {})) | set(bot.get("parameters", {}))
            for ph in PLACEHOLDER_RX.findall(p.read_text()):
                if ph.strip() not in known:
                    err(f"{p}: placeholder {{{{{ph}}}}} not declared in routine or bot parameters")
    for t in bot_dir.glob("templates/*.yaml"):
        check(yaml.safe_load(t.read_text()), "candidate_profile.schema.json", str(t.relative_to(ROOT)))
    # v0.2.0 added cv_version.schema.json but nothing validated the example against it
    for t in bot_dir.glob("config_examples/cv_versions*.yaml"):
        check(yaml.safe_load(t.read_text()), "cv_version.schema.json", str(t.relative_to(ROOT)))
    for t in bot_dir.glob("config_examples/application_policy*.yaml"):
        check(yaml.safe_load(t.read_text()), "application_policy.schema.json", str(t.relative_to(ROOT)))
    print(f"bot ok: {bot['id']}")

# placeholders must be snake_case everywhere
for f in ROOT.rglob("*"):
    if f.is_file() and f.suffix in (".md", ".yaml", ".yml") and ".git" not in f.parts and "local" not in f.parts:
        for ph in PLACEHOLDER_RX.findall(f.read_text(errors="ignore")):
            if not re.fullmatch(r"[a-z][a-z0-9_]*", ph.strip()):
                err(f"{f.relative_to(ROOT)}: bad placeholder {{{{{ph}}}}}")

# personal-data scan
rc = subprocess.run([sys.executable, str(ROOT / "scripts" / "pii_scan.py"), str(ROOT)]).returncode
if rc:
    err("pii_scan reported findings")

print("\nVALIDATION", "FAILED" if errors else "PASSED", f"({len(errors)} error(s))")
sys.exit(1 if errors else 0)
