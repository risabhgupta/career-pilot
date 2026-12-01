"""Shared helpers for the discovery scripts: config loading, HTTP, filters, dates.

Everything here is read-only against public endpoints. No credentials, no cookies and no
logged-in sessions are used or accepted.
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"

DEFAULT_CRITERIA = {
    # Regexes, case-insensitive. Override in local/search_criteria.yaml.
    "seniority": r"\b(senior|sr\.?|staff|lead|principal|sde\s*(iii|3)|lmts|pmts)\b",
    "role": r"\b(software|swe|sde|backend|back-end|platform|distributed|infrastructure|payments?|fintech|java|kotlin|golang|engineer)\b",
    "title_exclude": r"\b(intern|internship|apprentice|graduate|new grad|director|vice president|vp|head of|chief|manager|"
                     r"ios|android|qa|sdet|analyst|product manager|program manager|designer|ux|recruiter|sales|"
                     r"customer success|support|technical writer|legal|counsel|accountant|hr)\b",
    "locations": r"\b(remote)\b",
    "excluded_companies": [],
    "max_age_days": 15,
}


def load_criteria(path: str | None) -> dict:
    """Merge a YAML/JSON criteria file over DEFAULT_CRITERIA (see config_examples/search_criteria.example.yaml)."""
    crit = dict(DEFAULT_CRITERIA)
    if path:
        text = Path(path).read_text(encoding="utf-8")
        if path.endswith((".yaml", ".yml")):
            import yaml  # PyYAML is in requirements.txt
            data = yaml.safe_load(text) or {}
        else:
            data = json.loads(text)
        crit.update({k: v for k, v in data.items() if v is not None})
    crit["_seniority"] = re.compile(crit["seniority"], re.I)
    crit["_role"] = re.compile(crit["role"], re.I)
    crit["_exclude"] = re.compile(crit["title_exclude"], re.I)
    crit["_locations"] = re.compile(crit["locations"], re.I)
    crit["_excluded_companies"] = {c.strip().lower() for c in crit.get("excluded_companies", [])}
    return crit


def title_ok(title: str, crit: dict) -> bool:
    return bool(title and crit["_seniority"].search(title) and crit["_role"].search(title)
                and not crit["_exclude"].search(title))


def location_ok(text: str, crit: dict) -> bool:
    return bool(text and crit["_locations"].search(text))


def company_allowed(name: str, crit: dict) -> bool:
    return (name or "").strip().lower() not in crit["_excluded_companies"]


def fetch(url: str, timeout: int = 30, headers: dict | None = None, data: bytes | None = None,
          retries: int = 1, pause: float = 1.0) -> tuple[int, bytes]:
    """GET (or POST when data is given). Returns (status, body); (0, b'') on network failure."""
    hdrs = {"User-Agent": UA, "Accept": "application/json"}
    hdrs.update(headers or {})
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers=hdrs, data=data)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and attempt < retries:
                time.sleep(pause * (attempt + 1))
                continue
            return e.code, b""
        except Exception:
            if attempt < retries:
                time.sleep(pause)
                continue
            return 0, b""
    return 0, b""


def parse_iso(value) -> datetime | None:
    """ISO strings, 'YYYY-MM-DD' prefixes and epoch seconds/milliseconds -> aware UTC datetime."""
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        seconds = value / 1000 if value > 1e11 else value
        return datetime.fromtimestamp(seconds, tz=timezone.utc)
    s = str(value).strip()
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
        return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)
    except ValueError:
        m = re.search(r"(\d{4}-\d{2}-\d{2})", s)
        if m:
            return datetime.fromisoformat(m.group(1)).replace(tzinfo=timezone.utc)
    return None


def age_flags(posted: datetime | None, now: datetime) -> dict:
    hours = (now - posted).total_seconds() / 3600 if posted else None
    return {"age_hours": round(hours, 1) if hours is not None else None,
            "in_72h": bool(hours is not None and hours <= 72),
            "in_7d": bool(hours is not None and hours <= 24 * 7),
            "in_14d": bool(hours is not None and hours <= 24 * 14)}
