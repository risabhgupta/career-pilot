#!/usr/bin/env python3
"""Owner handoff queue for applications the assistant cannot finish.

  python scripts/pipeline/handoff.py enqueue local/handoff.yaml --kind captcha \\
      --url https://jobs.example.com/apply/1 --company "Example Corp" \\
      --role "Senior Backend Engineer" --why "Captcha was not solved on the only attempt." \\
      --out local/handoff.yaml
  python scripts/pipeline/handoff.py list local/handoff.yaml

Items store a URL and a reason. They do not store passwords, tokens or codes.
Duplicate open items (same kind and URL) are not added twice.
"""
from __future__ import annotations

import argparse
import hashlib
from datetime import date

from pcommon import dump_yaml, load_yaml

KINDS = {
    "ashby_upload": "The Ashby resume widget did not accept the file.",
    "workable_upload": "The Workable resume widget did not accept the file.",
    "workday_account": "This Workday site needs a new candidate account. Create it with the vault.",
    "captcha": "Captcha was not solved. One attempt only; the owner finishes it.",
    "portal_password": "No vault login for this portal. The owner signs in. Do not invent a password.",
    "unknown_question": "A required answer is not approved. The application stays unsubmitted.",
    "phishing_review": "The message asks for a fee, identity documents, or an off-platform chat.",
    "id_number": "The form asks for a government ID number. The owner supplies it for this application only; it is never stored.",
    "legal_disclosure": "The form asks a criminal, credit or regulatory question. Never guessed; the owner answers once and the answer is stored.",
    "role_choice": "The employer asks which role or requisition an upload or step belongs to. The owner picks.",
    "possible_duplicate": "Two runs may have submitted the same requisition. The owner decides whether to withdraw one.",
    "portal_signup": "A portal account needs the owner (email-only sign-up with a verification step). Offer to create it with a vault-generated password.",
}

FORBIDDEN = {"password", "passwd", "secret", "token", "otp", "cookie", "code"}


def _item_id(kind: str, url: str) -> str:
    return hashlib.sha256(f"{kind}|{url}".encode()).hexdigest()[:12]


def enqueue(queue: dict | None, item: dict, today: date | None = None) -> dict:
    if any(str(key).lower() in FORBIDDEN for key in item):
        raise ValueError("handoff items cannot carry secrets")
    kind = item.get("kind")
    if kind not in KINDS:
        raise ValueError(f"unknown kind {kind}")
    url = (item.get("url") or "").strip()
    if not (url.startswith("https://") or url.startswith("http://")):
        raise ValueError("a handoff item needs an http(s) url")
    why = (item.get("why") or KINDS[kind]).strip()
    if not why:
        raise ValueError("a handoff item needs a why")
    queue = queue or {"items": []}
    items = queue.setdefault("items", [])
    ident = _item_id(kind, url)
    for existing in items:
        if existing.get("id") == ident and existing.get("status") == "open":
            return queue
    items.append({
        "id": ident,
        "kind": kind,
        "company": item.get("company") or "",
        "role": item.get("role") or "",
        "url": url,
        "why": why,
        "created": (today or date.today()).isoformat(),
        "status": "open",
    })
    return queue


def open_items(queue: dict | None) -> list[dict]:
    return [item for item in (queue or {}).get("items") or [] if item.get("status") == "open"]


def render_md(queue: dict | None) -> str:
    lines = ["# Owner handoff", "", "The assistant did not finish these. Nothing here was sent or submitted.", ""]
    items = open_items(queue)
    if not items:
        lines.append("No open items.")
        return "\n".join(lines) + "\n"
    for item in items:
        lines.append(f"## {item.get('company') or 'Company unknown'} — {item.get('role') or 'role unknown'}")
        lines.append("")
        lines.append(f"- Kind: {item['kind']}")
        lines.append(f"- Why: {item['why']}")
        lines.append(f"- URL: {item['url']}")
        lines.append(f"- Opened: {item.get('created')}")
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    add = sub.add_parser("enqueue")
    add.add_argument("queue")
    add.add_argument("--kind", required=True)
    add.add_argument("--url", required=True)
    add.add_argument("--company", default="")
    add.add_argument("--role", default="")
    add.add_argument("--why", default="")
    add.add_argument("--out", required=True)
    show = sub.add_parser("list")
    show.add_argument("queue")
    args = parser.parse_args(argv)
    from pathlib import Path
    path = Path(args.queue)
    queue = load_yaml(path) if path.exists() else {"items": []}
    if args.cmd == "list":
        print(render_md(queue))
        return 0
    updated = enqueue(queue, {
        "kind": args.kind, "url": args.url, "company": args.company,
        "role": args.role, "why": args.why,
    })
    dump_yaml(args.out, updated)
    print(f"open={len(open_items(updated))} -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
