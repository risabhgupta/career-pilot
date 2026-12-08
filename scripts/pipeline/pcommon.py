"""Shared helpers for the pipeline scripts. Stdlib plus PyYAML. No network."""
from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path

import yaml

MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7, "aug": 8,
    "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12,
}

_MONTH = (
    r"january|february|march|april|may|june|july|august|september|october|november|december|"
    r"jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec"
)
_SUFFIX = re.compile(r"\b(inc|llc|ltd|limited|corporation|plc|gmbh|sa)\b")


def read_json(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict) and "messages" in data:
        return data["messages"]
    if isinstance(data, dict) and "rows" in data:
        return data["rows"]
    return data


def _json_default(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def write_json(path, data):
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(
        json.dumps(data, indent=2, ensure_ascii=False, default=_json_default) + "\n",
        encoding="utf-8",
    )


def load_yaml(path):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}


def dump_yaml(path, data):
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")


def parse_iso_date(value):
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        return None


def norm_text(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", (value or "").lower())).strip()


def norm_company(value: str) -> str:
    raw = norm_text(value)
    stripped = re.sub(r"\s+", " ", _SUFFIX.sub(" ", raw)).strip()
    if stripped and (len(stripped.split()) >= 2 or len(stripped) >= 4):
        return stripped
    return raw


def company_in_text(company: str, text: str) -> bool:
    name = norm_company(company)
    return bool(name) and name in norm_text(text)


def _as_date(year, month, day, raw):
    try:
        return date(int(year), int(month), int(day)), raw
    except ValueError:
        return None


def first_explicit_date(text: str):
    """First concrete calendar date in text, or None. Does not guess a year."""
    match = re.search(r"\b(20\d{2})-(\d{2})-(\d{2})\b", text or "")
    if match:
        found = _as_date(match.group(1), match.group(2), match.group(3), match.group(0))
        if found:
            return found
    match = re.search(rf"\b({_MONTH})\s+(\d{{1,2}})(?:st|nd|rd|th)?(?:,)?\s+(20\d{{2}})\b", text or "", re.I)
    if match:
        found = _as_date(match.group(3), MONTHS[match.group(1).lower()], match.group(2), match.group(0))
        if found:
            return found
    match = re.search(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({_MONTH})\s+(20\d{{2}})\b", text or "", re.I)
    if match:
        found = _as_date(match.group(3), MONTHS[match.group(2).lower()], match.group(1), match.group(0))
        if found:
            return found
    return None


def deadline_from(text: str, sent_on: date | None):
    """Prefer an explicit date. Use 'within N days' only when sent_on is known and no date is written."""
    found = first_explicit_date(text or "")
    if found:
        day, raw = found
        return {"date": day.isoformat(), "raw": raw}
    match = re.search(r"\bwithin\s+(\d{1,2})\s+days?\b", text or "", re.I)
    if match and sent_on is not None:
        day = sent_on + timedelta(days=int(match.group(1)))
        return {"date": day.isoformat(), "raw": match.group(0)}
    return None


def when_text(text: str):
    match = re.search(
        r"\b(?:at\s+)?\d{1,2}(?::\d{2})?\s*(?:am|pm)\b",
        text or "",
        re.I,
    )
    return match.group(0) if match else None


def urls_in(text: str):
    found = []
    for match in re.finditer(r"https://[^\s<>)\]\"]+", text or ""):
        url = match.group(0).rstrip(".,;")
        if url not in found:
            found.append(url)
    return found


# Status words the tracker template and the pipeline already use. A shifted
# column often lands a score or a date in Status; those must not count.
_STATUS_START = re.compile(
    r"^(?:"
    r"submitted|acknowledged|assessment|interview|offer|rejected|withdrawn|closed|"
    r"backlog|needs owner|action needed|skipped|blocked|not submitted|negotiating"
    r")\b",
    re.I,
)


def split_markdown_row(line: str) -> list[str]:
    """Split one markdown table row on pipes that are not escaped.

    ``\\|`` is a literal pipe inside a cell. A backslash escapes only a pipe.
    The opening and closing border pipes are not cells.
    """
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    cells: list[str] = []
    buf: list[str] = []
    i = 0
    while i < len(text):
        if text[i] == "\\" and i + 1 < len(text) and text[i + 1] == "|":
            buf.append("|")
            i += 2
            continue
        if text[i] == "|":
            cells.append("".join(buf).strip())
            buf = []
            i += 1
            continue
        buf.append(text[i])
        i += 1
    tail = "".join(buf).strip()
    border = line.strip().endswith("|") and not line.strip().endswith("\\|")
    if not (cells and tail == "" and border):
        cells.append(tail)
    return cells


def _looks_like_status(value: str) -> bool:
    return bool(_STATUS_START.match((value or "").strip()))


def fit_row_cells(header: list[str], cells: list[str]) -> list[str]:
    """Realign a row that contains an unescaped pipe.

    Escaped pipes never show up as extra cells. When Status is already a
    tracker status, surplus cells are part of the last column (usually
    Evidence) and are joined there. Otherwise, if folding the surplus into
    Role puts a tracker status back into Status, that fold is kept. That is
    the role-title case: ``Engineer | Platform`` must not move a score into
    Status and make a backlog row look submitted.
    """
    width = len(header) if header else 0
    while width and len(cells) > width and cells and cells[-1] == "":
        cells = cells[:-1]
    if not header or len(cells) <= width:
        return cells
    status_at = header.index("status") if "status" in header else None
    if status_at is not None and status_at < len(cells) and _looks_like_status(cells[status_at]):
        last = width - 1
        if last >= status_at:
            return cells[:last] + [" | ".join(cells[last:]).strip()]
    if status_at is None or "role" not in header:
        return cells
    role_at = header.index("role")
    if role_at >= status_at:
        return cells
    extra = len(cells) - width
    merged = " | ".join(cells[role_at:role_at + extra + 1]).strip()
    folded = cells[:role_at] + [merged] + cells[role_at + extra + 1:]
    if len(folded) != width:
        return cells
    unfolded = cells[status_at] if status_at < len(cells) else ""
    if _looks_like_status(folded[status_at]) and not _looks_like_status(unfolded):
        return folded
    return cells
