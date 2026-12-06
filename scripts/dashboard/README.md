# scripts/dashboard

Builder for the static job-search dashboard. Command line:
`python scripts/publish_dashboard.py` (see its `--help`). Full guide: `docs/dashboard.md`.

- `core.py`: tracker parsing, status and location handling, events, actions, the
  privacy guard, site writer. Pure functions, no network.
- `site/`: `index.html`, `app.js`, `dash.css`, `base.css`. Plain JavaScript, no
  libraries, no network calls except reading `data.json`. Theme tokens are CSS
  variables at the top of `base.css`.
- Time zone and title come from `data.json`, so the same assets work for any owner.
