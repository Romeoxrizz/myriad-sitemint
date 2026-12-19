# Architecture

## Overview

```text
┌─────────────────────────────────────────────────────────────────────────┐
│ Browser — React + TypeScript + Vite + Tailwind + Recharts              │
│ Landing · Dashboard · New audit · Live scan · Overview · Categories     │
│ Issue detail · Repair workspace · History · Compare · Report · Settings │
└─────────────────────────────────┬───────────────────────────────────────┘
                                  │ JSON /api/*
┌─────────────────────────────────▼───────────────────────────────────────┐
│ FastAPI (backend/app)                                                   │
│  main.py        CORS, security headers, rate limiting, SPA hosting      │
│  routers/       scans · reports · ai · meta                             │
│  scanner.py     background task, progressive findings, scoring          │
│  crawler.py     robots.txt, sitemap, BFS, link/resource checks          │
│  fetcher.py     SSRF-safe async HTTP with DNS pinning                   │
│  parser.py      BeautifulSoup summaries (title, headings, links, …)     │
│  analyzers/     seo · performance · accessibility · security · technical│
│  rules.py       rule registry (80+ rules)                               │
│  scoring.py     transparent deduction + weighting                       │
│  reports.py     PDF · HTML · JSON · CSV                                 │
│  ai.py          optional OpenAI-compatible assistant                    │
│  pagespeed.py   optional PageSpeed Insights                             │
│  db.py          SQLAlchemy models + SQLite                              │
└─────────────────────────────────────────────────────────────────────────┘
```

## Request flow

1. `POST /api/scans` validates the URL (SSRF checks), clamps depth and page limits, stores a `Scan` row and schedules `execute_scan` as an asyncio task.
2. The crawler fetches `robots.txt`, discovers sitemap URLs, checks HTTP→HTTPS redirect behaviour, then crawls breadth-first with bounded concurrency and crawl delay. Each page is parsed into a `ParsedPage`.
3. After crawling, the crawler checks link targets (HEAD with GET fallback), same-site resources, the favicon and canonical targets. Optional PageSpeed Insights data is fetched when configured.
4. The scanner analyzes pages one by one: every page runs the five analyzer modules, each finding is saved immediately (so issues appear progressively), then site-level rules run (duplicate titles, sitemap/robots, orphan pages, security headers, HTTP redirects, Core Web Vitals).
5. Scores are computed from unresolved findings, stored on the scan, and the scan status becomes `completed`, `cancelled` or `failed`.
6. The frontend polls the scan and issues while running, then shows the overview, category pages (15 screens total), repair workspace and reports.

## Data model

- **Scan** — URL, depth, max pages, status, timestamps, progress, weights, scores JSON, optional PageSpeed data and AI summary.
- **Page** — one crawled URL with status, response time, byte size, title, description, canonical, H1, word count and fetch error.
- **Issue** — rule ID, category, severity, title, description, why, evidence, recommendation, technical explanation, impact, fix difficulty, page URL, resolved flag, note and optional AI outputs.

Indexes cover scan timestamps, issue `(scan_id, category)` and issue `(scan_id, rule_id)`.

## Analyzer modules

| Module | Examples of rules |
| --- | --- |
| `seo.py` | titles, descriptions, H1, heading order, canonical, noindex, Open Graph, Twitter cards, JSON-LD, URL readability, duplicates, sitemap, robots, orphan pages, thin content |
| `performance.py` | response time, HTML size, compression, image size/format, cache headers, render-blocking CSS, sync scripts, resource count, PageSpeed Core Web Vitals |
| `accessibility.py` | alt text, form labels, button/link names, language, heading order, landmarks, tabindex, ARIA, inline contrast, iframes, viewport zoom, video captions |
| `security.py` | HTTPS, HTTP→HTTPS redirect, HSTS, CSP (+unsafe), nosniff, Referrer-Policy, Permissions-Policy, X-Frame-Options, mixed content, cookies, server disclosure, CORS wildcard |
| `technical.py` | HTTP errors, fetch failures, redirect chains/loops, broken internal/external links, failed resources, favicon, content type, charset |

Findings for HTTP errors on crawled pages and broken links are produced from real fetch results. Performance metrics come from measured timings and sizes; PageSpeed metrics appear only when the API returns data.

## Reports

- **JSON** — full scan, issues and pages with report metadata.
- **CSV** — flat issue export for spreadsheets.
- **HTML** — self-contained, escaped, print-friendly report with scores, summaries, findings and pages table.
- **PDF** — written by a small dependency-free PDF generator (`reports.py`), with cover block, category bars, severity chips, findings, and number of pages/footer.

## Optional integrations

- **AI** — `POST /api/ai/test|explain|fix|summary` call an OpenAI-compatible `/chat/completions` endpoint. Configuration comes from request body overrides (browser Settings) or `SITEMINT_AI_*` environment variables.
- **PageSpeed Insights** — v5 API when `SITEMINT_PAGESPEED_API_KEY` is set. Without it, the scan notes that Core Web Vitals were not measured.

## Future-proofing

The modular split keeps crawling, fetching, parsing, analysis, scoring, reporting, API and UI independent. Scheduled audits, team workspaces, multiple sites and a hosted version can be added around the existing Scan/Issue/Page model without changing analyzers.
