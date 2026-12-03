"""Offline unit tests for scripts/discovery and the analytics-optimizer helpers (no network)."""
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "discovery"))

import common  # noqa: E402
import dedupe  # noqa: E402
import score as scorer  # noqa: E402

ADAPTER = ROOT / "skills" / "analytics-optimizer" / "tracker_adapter.py"
CHECK = ROOT / "skills" / "analytics-optimizer" / "company_check.py"

TRACKER = """| Date | Company | Role | Location | Source | URL / Job ID | Posted | Score | Status | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| 2026-01-15 | Example Corp | Senior Backend Engineer | City A | Greenhouse | u1 | 2026-01-14 | 84 | Acknowledged | ack |
| 2026-01-15 | Sample Labs | Staff Engineer | City B | Lever | u2 | 2026-01-13 | 77 | Needs owner | q |
| 2026-01-16 | Example Corp | Lead Engineer | City A | Greenhouse | u3 | 2026-01-14 | 80 | Rejected | mail |
"""


@pytest.mark.unit
def test_title_and_location_filters():
    crit = common.load_criteria(None)
    crit["_locations"] = __import__("re").compile(r"london|remote", 2)
    assert common.title_ok("Senior Backend Engineer", crit)
    assert not common.title_ok("Engineering Manager", crit)
    assert not common.title_ok("Senior iOS Engineer", crit)
    assert common.location_ok("London, UK", crit)
    assert not common.location_ok("Austin, TX", crit)


@pytest.mark.unit
def test_parse_iso_variants():
    assert common.parse_iso("2026-01-02T03:04:05Z").year == 2026
    assert common.parse_iso(1767225600000).tzinfo is not None   # epoch ms
    assert common.parse_iso("2026-03-01").day == 1
    assert common.parse_iso("") is None
    flags = common.age_flags(common.parse_iso("2026-01-01"), datetime(2026, 1, 2, tzinfo=timezone.utc))
    assert flags["in_72h"] and flags["in_7d"]


@pytest.mark.unit
def test_dedupe_by_id_url_key_and_tracker(tmp_path):
    seen = tmp_path / "seen.jsonl"
    tracker = tmp_path / "tracker.md"
    tracker.write_text("applied to job 98765 earlier")
    raw = tmp_path / "raw.json"
    raw.write_text(json.dumps({"matches": [
        {"id": "1", "url": "u/1", "company": "A", "title": "Senior Engineer", "location": "London, UK"},
        {"id": "2", "url": "u/2", "company": "A", "title": "Senior  Engineer", "location": "London"},   # same key
        {"id": "98765", "url": "u/3", "company": "B", "title": "Staff Engineer", "location": "Berlin"},  # in tracker
        {"id": "4", "url": "u/4", "company": "C", "title": "Lead Engineer", "location": "Berlin"},
    ]}))
    out = tmp_path / "new.json"
    dedupe.main([str(raw), "--seen", str(seen), "--tracker", str(tracker), "--out", str(out)])
    assert [r["id"] for r in json.loads(out.read_text())] == ["1", "4"]
    dedupe.main([str(raw), "--seen", str(seen), "--tracker", str(tracker), "--out", str(out)])  # second run: all seen
    assert json.loads(out.read_text()) == []


@pytest.mark.unit
def test_score_thresholds():
    crit = common.load_criteria(None)
    role = {"title": "Senior Backend Engineer", "location": "London", "age_hours": 5,
            "content": "Java Kafka payments distributed systems. We offer visa sponsorship."}
    s = scorer.score(role, ["java", "kafka", "payments", "distributed"], ["payments"], ["London"], crit)
    assert s["score"] >= 70 and s["verdict"] == "apply"
    bad = scorer.score({"title": "Senior Backend Engineer", "location": "Nowhere", "content": "No visa sponsorship."},
                       ["rust", "haskell"], ["payments"], ["London"], crit)
    assert bad["verdict"] != "apply" and bad["sponsorship_refused_in_text"]


@pytest.mark.unit
def test_tracker_adapter_table_and_company_check(tmp_path):
    tr = tmp_path / "tracker.md"
    tr.write_text(TRACKER)
    out = subprocess.run([sys.executable, str(ADAPTER), str(tr)], capture_output=True, text=True, check=True).stdout
    assert "Example Corp" in out and "Sample Labs" not in out        # "Needs owner" rows are not applications
    assert "| rejected |" in out
    chk = subprocess.run([sys.executable, str(CHECK), "Example Corp", "Sample Labs", "--tracker", str(tr),
                          "--cap", "3", "--exclude", "Sample Labs"], capture_output=True, text=True, check=True).stdout
    assert "WARN" in chk and "BLOCK" in chk
