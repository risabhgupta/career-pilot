"""Unit tests for the v0.6.0 dashboard builder and its privacy guard. No network."""
import datetime as dt
import json
import shutil
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from dashboard import core  # noqa: E402
import publish_dashboard  # noqa: E402

TZ = ZoneInfo("Asia/Bangkok")
NOW = dt.datetime(2026, 2, 10, 9, 0, tzinfo=TZ)

TRACKER = """| Date | Company | Role | Location | Source | URL / Job ID | Posted | Score | Status | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| 2026-02-01 | Example Corp | Senior Backend Engineer (JR1234567) | City A, India | LinkedIn → Greenhouse | https://example.com/1 | 2026-01-30 | 84 | Acknowledged | confirm: received; shot: a.png |
| 2026-02-02 | Sample Labs | Staff Engineer | Berlin | ATS API (Lever) | https://example.com/2 | 2026-01-30 | 77 | Interview 2026-02-12 15:00 | confirm: ok; shot: b.png |
| 2026-02-03 | Northwind Trading | Backend Engineer | London | Workday | https://example.com/3 | 2026-02-01 | 81 | Assessment due 2026-02-14 | confirm: ok |
| 2026-02-04 | Contoso Pay | Platform Engineer | Singapore | Greenhouse | https://example.com/4 | 2026-02-01 | 75 | Needs owner | new question |
| 2026-02-05 | Fabrikam Cloud | Lead Engineer | Not given | Ashby | https://example.com/5 | 2026-02-01 | 79 | Rejected | rejection mail |
"""


def make_root(tmp_path, tracker=TRACKER, extra=None):
    (tmp_path / "local" / "dashboard_state").mkdir(parents=True)
    (tmp_path / "local" / "tracker.md").write_text(tracker)
    for name, content in (extra or {}).items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content if isinstance(content, str) else json.dumps(content))
    return tmp_path


def config(**over):
    cfg = core.load_config(None)
    cfg["timezone"] = "Asia/Bangkok"
    cfg.update(over)
    return cfg


@pytest.mark.unit
def test_rows_skip_non_applications_and_clean_fields():
    rows = core.rows_from_tracker(TRACKER)
    names = [r["company"] for r in rows]
    assert "Contoso Pay" not in names            # Needs owner is not an application
    first = rows[0]
    assert first["role"] == "Senior Backend Engineer"   # requisition id stripped
    assert first["source"] == "Greenhouse"
    proofed = core.rows_from_tracker(TRACKER, require_proof=True)
    assert "Northwind Trading" not in [r["company"] for r in proofed]  # no screenshot


@pytest.mark.unit
def test_location_detection_never_guesses():
    assert core.detect_location("City A, India") == (None, "India")
    assert core.detect_location("Bangalore") == ("Bengaluru", "India")
    assert core.detect_location("Remote, somewhere") == (None, None)
    assert core.detect_location("Not given") == (None, None)


@pytest.mark.unit
def test_status_classes():
    assert core.status_class("Offer") == "offer"
    assert core.status_class("Rejected by email") == "rejected"
    assert core.status_class("Withdrawn") == "closed"
    assert core.status_class("Assessment due 2026-02-14") == "assessment"
    assert core.status_class("Interview invite") == "interview"
    assert core.status_class("Acknowledged") == "acknowledged"
    assert core.status_class("Submitted") == "submitted"


@pytest.mark.unit
def test_build_writes_site_and_is_idempotent(tmp_path):
    root = make_root(tmp_path)
    out = tmp_path / "out"
    first = core.build(config(), root, out, None, NOW)
    for name in ("index.html", "app.js", "dash.css", "base.css", "data.json"):
        assert (out / name).exists()
    assert 'name="robots" content="noindex,nofollow"' in (out / "index.html").read_text()
    assert first["tz_label"] == "Asia/Bangkok, UTC+7"
    assert len(first["rows"]) == 4
    assert {r["status"] for r in first["rows"]} == {"acknowledged", "interview", "assessment", "rejected"}
    later = NOW + dt.timedelta(hours=2)
    second = core.build(config(), root, out, json.loads((out / "data.json").read_text()), later)
    assert second["hash"] == first["hash"] and second["generated_at"] == first["generated_at"]


@pytest.mark.unit
def test_events_come_only_from_stated_dates(tmp_path):
    root = make_root(tmp_path)
    data = core.build_data(config(), root, NOW)
    kinds = {e["type"]: e for e in data["upcoming"]}
    assert kinds["interview"]["start"].startswith("2026-02-12T15:00")
    assert kinds["assessment"]["deadline"] is True and kinds["assessment"]["start"].startswith("2026-02-14T23:59")
    # a stored event for the same company and day wins over the derived one
    stored = {"items": [{"id": "x", "company": "Sample Labs", "title": "Screen", "type": "interview",
                         "start": "2026-02-12T16:00:00+07:00", "end": "2026-02-12T16:30:00+07:00"}]}
    root2 = make_root(tmp_path / "b", extra={"local/dashboard_state/upcoming.json": stored})
    merged = core.build_data(config(), root2, NOW)["upcoming"]
    assert [e["title"] for e in merged if e["company"] == "Sample Labs"] == ["Screen"]


@pytest.mark.unit
def test_actions_resolve_and_handoff_reasons_are_not_copied(tmp_path):
    actions = {"items": [
        {"id": "a", "priority": "high", "title": "Fabrikam Cloud: sign-in", "since": "2026-02-01",
         "resolve_regex": "^fabrikam"},
        {"id": "b", "priority": "low", "title": "Check cap", "detail": "d"},
        {"id": "c", "priority": "low", "title": "Hidden", "done": True},
    ]}
    handoff = ("schema_version: '1.0'\nitems:\n- id: h1\n  kind: legal_disclosure\n  company: Contoso Pay\n"
               "  role: Platform Engineer\n  url: https://example.com/apply\n  why: a criminal record question\n"
               "  created: 2026-02-04\n  status: open\n")
    inferred = "items:\n- {id: i1, status: unconfirmed}\n- {id: i2, status: confirmed}\n"
    root = make_root(tmp_path, extra={"local/dashboard_state/actions.json": actions,
                                      "local/handoff.yaml": handoff, "local/inferred.yaml": inferred})
    data = core.build_data(config(), root, NOW)
    titles = [a["title"] for a in data["actions"]]
    assert "Fabrikam Cloud: sign-in" not in titles and data["resolved_actions"] == ["Fabrikam Cloud: sign-in"]
    assert "Check cap" in titles and "Hidden" not in titles
    assert any(t.startswith("Contoso Pay Platform Engineer:") for t in titles)
    assert "1 inferred form answer to confirm" in titles
    assert "criminal" not in json.dumps(data).lower()
    assert core.privacy_check(data) == []


@pytest.mark.unit
@pytest.mark.parametrize("text,label", [
    ("write to someone@example.org", "email"),
    ("call +66 2 000 0000", "phone-like number"),
    ("".join(["ABCDE", "1234", "F"]), "tax-id shape"),
    (" ".join(["1234", "5678", "9012"]), "national-id shape"),
    ("expected GBP 90000", "salary figure"),
    ("45" + " LPA", "salary figure"),
    ("password: abc", "secret or credential"),
    ("had a CCJ", "credit or criminal detail"),
    ("passport copy", "ID document or DOB"),
], ids=["email", "phone", "tax-id", "national-id", "salary-ccy", "salary-lpa", "secret", "credit", "id-doc"])
def test_privacy_guard_blocks_pii_shapes(text, label):
    # values are assembled in code so this file stays clean under scripts/pii_scan.py
    problems = core.privacy_check({"rows": [{"company": text}]})
    assert label in [p[0] for p in problems]


@pytest.mark.unit
def test_privacy_guard_denylist_allowlist_and_field_names():
    assert core.privacy_check({"a": "Ada Lovelace applied"}, deny_terms=["ada lovelace"])[0][0] == "deny-listed term"
    assert core.privacy_check({"a": "Vault Bank"}, allow=["vault"]) == []
    assert core.privacy_check({"a": "Vault Bank"})[0][0] == "secret or credential"
    assert ("forbidden field name", "email") in core.privacy_check({"items": [{"email": "x"}]})
    assert core.privacy_check({"rows": [{"company": "Pan-European Pay"}]}) == []   # PAN is case-sensitive


@pytest.mark.unit
def test_build_refuses_to_write_when_guard_trips(tmp_path):
    bad = TRACKER.replace("Example Corp", "someone@example.org Corp")
    root = make_root(tmp_path, tracker=bad)
    out = tmp_path / "out"
    with pytest.raises(core.PrivacyBlock):
        core.build(config(), root, out, None, NOW)
    assert not out.exists()


@pytest.mark.unit
def test_cli_build_returns_3_on_block_and_0_on_success(tmp_path, monkeypatch, capsys):
    root = make_root(tmp_path)
    cfg = tmp_path / "dash.yaml"
    cfg.write_text(f"timezone: Asia/Bangkok\ntracker: {root / 'local' / 'tracker.md'}\n"
                   f"state_dir: {root / 'local' / 'dashboard_state'}\nhandoff: {root / 'none.yaml'}\n"
                   f"inferred: {root / 'none2.yaml'}\n")
    monkeypatch.setattr(publish_dashboard, "ROOT", Path("/"))
    assert publish_dashboard.main(["build", "--config", str(cfg), "--out", str(tmp_path / "site")]) == 0
    assert "rows=4" in capsys.readouterr().out
    (root / "local" / "tracker.md").write_text(TRACKER.replace("Sample Labs", "a@b.org Labs"))
    assert publish_dashboard.main(["build", "--config", str(cfg), "--out", str(tmp_path / "site2")]) == 3
    assert "PRIVACY BLOCK" in capsys.readouterr().out


@pytest.mark.unit
def test_publish_requires_remote_and_token(tmp_path, monkeypatch, capsys):
    cfg = tmp_path / "dash.yaml"
    cfg.write_text("timezone: UTC\n")
    assert publish_dashboard.main(["publish", "--config", str(cfg)]) == 2
    cfg.write_text("timezone: UTC\npublish:\n  remote: https://github.com/example/pages.git\n  token_env: CP_TEST_TOKEN\n")
    monkeypatch.delenv("CP_TEST_TOKEN", raising=False)
    assert publish_dashboard.main(["publish", "--config", str(cfg)]) == 2
    assert "CP_TEST_TOKEN is not set" in capsys.readouterr().out


@pytest.mark.unit
def test_publish_pushes_once_and_is_idempotent(tmp_path, monkeypatch, capsys):
    import subprocess
    bare = tmp_path / "pages.git"
    seed = tmp_path / "seed"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    (seed / "README.md").write_text("pages\n")
    for cmd in (["add", "."], ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "init"],
                ["remote", "add", "origin", str(bare)], ["push", "-q", "origin", "main"]):
        subprocess.run(["git", *cmd], cwd=seed, check=True)
    root = make_root(tmp_path / "root")
    cfg = tmp_path / "dash.yaml"
    cfg.write_text(
        f"timezone: Asia/Bangkok\ntracker: {root / 'local' / 'tracker.md'}\n"
        f"state_dir: {root / 'local' / 'dashboard_state'}\nhandoff: {root / 'none.yaml'}\n"
        f"inferred: {root / 'none2.yaml'}\npublish:\n  remote: {bare}\n  branch: main\n  subdir: job-search\n"
        f"  work_dir: {tmp_path / 'work'}\n  token_env: CP_TEST_TOKEN\n")
    monkeypatch.setenv("CP_TEST_TOKEN", "not-a-real-token")
    monkeypatch.setattr(publish_dashboard, "ROOT", Path("/"))
    assert publish_dashboard.main(["publish", "--config", str(cfg)]) == 0
    assert "pushed" in capsys.readouterr().out
    shown = subprocess.run(["git", "--git-dir", str(bare), "show", "main:job-search/data.json"],
                           capture_output=True, text=True, check=True).stdout
    assert json.loads(shown)["rows"][0]["company"] == "Example Corp"
    assert publish_dashboard.main(["publish", "--config", str(cfg)]) == 0
    assert "no changes; nothing to commit" in capsys.readouterr().out
    assert "not-a-real-token" not in subprocess.run(["git", "config", "--list"], cwd=tmp_path / "work",
                                                     capture_output=True, text=True).stdout


@pytest.mark.unit
def test_shipped_examples_build_and_pass_the_guard(tmp_path):
    ex = ROOT / "bots" / "career-pilot" / "config_examples"
    cfg = core.load_config(str(ex / "dashboard.example.yaml"))
    assert cfg["timezone"] == "Europe/London" and cfg["publish"]["subdir"] == "job-search"
    assert cfg["cap_per_company"] == 3
    tracker = (ROOT / "bots" / "career-pilot" / "templates" / "tracker.example.md").read_text()
    root = make_root(tmp_path, tracker=tracker, extra={
        "local/dashboard_state/upcoming.json": (ex / "dashboard_upcoming.example.json").read_text(),
        "local/dashboard_state/actions.json": (ex / "dashboard_actions.example.json").read_text(),
        "local/dashboard_state/overrides.json": (ex / "dashboard_overrides.example.json").read_text(),
    })
    data = core.build(config(), root, tmp_path / "site", None, NOW)
    assert data["rows"] and data["upcoming"] and data["actions"]


PIPE_TRACKER = """| Date | Company | Role | Location | Source | URL / Job ID | Posted | Score | Status | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| 2026-02-01 | Example Corp | Staff Engineer \\| Platform | City A | Greenhouse | https://example.com/1 | 2026-01-30 | 84 | Backlog | queued |
| 2026-02-02 | Example Corp | Senior Engineer | Platform | City A | Greenhouse | https://example.com/2 | 2026-01-30 | 84 (Java, Kafka) | Backlog | queued |
| 2026-02-03 | Sample Labs | Data Engineer | City B | Lever | https://example.com/3 | 2026-01-30 | 70 | Submitted | confirm: ok; shot: b.png |
"""


@pytest.mark.unit
def test_pipe_in_role_does_not_publish_backlog_as_submitted():
    rows = core.rows_from_tracker(PIPE_TRACKER)
    by_role = {row["role"]: row["status_label"] for row in rows}
    assert "Staff Engineer | Platform" not in by_role
    assert "Senior Engineer | Platform" not in by_role
    assert by_role == {"Data Engineer": "Submitted"}


@pytest.mark.unit
def test_explicit_null_cap_reaches_dashboard_data(tmp_path):
    path = tmp_path / "dash.yaml"
    path.write_text("cap_per_company: null\ntimezone: Asia/Bangkok\n")
    cfg = core.load_config(str(path))
    assert cfg["cap_per_company"] is None
    data = core.build_data(config(cap_per_company=None), make_root(tmp_path), NOW)
    assert data["cap_per_company"] is None


def _application(company):
    return {
        "n": 1, "company": company, "role": "Engineer", "location": "City A",
        "country": "Not stated", "source": "Greenhouse", "applied": "2026-02-01",
        "status": "submitted", "status_label": "Submitted", "updated": "2026-02-01",
    }


@pytest.mark.unit
def test_insights_company_list_follows_the_cap(tmp_path):
    node = shutil.which("node")
    if not node:
        pytest.skip("node is required to render app.js")
    script = ROOT / "tests" / "unit" / "render_insights.js"
    app_js = ROOT / "scripts" / "dashboard" / "site" / "app.js"

    def render(cap, rows):
        payload = {
            "title": "Job search dashboard",
            "timezone": "UTC",
            "tz_short": "UTC",
            "tz_label": "UTC",
            "generated_label": "1 Feb 2026",
            "cap_per_company": cap,
            "first_day": "2026-02-01",
            "rows": rows,
            "upcoming": [],
            "actions": [],
            "resolved_actions": [],
        }
        dest = tmp_path / f"data-{cap}.json"
        dest.write_text(json.dumps(payload))
        proc = subprocess.run([node, str(script), str(dest), str(app_js)], capture_output=True, text=True, check=False)
        assert proc.returncode == 0, proc.stderr
        return json.loads(proc.stdout)

    def company_table(report):
        tables = [item for item in report["tables"] if item["headers"][:1] == ["Company"]]
        return tables[-1] if tables else None

    small = (
        [_application("Alpha Co")] * 4
        + [_application("Beta Co")] * 3
        + [_application("Gamma Co")] * 2
        + [_application("Delta Co")]
    )
    capped = render(3, small)
    assert "Companies near the 3-application cap" in capped["headings"]
    assert "Companies with the most applications" not in capped["headings"]
    table = company_table(capped)
    assert table["headers"] == ["Company", "Used", "Slots left"]
    names = [row[0] for row in table["rows"]]
    assert names == ["Alpha Co", "Beta Co", "Gamma Co"]
    assert "4/3" in table["rows"][0][1] and "0 (over)" in table["rows"][0][2]
    assert "2/3" in table["rows"][2][1] and table["rows"][2][2] == "1"

    open_cap = render(None, small)
    assert "Companies with the most applications" in open_cap["headings"]
    assert "Companies near the 3-application cap" not in open_cap["headings"]
    listed = company_table(open_cap)
    assert listed["headers"] == ["Company", "Applications"]
    assert [row[0] for row in listed["rows"]] == ["Alpha Co", "Beta Co"]
    assert [row[1] for row in listed["rows"]] == ["4", "3"]

    wide = [_application("Peak Co (Remote)")] * 5
    for i in range(1, 15):
        wide += [_application(f"N{i:02d}")] * 3
    top = company_table(render(None, wide))
    assert [row[0] for row in top["rows"]][0] == "Peak Co"
    assert len(top["rows"]) == 12
    assert "N12" not in [row[0] for row in top["rows"]]
    assert "(Remote)" not in top["rows"][0][0]

    quiet = render(None, [_application("Only Co"), _application("Only Co")])
    assert company_table(quiet) is None
    assert any("No company has 3 or more applications." in line for line in quiet["muted"])
