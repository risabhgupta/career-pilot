# Changelog

All notable changes to this project are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versioning: [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Fixed

- Insights no longer invents a 3-application cap when `cap_per_company` is null.
  The section is "Companies with the most applications" (3 or more, top 12) and
  has no slots-left column. A set cap still lists companies near that cap.
- A country-specific answer-bank row matches only a question that names the
  same country. It does not match a different country, or a question that names
  none. "us" is not the United States, and a Germany row does not match France
  or Europe. `answer-bank` 1.2.
- Tracker rows split on unescaped pipes. A role title that contains `\|` or a
  raw pipe keeps Status in the status column, so a backlog row is not shown as
  submitted with a numeric status.

## [0.6.0] - 2026-12-06

Operating rules become policy, portals get a playbook, and the job search gets
a dashboard. Everything is generic: no owner data, example values only.

### Added

- Dashboard: `scripts/publish_dashboard.py` and `scripts/dashboard/`. A static,
  `noindex`, six-tab site (Overview, Upcoming, Applications, Insights, Action
  needed, Daily digest) built from the tracker, state files, handoff queue and
  inferred-answer ledger. A privacy guard refuses to write when it finds an email,
  phone, ID number, salary figure, secret, credit or criminal detail, a forbidden
  field name or a deny-listed term. Idempotent publish to any GitHub Pages
  repository with a repository-scoped token read from an environment variable.
  Guide: `docs/dashboard.md`. Tests: `tests/unit/test_dashboard.py`.
- Skills `portal-operations` and `dashboard-publisher`, and
  `knowledge/portal_playbook.md`: Workday quirks, guest apply, vault-created
  portal accounts, mailbox codes, one browser at a time, the owner-input queue and
  portal coverage by region.
- `scripts/pipeline/policy.py`, `application_policy.example.yaml` and
  `schemas/application_policy.schema.json`: the owner's standing form rules
  (new-question policy, legal disclosures, conflict questions, consents with
  per-employer approvals, ID numbers, how-heard default, notice and start date,
  cap and exclusions, evidence).
- `scripts/pipeline/inferred.py`: ledger of inferred answers with a required
  basis, grouped report, confirm and correct. Refuses legal, credit, ID, consent,
  pay and immigration topics.
- `scripts/pipeline/ledger.py`: a submission counts only with `confirm:` and
  `shot:` evidence; possible-duplicate detection (same requisition id, or same
  company, title and city), cap and excluded-company checks.
- `answers.py`: question classes `id_number`, `legal_disclosure` and `conflict`
  with `class` and `handoff_kind` on holds; policy `owner_default` (standing answer
  for conflict-style questions only); `heard_about()`.
- Owner-handoff kinds `id_number`, `legal_disclosure`, `role_choice`,
  `possible_duplicate` and `portal_signup`.
- Dashboard config, upcoming, actions and overrides examples under
  `bots/career-pilot/config_examples/`.
- Routine parameters `application_policy`, `refresh_dashboard` and
  `dashboard_config`; presets set `unknown_question_policy`.

### Changed

- `auto-apply-job-cycle` 2.3: policy-driven answers, consents and IDs, inference
  ledger, duplicate check before submitting, proof rule, dashboard refresh (step 9c).
- `answer-bank` 1.1, `owner-handoff` 1.1, `job-digest` 1.3 (ledger findings and
  dashboard link), `getting-started-job-assistant` 1.4 (policy and dashboard setup).
- Guardrails: ID numbers come from the owner per application and are never
  stored; legal and credit answers are asked once and stored; a submission needs
  confirmation text and a screenshot; possible duplicates are queued, not withdrawn.
- `auto-apply-every-2h` and `morning-digest` refresh the dashboard after each run.
- Tracker status `Offer` is a reply in the dashboard and gets its own colour.

### Fixed

- Markdown lint: blank lines around headings and lists in
  `skills/auto-apply-job-cycle/SKILL.md`.

## [0.5.0] - 2026-12-03

Post-application loop: hiring inbox, approved pay, offers, handoffs, briefs,
answer-bank holds and a quiet-period follow-up. Drafts only. See
[docs/product-research.md](docs/product-research.md).

### Added

- `scripts/pipeline/`: inbox classification, tracker and calendar proposals,
  compensation approval gate, offer comparison, owner handoff queue, interview
  brief, answer-bank resolver and follow-up cadence. Unit tests in
  `tests/unit/test_pipeline.py`.
- Skills `hiring-inbox`, `comp-offers`, `owner-handoff`, `interview-brief`,
  `answer-bank` and `application-followup`.
- Routines `inbox-triage` (weekdays 07:30) and `follow-up-cadence`
  (Wednesdays 09:00). Both ship disabled.
- Example comp policy, offers, handoff queue, inbox messages, interview brief
  input and follow-up rows under `bots/career-pilot/config_examples/`.
- Answer bank columns for type and policy. Conflict, outside-business,
  relatives and criminal-record rows are holds, not a default No.
- Tracker status `Offer`.

### Changed

- Guardrails, safety notes, capabilities, README and `llms.txt` cover the new
  loop. Pay on a form requires `comp.py` to return use. Assessment links stay
  unopened. Follow-up drafts wait `min_followup_days` (default 7).

## [0.4.0] - 2026-12-02

Renamed to **Career Pilot** and brought the repository up to date with the running assistant.

### Added

- `scripts/discovery/`: read-only ATS sweep (Greenhouse, Lever, Ashby, SmartRecruiters,
  Workable, Recruitee, Personio), LinkedIn logged-out guest search with 429 stop and resume,
  Workday CXS search, Arbeitnow feed, dedupe against `seen.jsonl` and the tracker, and a
  0-100 scoring script; unit tests in `tests/unit/test_discovery.py`.
- `skills/analytics-optimizer/tracker_adapter.py` and `company_check.py`: normalise a tracker
  (strict table or free-form log) for analytics, and a per-company pre-flight (cap, excluded
  companies, recent rejections, silent applications).
- `referral-scan` routine and a rewritten `referral-finder` skill: draft-only referral
  discovery from a LinkedIn data export, two-way email correspondents and public sources,
  with +4 / +7 day follow-up tracking.
- `unknown_question_policy` (`hold` default, `infer_and_report` opt-in) and
  `heard_about_default` routine parameters; "How did you hear about us?" is answered from
  the real source.
- `auto-apply-job-cycle` v2.1: overlap lock, source rotation, pre-flight checks (sponsorship,
  years of experience, seniority, hard requirements, truthful-fill check), minimum-per-round
  guarantee via widening rings, analytics line in the report.
- `docs/capabilities.md`, `config_examples/search_criteria.example.yaml` and `boards.example.json`.
- `interview-prep-assistant`, `job-digest`, `getting-started-job-assistant` and
  `ats-cv-builder` updated with operating rules from daily use (assessment handling,
  `[owner to fill]` story gaps, same-day digest edits, referral and analytics blocks,
  CV-variant limit, keyword-gap questions).

### Changed

- Project and bot renamed to **Career Pilot**; `bots/job-search-manager/` is now
  `bots/career-pilot/` with `id: career-pilot` (this also fixes `validate.py`'s
  "id must equal folder name" error). README rewritten with capabilities, routines,
  architecture and safety rules.
- **Safety:** LinkedIn is read-only and logged-out. The earlier multi-channel / dual-channel
  Easy Apply behaviour and the connection-request and profile-view quotas are removed; the
  presets now ship with Easy Apply and aggregator apply off, one channel per role, and
  LinkedIn actions at 0.
- `analytics-optimizer` skill rewritten around the adapter, engine and per-company check;
  `referral-finder` no longer cites unsourced statistics.

## [0.3.0] - 2026-11-23

### Added

**Configuration Wizard CLI:**

- Interactive setup wizard (scripts/configure.py, 600+ lines)
- Step-by-step profile configuration
- Auto-generates candidate_profile.yaml, answer_bank.md, tracker.md
- Creates directory structure
- Generates initial CV
- 10-minute onboarding vs 1+ hour manual setup

**MCP Server Infrastructure:**

- Email MCP server (mcp-servers/email/server.py, 272 lines)
  - Tools: read_emails, search_job_alerts, send_email_draft, get_confirmation_codes
  - IMAP/SMTP integration
  - Job alert extraction
  - OTP/verification code parsing

- Browser MCP server (mcp-servers/browser/server.py, 410 lines)
  - Tools: navigate, fill_form, click_element, select_dropdown, upload_file
  - Tools: screenshot, extract_text, wait_for_element, execute_javascript
  - Tools: get_cookies, set_cookies, close_browser
  - Playwright automation with anti-detection
  - File upload support

- Vault MCP server (mcp-servers/vault/server.py, 365 lines)
  - Tools: store_credential, retrieve_credential, list_credentials
  - Tools: generate_password, delete_credential
  - 1Password CLI integration
  - Bitwarden CLI integration
  - Secure credential management

- Job Boards MCP server (mcp-servers/job-boards/server.py, 220 lines)
  - Tools: search_jobs, get_job_details, search_greenhouse, search_lever
  - Adzuna API integration
  - Greenhouse public API
  - Lever public API

- MCP servers README (comprehensive setup guide)

**Routine Parameter Presets:**

- aggressive.yaml - High volume (100 apps/round, every 1h, 65% threshold)
- balanced.yaml - Default strategy (70 apps/round, every 2h, 70% threshold)
- selective.yaml - Quality focus (20 apps/round, every 4h, 80% threshold)
- quality-first.yaml - Dream jobs only (10 apps/round, daily, 85% threshold)

**Documentation:**

- V0.3.0_PLAN.md with implementation roadmap
- MCP servers setup and troubleshooting guide
- Routine preset comparison and use cases

### Technical Details

**MCP Servers:**

- 1,267 lines of server code
- Full async/await support
- Error handling and status reporting
- Environment-based configuration
- Claude Desktop integration ready

**Routine Presets:**

- 4 strategies for different job search scenarios
- Benchmarks and expected outcomes
- Use case recommendations
- Warning flags for each strategy

**Test Suite:**

- 37+ tests (unit, integration, e2e)
- pytest framework with fixtures
- Mocked data for deterministic testing
- Coverage for analytics, ATS optimization, tracker parsing
- Integration tests for complete workflows

**HTML Templates:**

- 2 responsive email templates (350+ lines HTML/CSS)
- Inline CSS for email client compatibility
- Mobile-responsive design
- Color-coded metrics (green/yellow/red status)
- Charts and visualizations (trend, funnel, comparisons)

**Error Recovery:**

- Comprehensive documentation (200+ lines)
- Health check script (100+ lines Python)
- Dead letter queue tracking
- Exponential backoff (1h, 2h, 4h, 8h, 24h)
- Circuit breaker pattern
- Checkpoint/resume for crash recovery

**Testing Infrastructure:**

- pytest configuration (pytest.ini)
- Test directory structure (tests/unit, tests/integration, tests/e2e)
- Shared fixtures (conftest.py)
- Unit tests for analytics_engine.py (18 tests)
- Unit tests for optimize_ats.py (15 tests)
- Integration tests for tracker→analytics workflow (4 tests)

**Rich HTML Digest Reports:**

- Email template (email_template.html) - Responsive, mobile-friendly
- Weekly summary template (weekly_summary.html) - Charts, funnel, insights
- Metric cards with color-coded status (success/warning/danger)
- Source performance tables
- Resume version comparison
- Actionable recommendations

**Error Recovery System:**

- Error recovery knowledge documentation (error_recovery.md)
- Exponential backoff retry strategy (5 attempts, 1h → 24h delays)
- Dead letter queue template (failed_applications.example.yaml)
- Health check script (health_check.py) - Pre-routine verification
- Circuit breaker pattern for failing connectors
- Checkpoint & resume logic for long-running operations

### Progress

v0.3.0: 100% complete ✅

- ✅ Configuration wizard
- ✅ All 4 MCP servers (email, browser, vault, job-boards)
- ✅ Routine presets (4 strategies)
- ✅ Test suite (pytest + 37+ tests)
- ✅ HTML reports (2 templates)
- ✅ Error recovery (docs + health checks + DLQ)

## [0.2.1] - 2026-11-23

### Fixed

- `analytics_engine.py`: previous-period trend was always +0.0%; ATS acknowledgements ("submitted", "under review") no longer count as replies; funnel is cumulative; applications younger than `--min-age-days` (default 14) are not judged; `--min-sample` gate before recommendations; role types match whole words; later tables and `| --- |` rows parsed; medium-priority advice printed; summary interview count matches the funnel. Added `--tracker`, `--dry-run`, `--min-age-days`, `--min-sample`.
- `optimize_ats.py`: reads PDF/DOCX resumes and strips HTML from JDs; word-form matching; keeps C++, C#, CI/CD, Go; acronyms and skills match whole words only; under-used keywords no longer reported as stuffed; no double penalty for gaps; tips no longer suggest claiming experience; dropped outdated "DOCX beats PDF" advice; warns on 404/JS-only JD pages.
- CI: narrow per-file allowlist (`scripts/pii_allowlist.txt`) for fictional salary examples; markdown lint errors fixed; schema colour field accepts lowercase hex; CV-version example validated against its schema.

### Changed

- Docs and skills reworded so referral and interview features stay draft-only and fact-based (no automated LinkedIn actions, no invented STAR numbers or salaries).

## [0.2.0] - 2026-11-23

### Added

**Analytics & Metrics:**

- `analytics-optimizer` skill: Track response rates, interview conversion, offer rates by source/version/role type
- `analytics_engine.py` script: Automated metrics computation and recommendation generation
- Analytics reporting system with weekly summaries and actionable insights
- North-star metric tracking (response rate target: 5-10%)

**Resume Optimization:**

- Resume A/B testing system with multiple targeted versions (technical, leadership, GenAI specialist, fullstack, startup)
- `cv_version.schema.json`: Schema for defining resume variants with performance tracking
- `cv_versions.example.yaml`: 5 pre-built resume versions with different emphasis
- `optimize_ats.py` script: ATS keyword analysis, density checking, acronym expansion
- 98 common technical acronym expansions
- Skill categorization by domain (languages, frameworks, databases, cloud, AI/ML)
- Match score algorithm (0-100) for job-resume alignment

**LinkedIn Safety:**

- `linkedin_safety.md`: Comprehensive 2025-2026 rate limit guidelines
- `linkedin_state.yaml`: Activity tracking, acceptance rate monitoring, warm-up protocol
- Business hours enforcement (Mon-Fri 9am-6pm, no weekends)
- Human behavior mimicry (randomized timing, natural patterns)
- Automatic throttling if acceptance rate drops below 25%
- Warm-up protocol for new/inactive accounts (gradual ramp over 5 weeks)

**Application Validation:**

- `validation_rules.md`: 10-category pre-flight validation system
- Confidence scoring (0-100) with auto-apply thresholds (≥70% apply, <50% skip)
- Review queue for flagged applications (50-69% confidence)
- Truthfulness checks (never auto-fill false information)
- Salary validation (±20% market rate), skills match (≥60%), experience match (±2 years)

**Company Intelligence:**

- `company_history.yaml`: Track all applications per company with response rates
- Automatic blacklist after 3 no-responses → 1 year cooldown
- Per-company application limits (max 5 lifetime, 2/year, 1/quarter)
- Cooldown policies (90-730 days depending on outcome)

**Interview Preparation:**

- `interview-prep-assistant` skill: Comprehensive prep 24-48h before interviews
- Company deep dive (news, tech stack, culture, recent activity)
- Interviewer research (LinkedIn profiles, common ground, talking points)
- STAR story generator from candidate experience (5-7 stories)
- Practice questions (technical, behavioral, role-specific)
- Salary negotiation data (Levels.fyi, Glassdoor, Blind)
- Follow-up email templates (phone screen, technical, final round)

**Referral Finding:**

- `referral-finder` skill: Identify connections at target companies (10-20x higher response rate)
- Connection assessment (strong/moderate/weak)
- Personalized referral request message templates
- Referral pipeline tracking (`local/referrals.md`)
- Network building activity recommendations
- Informational interview request templates
- Referral etiquette guidelines and ROI analysis

**New Templates:**

- `cv_versions.example.yaml`
- `analytics.example.yaml`
- `linkedin_state.example.yaml`
- `company_history.example.yaml`

**New State Paths:**

- `local/analytics.yaml` - metrics tracking
- `local/cv_versions.yaml` - resume variants config
- `local/linkedin_state.yaml` - rate limit monitoring
- `local/company_history.yaml` - application history & blacklist
- `local/interviews/` - interview prep documents
- `local/referrals.md` - referral pipeline tracking

### Changed

- Bot version bumped from 0.1.0 to 0.2.0
- Enhanced bot description to include new capabilities
- Updated `bot.yaml` with 3 new skills, 2 new knowledge files, 7 new state paths

### Documentation

- `ENHANCEMENTS_v0.2.md`: Comprehensive 25+ feature enhancement documentation
- Research citations from 15+ industry sources (2025-2026 best practices)
- Migration guide for v0.1.0 users
- Success metrics and benchmarks
- Competitive analysis vs LazyApply, Simplify, ApplyGhost

### Research-Driven

Based on extensive research:

- LinkedIn rate limits and safety (3 sources)
- ATS optimization best practices (4 sources)
- Job search metrics and success rates (4 sources)
- Application tracking and analytics (3 sources)
- Competitive analysis of AI job search tools (3 sources)

### Key Statistics

- Referrals: 30-50% response rate (vs 2-5% cold), 10-20x higher ROI
- Target response rate: 5-10% = strong, <5% needs optimization
- 20-30 targeted applications ≈ 1 offer (benchmark)
- Interview → offer conversion: ~37% (benchmark)
- 98% of Fortune 500 use ATS (optimization critical)

## [0.1.0] - 2026-11-23

### Added

- `linkedin-job-manager` bot: persona, connectors, guardrails, job-source registry.
- Routines: auto-apply round every 2 hours, morning digest at 08:00.
- Skills: `getting-started-job-assistant`, `auto-apply-job-cycle`,
  `ats-cv-builder` (with python-docx generator), `profile-presence`, `job-digest`.
- Templates: candidate profile, answer bank, application tracker.
- JSON Schemas, `validate.py`, `pii_scan.py`, `to_crewai.py`.
- CI: schema validation, markdownlint, gitleaks secret scan.
