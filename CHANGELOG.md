# Changelog

All notable changes to this project are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versioning: [Semantic Versioning](https://semver.org/).

## [Unreleased]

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
