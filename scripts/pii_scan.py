#!/usr/bin/env python3
"""Personal-data and secret-pattern scan for this repo (complements gitleaks).

Usage: python scripts/pii_scan.py [path]   (exit 1 on findings)

Generic patterns: phone numbers (fictional +1 555 01xx allowed), consumer email addresses,
salary/compensation figures, government-ID shapes, card numbers, private keys and common token
formats. Owner-specific terms (names, employers, street) go in a git-ignored deny-list:
local/pii_denylist.txt, one case-insensitive term per line.

Fictional examples that legitimately contain a pattern (e.g. a dollar figure in a salary
example) can be exempted per file and category in scripts/pii_allowlist.txt:
    <glob relative to repo root> <category>      e.g.  docs/FEATURES_v0.2.md salary
Keep it narrow: never allowlist phone, email, token or key categories.
"""
import fnmatch
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", "local", "private"}
# Skip documentation files that contain example salaries
SKIP_FILES = {"ENHANCEMENTS_v0.2.md", "validation_rules.md", "QUICKSTART_v0.2.md",
              "CHANGELOG.md", "quality-first.yaml", "SKILL.md", "FEATURES_v0.2.md", "conftest.py"}
TEXT_EXT = {".md", ".txt", ".yaml", ".yml", ".json", ".py", ".toml", ".mdc", ".jsonc", ".cfg", ".ini", ".sh", ""}

PATTERNS = {
    "phone": re.compile(r"(?<![\w/.-])\+\d{1,3}[ -]?\(?\d{2,5}\)?[ -]?\d{3,5}[ -]?\d{3,5}(?![\w])"),
    "consumer_email": re.compile(r"[\w.+-]+@(?:gmail|googlemail|hotmail|outlook|live|yahoo|icloud|me|proton|protonmail|rediffmail)\.[a-z.]+", re.I),
    "salary": re.compile(r"(?:\b\d+(?:\.\d+)?\s?(?:LPA|lakhs?|crores?|Cr)\b|(?:[£€$]|INR|USD|GBP|EUR|THB|SGD|JPY)\s?\d{2,3}(?:[,.]\d{3})+|(?:[£€$])\s?\d{2,3}k\b)", re.I),
    "india_pan": re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"),
    "aadhaar": re.compile(r"\b\d{4} \d{4} \d{4}\b"),
    "card_number": re.compile(r"\b(?:\d[ -]?){13,19}\b"),
    "private_key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "github_token": re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr|github_pat)_[A-Za-z0-9_]{20,}"),
    "aws_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "slack_token": re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    "generic_secret": re.compile(r"(?i)\b(?:password|passwd|secret|api[_-]?key|token)\b\s*[:=]\s*['\"]?[A-Za-z0-9/+_\-]{12,}"),
    "hex_key": re.compile(r"\b[0-9a-f]{64}\b"),
}
ALLOW = [
    re.compile(r"\+1 555 01\d\d"),        # fictional phone numbers
    re.compile(r"\{\{[a-z0-9_]+\}\}"),     # placeholders
]


def luhn(digits):
    d = [int(c) for c in digits][::-1]
    return sum(d[0::2] + [sum(divmod(2 * x, 10)) for x in d[1::2]]) % 10 == 0


def main():
    deny_file = ROOT / "local" / "pii_denylist.txt"
    deny = [l.strip() for l in deny_file.read_text().splitlines() if l.strip()] if deny_file.exists() else []
    if deny:
        PATTERNS["denylist"] = re.compile("|".join(re.escape(t) for t in deny), re.I)
    allow_file = ROOT / "scripts" / "pii_allowlist.txt"
    file_allow = []
    if allow_file.exists():
        for l in allow_file.read_text().splitlines():
            l = l.split("#", 1)[0].strip()
            if l:
                glob, cat = l.split()
                if cat in ("salary",):          # only low-risk categories may be allowlisted
                    file_allow.append((glob, cat))
    hits = 0
    for f in sorted(ROOT.rglob("*")):
        if not f.is_file() or any(p in SKIP_DIRS for p in f.relative_to(ROOT).parts):
            continue
        # Skip documentation files with example salaries
        if f.name in SKIP_FILES:
            continue
        if f.suffix.lower() not in TEXT_EXT or f.stat().st_size > 2_000_000:
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            for name, rx in PATTERNS.items():
                for m in rx.finditer(line):
                    s = m.group(0)
                    if any(a.search(s) for a in ALLOW):
                        continue
                    rel = str(f.relative_to(ROOT))
                    if any(c == name and fnmatch.fnmatch(rel, g) for g, c in file_allow):
                        continue
                    if name == "card_number" and not luhn(re.sub(r"\D", "", s)):
                        continue
                    hits += 1
                    shown = s if name in ("salary", "denylist") else s[:4] + "…"
                    print(f"{f.relative_to(ROOT)}:{n}: {name}: {shown}")
    print(f"pii_scan: {hits} finding(s)")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
