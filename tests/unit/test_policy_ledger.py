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
import status  # noqa: E402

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


COUNTRY_BANK = """| Question pattern | Type | Answer | Scope | Approved | Policy |
|---|---|---|---|---|---|
| Will you require visa sponsorship in the United States? | sponsorship | No, United States | United States | 2026-01-01 | owner_approved |
| Will you require visa sponsorship in the United Kingdom? | sponsorship | Yes, United Kingdom | United Kingdom | 2026-01-01 | owner_approved |
| Will you require visa sponsorship in Germany? | sponsorship | Yes, Germany | Germany | 2026-01-01 | owner_approved |
| Will you require visa sponsorship in Ireland? | sponsorship | Yes, Ireland | Ireland | 2026-01-01 | owner_approved |
| Notice period | notice | 30 days | all | 2026-01-01 | owner_approved |
| visa sponsorship | sponsorship | Ask owner | all | | hold |
"""

PIPE_TRACKER = """| Date | Company | Role | Location | Source | URL / Job ID | Posted | Score | Status | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| 2026-02-01 | Example Corp | Staff Engineer \\| Platform | City A | Greenhouse | https://example.com/jobs/1 | 2026-01-30 | 84 | Backlog | queued |
| 2026-02-02 | Example Corp | Senior Engineer | Platform | City A | Greenhouse | https://example.com/jobs/2 | 2026-01-30 | 84 (Java, Kafka) | Backlog | queued |
| 2026-02-03 | Sample Labs | Data Engineer | City B | Lever | https://example.com/jobs/3 | 2026-01-30 | 70 | Submitted | confirm: ok \\| note; shot: b.png |
| 2026-02-04 | Northwind Trading | Backend Engineer | City A | Greenhouse | https://example.com/jobs/4 | 2026-01-30 | 81 | Submitted | confirm: ok | shot: c.png |
"""


@pytest.mark.unit
def test_country_names_do_not_false_positive():
    assert answers._countries("Please tell us your notice period") == set()
    assert answers._countries("How did you hear about us?") == set()
    assert answers._countries("https://example.wd1.myworkdayjobs.com/en-US/careers") == set()
    assert answers._countries("Bank of America") == set()
    assert answers._countries("South America") == set()
    assert answers._countries("North America") == set()
    assert answers._countries("New England") == set()
    assert answers._countries("Ukraine") == set()
    assert answers._countries("Indiana") == set()
    assert answers._countries("American Indian") == set()
    assert "us" in answers._countries("in the US")
    assert "us" in answers._countries("in the us")
    assert "us" in answers._countries("U.S. citizen")
    assert "us" in answers._countries("visa sponsorship in the USA")
    assert "us" in answers._countries("work in America")
    assert "us" in answers._countries("non-US citizen")
    assert answers._countries("British Columbia") == {"canada"}
    assert answers._countries("Northern Ireland") == {"uk"}
    assert answers._countries("Ireland") == {"ireland"}
    assert answers._countries("Germany") == {"germany"}
    assert answers._countries("France") == {"france"}
    assert answers._countries("Europe") == {"eu"}
    assert answers._countries("the EU") == {"eu"}
    assert answers._countries("eu") == set()
    assert answers._countries("queue") == set()
    assert {"united", "states", "kingdom"} <= answers._COUNTRY_OVERLAP_SKIP


@pytest.mark.unit
def test_country_specific_rows_match_only_that_country():
    entries = answers.parse_bank(COUNTRY_BANK)

    def used(question):
        result = answers.resolve(question, entries)
        return result["action"], result.get("answer")

    assert used("Will you require visa sponsorship in the United States?") == ("use", "No, United States")
    assert used("Will you require visa sponsorship in the USA?") == ("use", "No, United States")
    assert used("Will you require visa sponsorship in the UK?") == ("use", "Yes, United Kingdom")
    assert used("Will you require visa sponsorship in Germany?") == ("use", "Yes, Germany")
    assert used("Will you require visa sponsorship in Ireland?") == ("use", "Yes, Ireland")
    # Northern Ireland is the UK, not the Ireland row.
    assert used("Will you require visa sponsorship in Northern Ireland?") == ("use", "Yes, United Kingdom")
    # Word overlap would clear the 0.6 bar; the country gate is what blocks these.
    assert used("Will you require visa sponsorship? Please tell us.") == ("hold", None)
    assert used("Will you require visa sponsorship in France?") == ("hold", None)
    assert used("Will you require visa sponsorship in Europe?") == ("hold", None)
    assert used("Will you require visa sponsorship in Canada?") == ("hold", None)
    assert used("Will you require visa sponsorship in South America?") == ("hold", None)
    assert used("Will you require visa sponsorship in British Columbia?") == ("hold", None)
    # A pattern that names no country still matches a question that names one.
    notice = answers.resolve("What is your notice period in Germany?", entries)
    assert notice["action"] == "use" and notice["answer"] == "30 days"
    assert answers._matches("sponsorship in Europe", "sponsorship in the EU") is True
    assert answers._matches("sponsorship in Europe", "sponsorship in Germany") is False


@pytest.mark.unit
def test_plain_tracker_rows_split_as_before():
    example = (ROOT / "bots/career-pilot/templates/tracker.example.md").read_text()
    for line in example.splitlines():
        if not line.strip().startswith("|"):
            continue
        legacy = [cell.strip() for cell in line.strip().strip("|").split("|")]
        assert pcommon.split_markdown_row(line) == legacy


@pytest.mark.unit
def test_role_pipe_does_not_move_status():
    rows = {row["role"]: row for row in ledger.parse_tracker(PIPE_TRACKER)}
    assert rows["Staff Engineer | Platform"]["status"] == "Backlog"
    assert rows["Senior Engineer | Platform"]["status"] == "Backlog"
    assert rows["Senior Engineer | Platform"]["score"] == "84 (Java, Kafka)"
    assert rows["Data Engineer"]["status"] == "Submitted"
    assert rows["Data Engineer"]["evidence"] == "confirm: ok | note; shot: b.png"
    assert rows["Backend Engineer"]["status"] == "Submitted"
    assert rows["Backend Engineer"]["evidence"] == "confirm: ok | shot: c.png"
    report = ledger.check(ledger.parse_tracker(PIPE_TRACKER))
    assert report["counted"] == 2
    assert report["unproven"] == []
    parsed = {row["role"]: row["status"] for row in status.parse_tracker(PIPE_TRACKER)}
    assert parsed["Senior Engineer | Platform"] == "Backlog"
    assert parsed["Staff Engineer | Platform"] == "Backlog"
