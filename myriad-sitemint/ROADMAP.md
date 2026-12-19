# Roadmap

MYRIAD SITEMINT 1.0 ships the complete single-user audit workflow: crawl, analyze, score, repair, compare, report. The architecture supports the items below without breaking changes. They are **not** implemented in 1.0.

## Near term (1.x)

- **Scheduled audits**: recurring scans per site with saved settings.
- **Multiple website management**: named projects with many sites per project.
- **Website monitoring**: alert when a score drops or a critical issue appears.
- **Email notifications**: optional SMTP or webhook notifications for completed/failed scans.
- **Better crawler coverage**: sitemap index depth limits, hreflang checks, image sitemap support, pagination hints.
- **More rules**: structured data types, breadcrumbs, ARIA role validation, CSS contrast from linked stylesheets (safe, static fetch), font-display hints.
- **Measured Core Web Vitals**: first-class PageSpeed Insights results in the UI chart and PDF.

## Mid term

- **Historical comparisons**: trend charts across many scans, per-rule timelines.
- **Custom audit rules**: user-defined rules with severity, evidence selectors and recommendations.
- **White-label reports**: custom logo, colors and agency contact details.
- **Agency workspaces and team collaboration**: users, roles, shared notes and assignment of findings.
- **Public REST API access**: tokens, quotas and webhooks.
- **GitHub integration**: open issues from findings, link commit fixes to resolved findings.
- **Import/export**: export/import audit definitions and results between instances.

## Long term

- **Optional hosted version**: managed scanning with accounts and billing, built from the same open-source code.
- **Distributed crawl workers**: queue-backed crawler for large sites.
- **Browser-rendered audits**: optional headless browsing for JavaScript-heavy single-page apps, isolated from the API process.
- **Plugin system**: community analyzers and report themes.

## Non-goals

- Penetration testing, exploitation or intrusive security testing.
- Bypassing authentication, CAPTCHAs, robots.txt or anti-bot controls.
- Fabricated metrics or AI-invented scores.
- Requiring paid cloud services for core features.
- Tracking users or sending scan data to third parties without explicit configuration.

## Contributing to the roadmap

Open an issue with the `roadmap` label or start a discussion. Small, well-tested pull requests are the fastest way to land a feature.
