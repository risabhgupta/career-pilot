"""Unit tests for the v0.6.0 policy, ledger, inferred-answer and answer-bank additions. No network."""
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "pipeline"))

import answers  # noqa: E402
import handoff  # noqa: E402
import inferred  # noqa: E402
import ledger  # noqa: E402
import policy  # noqa: E402
import pcommon  # noqa: E402

BANK = """| Question pattern | Type | Answer | Scope | Approved | Policy |
|---|---|---|---|---|---|
| Outside business activity or conflict of interest | legal | No | all | 2026-01-01 | owner_default |
| Relatives or close relationships at the company | legal | No | all | 2026-01-01 | owner_default |
| Criminal record or regulatory discipline | legal | No | all | 2026-01-01 | owner_default |
| Credit event, CCJ, IVA or bankruptcy | legal | | all | | hold |
| Criminal conviction | legal | No | all | 2026-01-01 | owner_approved |
| PAN number | other | stored-by-mistake | all | 2026-01-01 | owner_approved |
| Notice period | notice | 30 days | all | 2026-01-01 | owner_default |
"""

TRACKER = """| Date | Company | Role | Location | Source | URL / Job ID | Posted | Score | Status | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| 2026-02-01 | Example Corp | Senior Backend Engineer | City A | Workday | https://example.wd1.myworkdayjobs.com/en-US/careers/job/City/Senior_JR1234567 | 2026-01-30 | 84 | Submitted | confirm: Thank you for applying; shot: shots/a.png |
| 2026-02-02 | Example Corp | Senior Backend Engineer | City A | Greenhouse | https://boards.greenhouse.io/example/jobs/1234567?jr=JR1234567 | 2026-01-30 | 84 | Submitted | confirm: received; shot: shots/b.png |
| 2026-02-03 | Example Corp | Staff Engineer | City A | Lever | https://jobs.lever.co/example/abc | 2026-01-30 | 80 | Acknowledged | confirm: ok; shot: c.png |
| 2026-02-03 | Example Corp | Data Engineer | City A | Lever | https://jobs.lever.co/example/def | 2026-01-30 | 80 | Submitted | confirm: ok; shot: d.png |
| 2026-02-04 | Sample Labs | Staff Engineer | City B | Ashby | https://jobs.ashbyhq.com/sample/1 | 2026-01-30 | 77 | Submitted | form filled |
| 2026-02-04 | Sample Labs | Platform Engineer | City B | Ashby | https://jobs.ashbyhq.com/sample/2 | 2026-01-30 | 77 | Needs owner | new question |
| 2026-02-05 | Globex Data | Backend Engineer | City A | Greenhouse | https://boards.greenhouse.io/globex/jobs/777777 | 2026-01-30 | 77 | Submitted | confirm: ok; shot: e.png |
"""


@pytest.mark.unit
def test_conflict_questions_follow_owner_default_but_legal_never_does():
    entries = answers.parse_bank(BANK)
    oba = answers.resolve("Do you have a conflict of interest or outside business activity?", entries)
    assert oba["action"] == "use" and oba["reason"] == "owner_default_policy" and oba["answer"] == "No"
    rel = answers.resolve("Do you have relatives or close relationships at the company?", entries)
    assert rel["action"] == "use"
    # criminal and credit questions are legal disclosures: owner_default is not enough
    crim = answers.resolve("Do you have a criminal record or regulatory discipline?", entries)
    assert crim["action"] == "hold" and crim["class"] == "legal_disclosure"
    credit = answers.resolve("Have you had a CCJ, IVA or bankruptcy in the last 5 years?", entries)
    assert credit["action"] == "hold" and credit["handoff_kind"] == "legal_disclosure"
    approved = answers.resolve("Any criminal conviction?", entries)
    assert approved["action"] == "use" and approved["reason"] == "owner_approved_sensitive"
    assert answers.resolve("What is your notice period?", entries)["action"] == "use"


@pytest.mark.unit
def test_id_numbers_are_never_taken_from_the_bank():
    entries = answers.parse_bank(BANK)
    for q in ("Please enter your PAN number", "Aadhaar number", "Passport number", "Social security number"):
        result = answers.resolve(q, entries)
        assert result["action"] == "hold" and result["answer"] is None, q
        assert result["handoff_kind"] == "id_number"
    assert answers.classify_question("Which pan do you cook with?") is None   # PAN is case-sensitive
    assert "id_number" in handoff.KINDS and "legal_disclosure" in handoff.KINDS
    queue = handoff.enqueue(None, {"kind": "id_number", "url": "https://example.com/apply", "company": "Example Corp"},
                            date(2026, 2, 1))
    assert queue["items"][0]["kind"] == "id_number"


@pytest.mark.unit
def test_heard_about_uses_the_real_source():
    assert answers.heard_about("careers_site") == "Careers site"
    assert answers.heard_about("careers_site", options=["Company website", "LinkedIn", "Other"]) == "Company website"
    assert answers.heard_about("linkedin", options=["Careers site", "LinkedIn"]) == "LinkedIn"
    assert answers.heard_about("board:Example Board", options=["Job board", "Other"]) == "Job board"
    assert answers.heard_about("careers_site", options=["Referral", "LinkedIn"]) != "Referral"


@pytest.mark.unit
def test_consent_rules():
    pol = {"consents": {"approved": [{"employer": "Example Corp", "kinds": ["background_check"], "approved_on": "2026-02-01"}]}}
    assert policy.consent_decision(pol, "marketing")["action"] == "untick"
    assert policy.consent_decision(pol, "privacy", required=True)["action"] == "tick"
    assert policy.consent_decision(pol, "background_check", "Example Corp Ltd")["action"] == "tick"
    assert policy.consent_decision(pol, "background_check", "Sample Labs")["action"] == "hold"
    assert policy.consent_decision(pol, "arbitration", "Example Corp")["action"] == "hold"
    assert policy.new_question_policy({"new_form_questions": {"policy": "infer_and_report"}}) == "infer_and_report"
    assert policy.new_question_policy({"new_form_questions": {"policy": "bogus"}}) == "hold"
    limits = policy.limits_for({"limits": {"per_company_cap": 2, "excluded_companies": ["Sample Labs"]}}, "Sample Labs Inc")
    assert limits["excluded"] is True and limits["cap"] == 2


@pytest.mark.unit
def test_example_policy_loads():
    pol = pcommon.load_yaml(ROOT / "bots/career-pilot/config_examples/application_policy.example.yaml")
    assert pol["id_numbers"]["policy"] == "owner_per_application"
    assert policy.new_question_policy(pol) == "infer_and_report"


@pytest.mark.unit
def test_ledger_counts_only_proven_submissions_and_flags_duplicates():
    report = ledger.check(ledger.parse_tracker(TRACKER), cap=3, excluded=["Globex Data"])
    assert report["counted"] == 5                        # Sample Labs has no confirm + shot
    assert [u["company"] for u in report["unproven"]] == ["Sample Labs"]
    assert len(report["duplicates"]) == 1
    assert report["duplicates"][0]["basis"] == "requisition id"
    cap = {c["company"]: c for c in report["cap"]}
    assert cap["Example Corp"]["used"] == 4 and cap["Example Corp"]["state"] == "over"
    assert [e["company"] for e in report["excluded"]] == ["Globex Data"]
    no_shot = TRACKER.replace("confirm: ok; shot: e.png", "confirm: ok")
    assert ledger.check(ledger.parse_tracker(no_shot))["counted"] == 4
    assert ledger.check(ledger.parse_tracker(no_shot), require=("confirm",))["counted"] == 5
    assert "Sample Labs" not in [c["company"] for c in report["cap"]]


@pytest.mark.unit
def test_ledger_duplicate_by_title_and_city():
    text = TRACKER.replace("Staff Engineer | City A | Lever | https://jobs.lever.co/example/abc",
                           "Senior Backend Engineer | City A | Lever | https://jobs.lever.co/example/abc")
    report = ledger.check(ledger.parse_tracker(text))
    assert any(d["basis"] == "company + title + city" for d in report["duplicates"])


@pytest.mark.unit
def test_ledger_cli_strict_exit(tmp_path, capsys):
    path = tmp_path / "t.md"
    path.write_text(TRACKER)
    assert ledger.main(["check", str(path)]) == 0
    assert ledger.main(["check", str(path), "--strict"]) == 2
    assert "possible duplicates: 1" in capsys.readouterr().out


@pytest.mark.unit
def test_inferred_answers_refuse_never_infer_topics_and_group_report(tmp_path):
    for q in ("Do you consent to AI screening?", "Any criminal record?", "Expected salary?",
              "Do you need visa sponsorship?", "Enter your PAN number", "Do you accept binding arbitration?"):
        assert inferred.refuse_reason(q), q
    assert inferred.refuse_reason("Which of these describes how you found us?") is None
    led = inferred.record(None, {"company": "Example Corp", "role": "Senior Backend Engineer",
                                 "question": "Years of Java experience?", "answer": "8",
                                 "basis": "CV dates"}, date(2026, 2, 1))
    with pytest.raises(ValueError):
        inferred.record(led, {"question": "Any criminal record?", "answer": "No", "basis": "x"})
    with pytest.raises(ValueError):
        inferred.record(led, {"question": "Favourite editor?", "answer": "vim", "basis": ""})
    again = inferred.record(led, {"company": "Example Corp", "role": "Senior Backend Engineer",
                                  "question": "Years of Java experience?", "answer": "8", "basis": "CV dates"})
    assert len(again["items"]) == 1
    text = inferred.render(again)
    assert "Example Corp" in text and "basis: CV dates" in text
    ident = again["items"][0]["id"]
    inferred.confirm(again, ident, corrected="9")
    assert again["items"][0]["status"] == "corrected" and "Nothing to confirm" in inferred.render(again)
    out = tmp_path / "inferred.yaml"
    assert inferred.main(["record", str(out), "--question", "Any criminal record?", "--answer", "No",
                          "--basis", "x", "--out", str(out)]) == 2
    assert not out.exists()
