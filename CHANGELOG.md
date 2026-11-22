# Changelog

All notable changes to this project are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versioning: [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-11-23

### Added

- `linkedin-job-manager` bot: persona, connectors, guardrails, job-source registry.
- Routines: auto-apply round every 2 hours, morning digest at 08:00.
- Skills: `getting-started-job-assistant`, `auto-apply-job-cycle`,
  `ats-cv-builder` (with python-docx generator), `profile-presence`, `job-digest`.
- Templates: candidate profile, answer bank, application tracker.
- JSON Schemas, `validate.py`, `pii_scan.py`, `to_crewai.py`.
- CI: schema validation, markdownlint, gitleaks secret scan.
