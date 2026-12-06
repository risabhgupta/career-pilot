"""Build the data behind the job-search dashboard from a tracker and state files.

Pure functions, no network. `scripts/publish_dashboard.py` is the command line
and does the git publishing. Everything the dashboard shows is derived from:

- the tracker table (`bots/career-pilot/templates/tracker.example.md` shape)
- `state/upcoming.json`   interviews and assessments the owner or assistant added
- `state/actions.json`    items waiting on the owner (optional `resolve_regex` + `since`)
- `state/overrides.json`  optional manual status fixes
- the owner handoff queue and the inferred-answers ledger (counts and reasons only)

A privacy guard runs over the finished data and refuses to continue when it
finds personal-data shapes (email, phone, ID numbers, salary figures, secrets,
credit or criminal detail) or any term on the owner's deny-list.
"""
from __future__ import annotations

import copy
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import ledger  # noqa: E402  (shared tracker parser and proof rule)

SCHEMA = 2
ROW_KEYS = ("n", "company", "role", "location", "country", "source", "applied", "status", "status_label", "updated")

# ---------------------------------------------------------------- locations
COUNTRY_CITIES = {
    "India": ["bengaluru", "bangalore", "hyderabad", "pune", "chennai", "mumbai", "gurugram", "gurgaon", "noida",
              "new delhi", "delhi", "kolkata", "ahmedabad", "kochi", "coimbatore", "jaipur", "indore",
              "thiruvananthapuram", "mohali", "chandigarh", "india", "ncr", "mysuru", "mysore"],
    "Singapore": ["singapore"],
    "United Kingdom": ["london", "manchester", "edinburgh", "leeds", "bristol", "cambridge", "birmingham", "glasgow",
                       "belfast", "cardiff", "newcastle", "united kingdom", "uk"],
    "Germany": ["berlin", "munich", "münchen", "munchen", "hamburg", "frankfurt", "cologne", "köln", "düsseldorf",
                "dusseldorf", "stuttgart", "leipzig", "dresden", "germany"],
    "Thailand": ["bangkok", "thailand", "phuket", "chiang mai"],
    "Japan": ["tokyo", "osaka", "japan", "yokohama", "fukuoka"],
    "Netherlands": ["amsterdam", "rotterdam", "utrecht", "eindhoven", "netherlands"],
    "Ireland": ["dublin", "ireland", "cork"],
    "France": ["paris", "france"],
    "Spain": ["madrid", "barcelona", "spain"],
    "Portugal": ["lisbon", "porto", "portugal"],
    "Poland": ["warsaw", "krakow", "kraków", "wroclaw", "poland"],
    "Sweden": ["stockholm", "sweden"],
    "Switzerland": ["zurich", "zürich", "geneva", "switzerland"],
    "UAE": ["dubai", "abu dhabi", "uae"],
    "Australia": ["sydney", "melbourne", "australia"],
    "United States": ["new york", "san francisco", "seattle", "austin", "boston", "chicago", "united states", "usa",
                      "remote us", "palo alto", "mountain view", "san jose"],
    "Canada": ["toronto", "vancouver", "canada"],
    "Malaysia": ["kuala lumpur", "malaysia"],
    "Indonesia": ["jakarta", "indonesia"],
    "Hong Kong": ["hong kong"],
    "Denmark": ["copenhagen", "denmark"], "Finland": ["helsinki", "finland"], "Austria": ["vienna", "austria"],
    "Estonia": ["tallinn", "estonia"], "Lithuania": ["vilnius", "lithuania"], "Czechia": ["prague"],
    "Philippines": ["manila"], "Vietnam": ["hanoi", "ho chi minh"], "Taiwan": ["taipei"],
    "South Korea": ["seoul"], "Israel": ["tel aviv"],
}
CITY_LABEL = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "münchen": "Munich", "munchen": "Munich",
              "köln": "Cologne", "düsseldorf": "Dusseldorf", "mysore": "Mysuru", "new delhi": "Delhi",
              "ncr": "Delhi NCR"}
GENERIC = {"india", "uk", "united kingdom", "germany", "thailand", "japan", "uae", "united states", "usa", "canada",
           "australia", "ireland", "france", "spain", "portugal", "poland", "sweden", "switzerland", "netherlands",
           "malaysia", "indonesia", "denmark", "estonia", "lithuania", "finland", "austria", "ncr", "remote us"}
_CITY_RX = [
    (re.compile(r"(?<![a-z])" + re.escape(city) + r"(?![a-z])", re.I), city, country)
    for country, cities in COUNTRY_CITIES.items() for city in cities
]


def detect_location(text: str):
    """Earliest specific city mention (else earliest country mention). (None, None) if absent. Never guesses."""
    found = []
    for rx, city, country in _CITY_RX:
        match = rx.search(text or "")
        if match:
            found.append((city in GENERIC, match.start(), city, country))
    if not found:
        return None, None
    _, _, city, country = min(found)
    label = None if city in GENERIC and city != "ncr" else CITY_LABEL.get(city, city.title())
    return label, country


# ---------------------------------------------------------------- text helpers
def norm(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (value or "").lower()).strip()


def company_key(name: str) -> str:
    return norm(re.sub(r"\([^)]*\)", " ", name or ""))


MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}


def parse_date(value: str):
    """ISO date or 'D Mon YYYY' -> 'YYYY-MM-DD', else None."""
    text = (value or "").strip()
    match = re.match(r"(\d{4})-(\d{2})-(\d{2})", text)
    if match:
        return match.group(0)
    match = re.match(r"(\d{1,2})\s+([A-Za-z]{3})[a-z]*\s+(\d{4})", text)
    if match and match.group(2).lower() in MONTHS:
        return f"{match.group(3)}-{MONTHS[match.group(2).lower()]:02d}-{int(match.group(1)):02d}"
    return None


def status_class(label: str) -> str:
    low = (label or "").lower().strip()
    if low.startswith("offer"):
        return "offer"
    if low.startswith("rejected"):
        return "rejected"
    if "closed" in low or low.startswith("withdrawn"):
        return "closed"
    if low.startswith("assessment"):
        return "assessment"
    if any(k in low for k in ("interview", "first chat", "recruiter screen", "screen", "chat booked")):
        return "interview"
    if low.startswith("acknowledged"):
        return "acknowledged"
    return "submitted"


SOURCES = {
    "greenhouse": "Greenhouse", "lever": "Lever", "ashby": "Ashby", "workday": "Workday",
    "smartrecruiters": "SmartRecruiters", "workable": "Workable", "recruitee": "Recruitee", "personio": "Personio",
    "teamtailor": "Teamtailor", "icims": "iCIMS", "linkedin": "LinkedIn", "naukri": "Naukri", "foundit": "foundit",
    "instahyre": "Instahyre", "hirist": "Hirist", "iimjobs": "iimjobs", "wellfound": "Wellfound",
    "cutshort": "Cutshort", "stepstone": "StepStone", "jobstreet": "JobStreet", "jobsdb": "JobsDB",
    "nodeflair": "NodeFlair", "otta": "Welcome to the Jungle", "welcome to the jungle": "Welcome to the Jungle",
    "company-site": "Company site", "careers": "Company site",
}


def clean_source(value: str) -> str:
    text = re.split(r"→|->|>", value or "")[-1]
    text = re.sub(r"[()]", " ", text).strip()
    low = text.lower()
    for key, label in SOURCES.items():
        if key in low:
            return label
    return text[:30] or "Other"


def _strip_id_paren(match):
    inner = match.group(1)
    if re.search(r"\d{4,}", inner) or re.match(r"\s*(gh|ashby|lever|sr|greenhouse|icims|workday|req|job|jr|r)[\s-]*[\w-]*\d", inner, re.I):
        return ""
    return match.group(0)


def clean_role(role: str) -> str:
    """Drop requisition ids in parentheses and trailing #ids from a title."""
    role = re.sub(r"\s*\(#\d+\)\s*$", "", role or "").strip()
    role = re.sub(r"\(([^()]*)\)", _strip_id_paren, role)
    return re.sub(r"\s{2,}", " ", role).strip()


# ---------------------------------------------------------------- tracker rows
NOT_AN_APPLICATION = {"needs owner", "backlog", "action needed", "skipped", "blocked", "not submitted"}


def rows_from_tracker(markdown: str, require_proof: bool = False) -> list[dict]:
    rows = []
    for raw in ledger.parse_tracker(markdown):
        label = raw.get("status", "").strip()
        if label.lower() in NOT_AN_APPLICATION or not label:
            continue
        applied = parse_date(raw.get("date", ""))
        if not applied:
            continue
        if require_proof and not ledger.has_proof(raw.get("evidence", "")):
            continue
        status_date = re.search(r"(\d{4}-\d{2}-\d{2})", label)
        updated = parse_date(raw.get("updated", "")) or (status_date.group(1) if status_date else applied)
        rows.append({
            "company": raw["company"], "role": clean_role(raw.get("role", "")),
            "location_text": raw.get("location", ""), "source": clean_source(raw.get("source", "")),
            "applied": applied, "status_label": re.sub(r"\s*\(?\d{4}-\d{2}-\d{2}\)?", "", label).strip() or label,
            "updated": updated, "raw_status": label,
        })
    return rows


def apply_overrides(rows: list[dict], overrides: list[dict]) -> None:
    """overrides: [{"match": "regex on 'company role'", "status": "Rejected", "updated": "YYYY-MM-DD"}]"""
    for ov in overrides or []:
        rx = re.compile(ov["match"], re.I)
        for row in rows:
            if rx.search(f"{row['company']} {row['role']}"):
                row["status_label"] = ov["status"]
                row["updated"] = ov.get("updated", row["updated"])


def enrich_locations(rows: list[dict]) -> None:
    for row in rows:
        loc, country = detect_location(row.get("location_text", ""))
        if not country:
            loc, country = detect_location(row["role"])
        row["location"] = loc or (country or "")
        row["country"] = country or "Not stated"


def public_rows(rows: list[dict]) -> list[dict]:
    out = []
    ordered = sorted(rows, key=lambda r: r["applied"])
    for i, row in enumerate(ordered, 1):
        cls = status_class(row["status_label"])
        label = re.sub(r"\s*\(.*?\)\s*$", "", row["status_label"]) if cls == "assessment" else row["status_label"]
        out.append({"n": i, "company": row["company"], "role": row["role"], "location": row["location"],
                    "country": row["country"], "source": row["source"], "applied": row["applied"],
                    "status": cls, "status_label": label.strip(), "updated": row["updated"]})
    return out


# ---------------------------------------------------------------- events and actions
def events_from_statuses(rows: list[dict], tz: ZoneInfo) -> list[dict]:
    """Events the tracker status text itself states. Never guesses a date or time."""
    events = []
    for row in rows:
        text = row.get("raw_status", "")
        match = re.search(r"(?:booked|interview)[^0-9]*(\d{4}-\d{2}-\d{2})[ T](\d{2}):(\d{2})", text, re.I)
        if match:
            start = dt.datetime.fromisoformat(f"{match.group(1)}T{match.group(2)}:{match.group(3)}:00").replace(tzinfo=tz)
            events.append({"id": f"auto-{company_key(row['company']).replace(' ', '-')}-{match.group(1)}",
                           "company": row["company"], "title": f"{row['company']} interview ({row['role'][:60]})",
                           "type": "interview", "start": start.isoformat(),
                           "end": (start + dt.timedelta(minutes=30)).isoformat(), "note": "From tracker status", "auto": True})
            continue
        match = re.search(r"assessment due\s*(\d{4}-\d{2}-\d{2})", text, re.I)
        if match:
            due = dt.datetime.fromisoformat(f"{match.group(1)}T23:59:00").replace(tzinfo=tz)
            events.append({"id": f"auto-oa-{company_key(row['company']).replace(' ', '-')}-{match.group(1)}",
                           "company": row["company"], "title": f"{row['company']} assessment due",
                           "type": "assessment", "start": due.isoformat(), "end": due.isoformat(),
                           "deadline": True, "note": "From tracker status", "auto": True})
    return events


def merge_events(stored: list[dict], derived: list[dict]) -> list[dict]:
    have = {(norm(e.get("company", "")), e["start"][:10]) for e in stored}
    merged = list(stored)
    for ev in derived:
        key = (norm(ev["company"]), ev["start"][:10])
        if key not in have:
            merged.append(ev)
            have.add(key)
    return sorted(merged, key=lambda e: e["start"])


HANDOFF_VIEW = {
    "phishing_review": ("high", "possible phishing mail needs your review"),
    "id_number": ("medium", "form asks for an ID detail only you can provide"),
    "legal_disclosure": ("medium", "form asks a disclosure question only you can answer"),
    "role_choice": ("medium", "which role is this step for?"),
    "possible_duplicate": ("medium", "possible duplicate submission, decide whether to withdraw one"),
    "portal_signup": ("medium", "portal account needs a sign-up with you"),
    "workday_account": ("medium", "Workday sign-in or account needed"),
    "portal_password": ("medium", "no saved login for this portal"),
    "unknown_question": ("medium", "a required question needs your answer"),
    "captcha": ("low", "captcha could not be solved"),
    "ashby_upload": ("low", "resume upload widget failed, apply by hand"),
    "workable_upload": ("low", "resume upload widget failed, apply by hand"),
}


def actions_from_handoff(queue: dict | None) -> list[dict]:
    items = []
    for item in (queue or {}).get("items") or []:
        if item.get("status") != "open":
            continue
        priority, label = HANDOFF_VIEW.get(item.get("kind"), ("low", "needs you"))
        where = " ".join(x for x in (item.get("company"), item.get("role")) if x) or "An application"
        # The queue's own `why` text is not copied: it may carry detail that must not be published.
        items.append({"id": f"handoff-{item.get('id')}", "priority": priority, "title": f"{where}: {label}",
                      "detail": "Waiting on you. The assistant will give the exact link and details in chat.",
                      "since": str(item.get("created") or "") or None})
    return items


def action_from_inferred(inferred: dict | None):
    count = sum(1 for i in (inferred or {}).get("items") or [] if i.get("status") == "unconfirmed")
    if not count:
        return None
    return {"id": "inferred-answers", "priority": "low",
            "title": f"{count} inferred form answer{'s' if count != 1 else ''} to confirm",
            "detail": "Answers the assistant filled from approved facts. Confirm or correct them in chat."}


def resolve_actions(actions: list[dict], rows: list[dict]):
    """An action with resolve_regex disappears once a matching row appears on or after `since`."""
    open_items, resolved = [], []
    for act in actions:
        if act.get("done"):
            continue
        rx, hit = act.get("resolve_regex"), None
        if rx:
            for row in rows:
                if row["applied"] >= (act.get("since") or "2000-01-01") and \
                        re.search(rx, f"{norm(row['company'])} {norm(row['role'])}", re.I):
                    hit = row
                    break
        (resolved if hit else open_items).append({k: v for k, v in act.items() if k != "resolve_regex"})
    return open_items, resolved


# ---------------------------------------------------------------- privacy guard
FORBIDDEN = [
    (r"[\w.+-]+@[\w-]+\.[\w.-]+", "email"),
    (r"\+?\d[\d ()-]{9,}\d", "phone-like number"),
    (r"\b[A-Z]{5}\d{4}[A-Z]\b", "tax-id shape"),
    (r"\b\d{4} \d{4} \d{4}\b", "national-id shape"),
    (r"(?i:passport|aadhaar|aadhar|\bssn\b|social security|national insurance|date of birth|\bdob\b)", "ID document or DOB"),
    (r"\bPAN\b", "tax id word"),
    (r"(?i:\b(?:lpa|ctc)\b|\b(?:GBP|SGD|EUR|JPY|USD|INR|THB)\s?\d|₹\s?\d|[$£€]\s?\d"
     r"|\b\d+(?:\.\d+)?\s?(?:lakhs?|crores?)\b|\bsalary\b)", "salary figure"),
    (r"(?i:\bvault\b|\bpassword\b|\btokens?\b|\bsecret\b|ghp_|github_pat_|\botp\b|one-time code)", "secret or credential"),
    (r"\b(?:CCJ|IVA)\b|(?i:bankrupt|debt management|criminal|convicted)", "credit or criminal detail"),
]
FORBIDDEN_FIELDS = re.compile(
    r"^(email|e-mail|phone|mobile|salary|ctc|dob|birth.*|passport.*|pan|aadhaar|ssn|password|token|secret|address|otp)$",
    re.I)


def load_denylist(config: dict, root: Path) -> list[str]:
    terms = [t for t in (config.get("deny_terms") or []) if t]
    path = root / (config.get("deny_terms_file") or "local/pii_denylist.txt")
    if path.exists():
        terms += [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines()
                  if ln.strip() and not ln.startswith("#")]
    return terms


def _field_names(obj, found):
    if isinstance(obj, dict):
        for key, value in obj.items():
            if FORBIDDEN_FIELDS.match(str(key)):
                found.append(str(key))
            _field_names(value, found)
    elif isinstance(obj, list):
        for value in obj:
            _field_names(value, found)


def privacy_check(obj, deny_terms=(), allow=()) -> list[tuple[str, str]]:
    """List of (label, context). Empty means the data is safe to publish."""
    blob = json.dumps(obj, ensure_ascii=False, default=str)
    allowed = {a.lower() for a in allow}
    problems = []
    rules = list(FORBIDDEN)
    if deny_terms:
        rules.append(("(?i:" + "|".join(re.escape(t) for t in deny_terms) + ")", "deny-listed term"))
    for rx, label in rules:
        for match in re.finditer(rx, blob):
            if match.group(0).lower() in allowed:
                continue
            problems.append((label, blob[max(0, match.start() - 40):match.end() + 40]))
    names = []
    _field_names(obj, names)
    problems += [("forbidden field name", n) for n in names]
    return problems


# ---------------------------------------------------------------- build
def load_json(path: Path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def load_config(path: str | None) -> dict:
    config = {}
    if path:
        config = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    config.setdefault("title", "Job search dashboard")
    config.setdefault("timezone", "UTC")
    config.setdefault("tracker", "local/tracker.md")
    config.setdefault("state_dir", "local/dashboard_state")
    config.setdefault("handoff", "local/handoff.yaml")
    config.setdefault("inferred", "local/inferred.yaml")
    config.setdefault("cap_per_company", 3)
    config.setdefault("require_proof", False)
    return config


def tz_labels(now: dt.datetime, zone: str):
    offset = now.utcoffset() or dt.timedelta(0)
    minutes = int(offset.total_seconds() // 60)
    sign = "+" if minutes >= 0 else "-"
    hours, rem = divmod(abs(minutes), 60)
    utc = f"UTC{sign}{hours}" + (f":{rem:02d}" if rem else "") if minutes else "UTC"
    name = now.tzname() or ""
    short = name if name.isalpha() else utc
    label = utc if zone == "UTC" else f"{zone}, {utc}"
    return short, label


def build_data(config: dict, root: Path, now: dt.datetime | None = None) -> dict:
    zone = config["timezone"]
    tz = ZoneInfo(zone)
    now = now or dt.datetime.now(tz)
    root = Path(root)
    state = root / config["state_dir"]
    tracker = root / config["tracker"]
    if not tracker.exists():
        raise SystemExit(f"tracker not found: {tracker}")
    rows = rows_from_tracker(tracker.read_text(encoding="utf-8"), bool(config["require_proof"]))
    if not rows:
        raise SystemExit("no submitted applications found in the tracker")
    apply_overrides(rows, load_json(state / "overrides.json", []))
    enrich_locations(rows)
    out_rows = public_rows(rows)

    upcoming = load_json(state / "upcoming.json", {"items": []})
    events = merge_events(upcoming.get("items", []), events_from_statuses(rows, tz))

    actions_doc = load_json(state / "actions.json", {"items": []})
    handoff = root / config["handoff"]
    queue = yaml.safe_load(handoff.read_text(encoding="utf-8")) if handoff.exists() else None
    inferred_path = root / config["inferred"]
    inferred = yaml.safe_load(inferred_path.read_text(encoding="utf-8")) if inferred_path.exists() else None
    candidates = copy.deepcopy(actions_doc.get("items", [])) + actions_from_handoff(queue)
    extra = action_from_inferred(inferred)
    if extra:
        candidates.append(extra)
    open_actions, resolved = resolve_actions(candidates, out_rows)

    short, label = tz_labels(now, zone)
    return {
        "schema": SCHEMA,
        "title": config["title"],
        "timezone": zone,
        "tz_short": short,
        "tz_label": label,
        "cap_per_company": config["cap_per_company"],
        "first_day": min(r["applied"] for r in out_rows),
        "rows": out_rows,
        "upcoming": events,
        "actions": open_actions,
        "resolved_actions": [a["title"] for a in resolved],
    }


def finalize(data: dict, previous: dict | None, now: dt.datetime) -> dict:
    """Stamp the hash and generation time. Unchanged data keeps the old time, so reruns commit nothing."""
    core = json.dumps(data, sort_keys=True, ensure_ascii=False)
    digest = hashlib.sha256(core.encode()).hexdigest()[:16]
    if previous and previous.get("hash") == digest:
        data["generated_at"] = previous["generated_at"]
        data["generated_label"] = previous["generated_label"]
    else:
        data["generated_at"] = now.isoformat(timespec="minutes")
        data["generated_label"] = now.strftime("%a %-d %b %Y, %-I:%M %p") + f" {data['tz_short']}"
    data["hash"] = digest
    return data


SITE_DIR = Path(__file__).resolve().parent / "site"


def write_site(data: dict, out_dir) -> Path:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for src in SITE_DIR.iterdir():
        if src.is_file():
            (out / src.name).write_bytes(src.read_bytes())
    (out / "data.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out


def build(config: dict, root, out_dir, previous: dict | None = None, now: dt.datetime | None = None):
    """Build, run the privacy guard, write the site. Raises PrivacyBlock when data is unsafe."""
    root = Path(root)
    zone = ZoneInfo(config["timezone"])
    now = now or dt.datetime.now(zone)
    data = build_data(config, root, now)
    problems = privacy_check(data, load_denylist(config, root), config.get("allow") or [])
    if problems:
        raise PrivacyBlock(problems)
    data = finalize(data, previous, now)
    write_site(data, out_dir)
    return data


class PrivacyBlock(Exception):
    def __init__(self, problems):
        super().__init__("privacy check failed; nothing written")
        self.problems = problems
