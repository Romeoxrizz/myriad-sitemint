# Development guide

## Requirements

- Python 3.11+ (tested with 3.12/3.14)
- Node.js 22.20+ and npm

## Backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Tests (from the repository root):

```bash
backend/.venv/bin/python -m pytest -q
```

The pytest configuration (`pytest.ini`) adds `backend` to the import path and runs tests in `tests/backend` in asyncio auto mode. `tests/backend/conftest.py` sets a temporary SQLite database and disables rate limiting before importing the app.

Test layers:

- `test_security.py` — SSRF URL/IP rules, blocked ranges, same-site helper.
- `test_fetcher.py` — DNS-pinned requests, redirect blocking, loops, size limits, brotli/gzip decoding (mock transport).
- `test_analyzers.py` — SEO, accessibility, security, performance, technical rules on synthetic HTML.
- `test_crawler.py` — robots.txt, sitemap seeds, BFS depth/caps, link/resource checks with a fake fetcher.
- `test_scoring.py` — scoring formula, repeats, weights, grades.
- `test_reports.py` — JSON, CSV, HTML escaping and PDF structure.
- `test_api.py` — full scan lifecycle with mocked crawl: create, progress, issues, patch, compare, rerun, reports, delete, AI-disabled behaviour, failure handling.

## Frontend

```bash
cd frontend
npm install
npm run dev          # http://127.0.0.1:5173 with /api proxy to :8000
npm run lint
npm run typecheck
npm test             # vitest + testing library
npm run build
```

### End-to-end tests

Playwright tests live in `frontend/e2e/smoke.spec.ts`. They need the backend on port 8000 and the frontend dev server on port 5173.

```bash
cd frontend
E2E_NO_SERVER=1 npx playwright test
```

Set `E2E_TARGET_URL` to choose the public site to scan (default `https://example.com`). If Playwright's own browser download is not available, point at a system Chromium with `PW_CHROMIUM_PATH=/usr/bin/chromium`. To let Playwright start the frontend automatically, omit `E2E_NO_SERVER`.

## Adding a rule

1. Register the rule in `backend/app/rules.py` with `_r(Rule(...))`: id, category, severity, title, description, why, recommendation, technical explanation, impact, fix difficulty.
2. Emit it from the right analyzer with `finding("rule-id", page_url, evidence)`.
3. Add a test in `tests/backend/test_analyzers.py` (or `test_crawler.py` for crawler-dependent checks).
4. Update the scoring documentation only if the formula changes.

Rule IDs are stable API; do not rename existing ones without a changelog note.

## Frontend structure

```text
frontend/src/
├── App.tsx               routes for all 15 screens
├── main.tsx              entry
├── index.css             Tailwind v4 theme, utilities, animations
├── lib/
│   ├── api.ts            typed fetch client + AI settings in localStorage
│   └── format.ts         labels, colors, formatters
├── components/
│   ├── Layout.tsx        sidebar app shell
│   └── ui.tsx            buttons, cards, badges, rings, code blocks, icons
└── pages/                Landing, Dashboard, NewAudit, ScanGate, LiveScan,
                          Overview, CategoryPage, IssueDetail, Repair, History,
                          Compare, ReportViewer, Settings, NotFound
```

## Environment

Copy `.env.example` to `.env` for custom settings. See the README table for the main variables. Never commit real keys or databases.
