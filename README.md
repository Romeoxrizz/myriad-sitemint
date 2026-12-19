# MYRIAD SITEMINT

**Every website has a story. Find what's broken. Fix what matters.**

MYRIAD SITEMINT is an open-source website intelligence, auditing and repair platform. It crawls public pages, runs a transparent rule engine across SEO, performance, accessibility, security configuration and technical health, and turns every finding into clear evidence and a practical fix.

It runs fully without an AI key. AI explanations are optional.

[![License: MIT](https://img.shields.io/badge/License-MIT-f2643c.svg)](LICENSE)
[![Backend: FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi&logoColor=white)](backend/)
[![Frontend: React + TypeScript](https://img.shields.io/badge/Frontend-React%20%2B%20TypeScript-3178c6?logo=react&logoColor=white)](frontend/)
[![Tests](https://img.shields.io/badge/tests-pytest%20%C2%B7%20vitest%20%C2%B7%20playwright-22c55e)](tests/)
[![Open source](https://img.shields.io/badge/PRs-welcome-111111)](CONTRIBUTING.md)

![MYRIAD SITEMINT landing page](docs/screenshots/landing.png)

---

## Highlights

- **Async crawler** — HTTP/HTTPS, robots.txt, sitemap.xml discovery, canonical handling, redirect chains, broken links, duplicate URL detection, depth and page caps, progress tracking, cancellation and crawl history.
- **80+ transparent rules** — every finding has an ID, category, severity, description, evidence, affected URL, plain-language explanation, technical explanation, recommended solution, impact and fix difficulty.
- **Transparent scoring** — 100 minus documented severity deductions per category, weighted average overall. Weights are configurable per scan and stored with the result. No fabricated metrics or AI-invented scores.
- **Optional AI assistant** — any OpenAI-compatible chat completions endpoint. Explains findings, suggests fixes, rewrites metadata and creates a repair plan. AI output is always advice and never changes a live website.
- **Repair workspace** — track findings, add notes, copy suggested fixes, mark resolved, re-run audits and compare scans.
- **Agency-ready reports** — PDF, HTML, JSON and CSV with scores, critical issues, evidence, recommendations and the scoring method.
- **Security first** — strict SSRF protection with DNS pinning, redirect revalidation, bounded concurrency, response size limits, timeouts and rate limiting.
- **Runs on modest hardware** — FastAPI + SQLite + a static React build. No paid cloud services required.

## Screenshots

Real screenshots of the running application. The example data comes from a real audit of `example.com`, captured during development.

The interface is dark-first: graphite-green surfaces, a vermilion accent, flat panels with 1px borders, and self-hosted IBM Plex Sans and IBM Plex Mono fonts. No web fonts are loaded from a third-party server.

| Audit overview | SEO analysis |
| --- | --- |
| ![Audit overview](docs/screenshots/audit-overview.png) | ![SEO analysis](docs/screenshots/seo-analysis.png) |

| Repair workspace | Report viewer |
| --- | --- |
| ![Repair workspace](docs/screenshots/repair-workspace.png) | ![Report viewer](docs/screenshots/report-viewer.png) |

| Dashboard | New audit |
| --- | --- |
| ![Dashboard](docs/screenshots/dashboard.png) | ![New audit](docs/screenshots/new-audit.png) |

## Quick start (local)

Requirements: Python 3.11+ and Node.js 22.20+ (Node 20 works for the frontend build; the backend needs Python only).

### 1. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

API docs: http://127.0.0.1:8000/api/docs

Environment variables are optional. See [`.env.example`](.env.example). Copy it to `.env` and adjust as needed.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://127.0.0.1:5173. The Vite dev server proxies `/api` to the backend on port 8000.

### 3. Production-style single server

```bash
cd frontend && npm run build
cd ../backend && uvicorn app.main:app --host 127.0.0.1 --port 8000
```

When `frontend/dist` exists, the backend serves the built single-page app at http://127.0.0.1:8000/ and the API at `/api/*`.

## Docker

```bash
docker compose up --build
```

Open http://127.0.0.1:8000. The image builds the frontend, installs backend requirements and serves the SPA and API from one container. Data is stored in the `sitemint-data` volume (`/data/sitemint.db`).

## Test a scan

1. Open the app and enter a public URL, or use the landing page scanner.
2. Choose a depth and page limit.
3. Watch findings appear live.
4. Explore the overview, category pages (SEO, Performance, Accessibility, Security, Technical), issue details, repair workspace, history, comparisons and reports.

> [!NOTE]
> Automated accessibility findings are potential issues that need manual review. Security findings describe public configuration only. SITEMINT does **not** perform penetration testing, exploitation or intrusive testing.

## Architecture

```text
frontend/ (React · TypeScript · Vite · Tailwind CSS · Recharts)
   │  typed API client  /api/*
   ▼
backend/ (FastAPI · Pydantic · SQLAlchemy · SQLite)
   ├── security.py      SSRF validation, DNS pinning, private range blocks
   ├── fetcher.py       async HTTP client, manual redirects, size limits
   ├── crawler.py       robots.txt, sitemap discovery, BFS crawl, bounded checks
   ├── parser.py        HTML parsing and summaries (BeautifulSoup)
   ├── analyzers/       seo · performance · accessibility · security · technical
   ├── rules.py         rule registry (single source of truth)
   ├── scoring.py       documented deduction and weighting formula
   ├── scanner.py       background scan orchestration, progressive findings
   ├── reports.py       PDF (dependency-free), HTML, JSON, CSV
   ├── ai.py            optional OpenAI-compatible assistant
   ├── pagespeed.py     optional PageSpeed Insights / Core Web Vitals
   └── routers/         scans · reports · ai · meta
```

More detail: [docs/architecture.md](docs/architecture.md).

## Configuration

All settings use the `SITEMINT_` environment prefix. Common options:

| Variable | Default | Purpose |
| --- | --- | --- |
| `SITEMINT_DATABASE_URL` | `sqlite:///./sitemint.db` | SQLAlchemy database URL |
| `SITEMINT_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed browser origins |
| `SITEMINT_RATE_LIMIT_PER_MINUTE` | `60` | API requests per IP per minute |
| `SITEMINT_SCAN_RATE_LIMIT_PER_MINUTE` | `10` | New scans per IP per minute |
| `SITEMINT_DEFAULT_MAX_PAGES` / `SITEMINT_MAX_PAGES_CAP` | `25` / `200` | Page limits |
| `SITEMINT_DEFAULT_MAX_DEPTH` / `SITEMINT_MAX_DEPTH_CAP` | `2` / `5` | Depth limits |
| `SITEMINT_CONCURRENCY` | `4` | Parallel crawler requests |
| `SITEMINT_CRAWL_DELAY_MS` | `100` | Delay between requests (robots Crawl-delay also honoured) |
| `SITEMINT_REQUEST_TIMEOUT_S` | `15` | Per-request timeout |
| `SITEMINT_PAGESPEED_API_KEY` | empty | Enables measured Core Web Vitals |
| `SITEMINT_AI_API_BASE` | `https://api.openai.com/v1` | OpenAI-compatible base URL |
| `SITEMINT_AI_API_KEY` | empty | Enables optional AI assistant |
| `SITEMINT_AI_MODEL` | `gpt-4o-mini` | AI model name |

AI settings can also be entered in the browser Settings page. Browser settings stay in `localStorage` and are sent per request; API keys are never stored in the database.

## Tests

```bash
# Backend (73 tests)
cd myriad-sitemint && backend/.venv/bin/python -m pytest -q

# Frontend unit tests + lint + typecheck + build
cd frontend && npm run lint && npm run typecheck && npm test && npm run build

# End-to-end (needs backend on :8000 and frontend on :5173)
cd frontend && E2E_NO_SERVER=1 npm run e2e
```

In this development run: backend `73 passed`, frontend `12 passed`, Playwright `3 passed` against a live scan of `https://example.com`.

## Documentation

- [Architecture](docs/architecture.md)
- [Scoring formula](docs/scoring.md)
- [Security model](docs/security.md)
- [API reference](docs/api.md)
- [Development guide](docs/development.md)
- [Third-party licenses](docs/third-party-licenses.md)
- [Changelog](CHANGELOG.md)
- [Roadmap](ROADMAP.md)

## Project structure

```text
myriad-sitemint/
├── backend/            FastAPI application, analyzers, tests support
├── frontend/           React + TypeScript app (15 screens)
├── docs/               Architecture, scoring, security, API, screenshots
├── tests/              Backend pytest suite (tests/backend)
├── .github/            CI workflow, issue templates, PR template
├── Dockerfile          Single-container production image
├── docker-compose.yml  One-command local deployment
├── .env.example        Environment template
├── LICENSE             MIT
└── README.md
```

## Contributing

Contributions are welcome: new rules, better recommendations, analyzer improvements, UI polish and documentation. See [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md). For security reports, follow [SECURITY.md](SECURITY.md).

## License

MIT © 2026 Udit Vashisht. See [LICENSE](LICENSE). Third-party licenses are listed in [docs/third-party-licenses.md](docs/third-party-licenses.md).

**MYRIAD — Build intelligence into everything.**
