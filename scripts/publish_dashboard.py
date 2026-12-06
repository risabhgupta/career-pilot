#!/usr/bin/env python3
"""Build and publish the static job-search dashboard.

  # build into a folder you can open or host anywhere (no network, no token)
  python scripts/publish_dashboard.py build --config local/dashboard.yaml --out out/dashboard

  # build and push to a GitHub Pages repository (idempotent: unchanged data commits nothing)
  python scripts/publish_dashboard.py publish --config local/dashboard.yaml
  python scripts/publish_dashboard.py publish --config local/dashboard.yaml --dry-run

Views (hash router, works on any Pages path): #/overview, #/upcoming,
#/applications, #/insights, #/actions, #/digest. Every page carries
`noindex,nofollow`.

The privacy guard runs before anything is written. If the data contains an
email, phone number, ID number, salary figure, secret, credit or criminal
detail, or a term from your deny-list, the run stops and prints what matched.

Publishing needs a fine-grained token with contents write on the Pages repo
only. Put it in the environment variable named by `publish.token_env`
(default GITHUB_TOKEN). It is sent as an HTTP header to the remote and is
never written to a file, the git config or the output.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import fcntl
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from dashboard import core  # noqa: E402


def git(args, cwd, token="", check=True):
    cmd = ["git"]
    if token:
        header = base64.b64encode(f"x-access-token:{token}".encode()).decode()
        cmd += ["-c", f"http.https://github.com/.extraheader=Authorization: Basic {header}"]
    cmd += list(args)
    proc = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)
    if check and proc.returncode != 0:
        err = proc.stderr.replace(token, "***") if token else proc.stderr
        raise RuntimeError(f"git {' '.join(args[:2])} failed: {err.strip()}")
    return proc.stdout.strip()


def verify_live(url: str, digest: str, wait: int = 150) -> bool:
    deadline = time.time() + wait
    while time.time() < deadline:
        try:
            req = urllib.request.Request(f"{url.rstrip('/')}/data.json?t={int(time.time())}",
                                         headers={"Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                if json.loads(resp.read().decode()).get("hash") == digest:
                    return True
        except Exception:
            pass
        time.sleep(10)
    return False


def cmd_build(args, config) -> int:
    out = Path(args.out)
    previous = core.load_json(out / "data.json", None)
    try:
        data = core.build(config, ROOT, out, previous)
    except core.PrivacyBlock as block:
        for label, context in block.problems[:10]:
            print(f"PRIVACY BLOCK ({label}): ...{context}...")
        print("privacy check failed; nothing written")
        return 3
    print(f"rows={len(data['rows'])} upcoming={len(data['upcoming'])} open_actions={len(data['actions'])} "
          f"hash={data['hash']} -> {out}")
    return 0


def cmd_publish(args, config) -> int:
    pub = config.get("publish") or {}
    remote, branch = pub.get("remote"), pub.get("branch", "main")
    subdir = pub.get("subdir", "job-search")
    if not remote:
        print("config publish.remote is required (for example https://github.com/OWNER/PAGES_REPO.git)")
        return 2
    token_env = pub.get("token_env", "GITHUB_TOKEN")
    token = os.environ.get(token_env, "")
    if not token and not (args.dry_run or args.no_push):
        print(f"{token_env} is not set")
        return 2
    work = ROOT / (pub.get("work_dir") or "local/dashboard_repo")
    lock_path = ROOT / (config["state_dir"]) / ".lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock = open(lock_path, "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("another publish run is active; exiting")
        return 0
    if not (work / ".git").is_dir():
        work.mkdir(parents=True, exist_ok=True)
        git(["clone", "-q", remote, str(work)], cwd=work.parent, token=token)
    git(["remote", "set-url", "origin", remote], work)
    git(["fetch", "-q", "origin", branch], work, token)
    git(["checkout", "-q", "-B", branch, f"origin/{branch}"], work)
    git(["clean", "-fdq", "--", subdir], work)
    git(["config", "user.name", pub.get("committer_name", "Career Pilot")], work)
    git(["config", "user.email", pub.get("committer_email", "career-pilot@users.noreply.github.com")], work)
    previous = core.load_json(work / subdir / "data.json", None)
    try:
        data = core.build(config, ROOT, work / subdir, previous)
    except core.PrivacyBlock as block:
        for label, context in block.problems[:10]:
            print(f"PRIVACY BLOCK ({label}): ...{context}...")
        print("privacy check failed; nothing published")
        return 3
    print(f"rows={len(data['rows'])} open_actions={len(data['actions'])} hash={data['hash']}")
    if args.dry_run:
        print(f"dry run: site written to {work / subdir}")
        return 0
    git(["add", "-A", subdir], work)
    if not git(["status", "--porcelain"], work) and not args.force:
        print("no changes; nothing to commit")
        return 0
    stamp = dt.datetime.now(ZoneInfo(config["timezone"])).strftime("%Y-%m-%d %H:%M")
    git(["commit", "-q", "--allow-empty", "-m", f"dashboard: refresh {stamp}"], work)
    if args.no_push:
        print("committed locally (--no-push)")
        return 0
    for attempt in (1, 2):
        try:
            git(["push", "-q", "origin", branch], work, token)
            break
        except RuntimeError as err:
            if attempt == 2:
                raise
            print("push rejected, rebasing and retrying:", str(err)[:120])
            git(["pull", "-q", "--rebase", "origin", branch], work, token)
    print("pushed", git(["rev-parse", "--short", "HEAD"], work))
    live = pub.get("live_url")
    if live and not args.no_verify:
        ok = verify_live(live, data["hash"])
        print("live OK" if ok else "WARNING: live site did not show the new data in time (Pages may still be building)")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    build = sub.add_parser("build")
    build.add_argument("--config", default=None)
    build.add_argument("--out", default="out/dashboard")
    pub = sub.add_parser("publish")
    pub.add_argument("--config", required=True)
    pub.add_argument("--dry-run", action="store_true")
    pub.add_argument("--no-push", action="store_true")
    pub.add_argument("--force", action="store_true")
    pub.add_argument("--no-verify", action="store_true")
    args = parser.parse_args(argv)
    config = core.load_config(args.config)
    return cmd_build(args, config) if args.cmd == "build" else cmd_publish(args, config)


if __name__ == "__main__":
    sys.exit(main())
