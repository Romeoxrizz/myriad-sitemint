# Changelog

All notable changes to MYRIAD SITEMINT are documented here. The project follows [Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-12-19

### Added

- **Crawler**: async BFS crawl with robots.txt (Allow/Disallow, Crawl-delay, Sitemap), sitemap.xml discovery (urlset and sitemapindex), canonical URL handling, redirect detection, broken internal and external link checks, duplicate URL and duplicate content handling, depth/page caps, progress tracking, cancellation and scan history.
- **Analyzers**: 80 rules across SEO, Performance, Accessibility (automated/potential), Security configuration (passive) and Technical health, each with severity, evidence, why, recommendation, technical explanation, impact and fix difficulty.
- **Scoring**: documented deduction formula, repeat-rule factor, per-scan configurable weights, category and overall grades, stored breakdown.
- **Security**: SSRF protection with private/loopback/link-local/metadata blocking, DNS pinning, redirect revalidation, port restrictions, response size limits, timeouts, bounded checks, rate limiting, security headers and sanitized reports.
- **Reports**: PDF (dependency-free), HTML, JSON and CSV with scores, findings, evidence and methodology notes.
- **Optional AI assistant**: OpenAI-compatible endpoint for explanations, fix suggestions and a scan repair plan; works fully without it.
- **Optional PageSpeed Insights**: measured Core Web Vitals when an API key is configured.
- **Frontend**: dark-first React + TypeScript + Tailwind app with 15 screens — landing, dashboard, new audit, live scan progress, audit overview, five category screens, issue detail, repair workspace, scan history, scan comparison, report viewer and settings.
- **Repair workspace**: resolved tracking, notes, copy fix, re-run audit, scan comparison, live score updates.
- **Repository**: README with real screenshots, MIT license, docs (architecture, scoring, security, API, development, licenses), Dockerfile, docker-compose, .env.example, CI workflow, issue and pull request templates.
- **Tests**: 73 backend pytest tests, 12 frontend vitest tests, 3 Playwright end-to-end smoke tests.

### Changed

- **Design refresh**: new graphite-green and vermilion palette, flat bordered panels, self-hosted IBM Plex Sans and IBM Plex Mono fonts, and removal of decorative gradients, glows, kicker labels and overused fonts. All refreshed screenshots show the real app.

### Fixed during 1.0.0 development

- Decode Brotli-compressed responses (added `brotli` dependency and capability-aware `Accept-Encoding`).
- Detect HTTP→HTTPS redirects when the fetcher follows redirects internally.
- Read JSON-LD before removing script tags for word counting.
- CSP `script-src` detection now checks the correct directive.
