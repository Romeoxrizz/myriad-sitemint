# API reference

Base URL: `http://127.0.0.1:8000`. Interactive docs: `/api/docs` (OpenAPI at `/api/openapi.json`).

## Meta

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/health` | Health check |
| GET | `/api/meta` | Product metadata: rule count, weights, limits, scoring config, AI/PageSpeed availability |
| GET | `/api/rules?category=seo` | Full rule catalogue with explanations and recommendations |

## Scans

| Method | Path | Description |
| --- | --- | --- |
| POST | `/api/scans` | Create and start a scan. Body: `{ "url", "depth"?, "max_pages"?, "weights"? }` |
| GET | `/api/scans?limit=30&offset=0` | Scan history, newest first, with issue counts |
| GET | `/api/scans/{id}` | Scan details, scores, progress, counts |
| POST | `/api/scans/{id}/cancel` | Cancel a queued or running scan (partial results are kept) |
| POST | `/api/scans/{id}/rerun` | Start a new scan with the same URL, limits and weights |
| DELETE | `/api/scans/{id}` | Delete a scan and its pages/issues |
| GET | `/api/scans/{id}/issues?category=&severity=&resolved=&q=` | Findings, sorted by severity |
| GET | `/api/scans/{id}/issues/{issue_id}` | Single finding |
| PATCH | `/api/scans/{id}/issues/{issue_id}` | Update `resolved` and/or `note`; scores are recalculated |
| GET | `/api/scans/{id}/pages` | Crawled pages with status, size, response time, title, H1 |
| GET | `/api/scans/{id}/compare?to={other_id}` | Score deltas, new issues, fixed issues, still-open count |

`POST /api/scans` returns `400` with a clear message when the URL is blocked by SSRF protection (private network, localhost, metadata address, non-http scheme, credentials in URL) or invalid.

## Reports

| Method | Path | Content |
| --- | --- | --- |
| GET | `/api/scans/{id}/report/pdf` | `application/pdf` |
| GET | `/api/scans/{id}/report/html` | Self-contained HTML report (inline, can be opened in a tab) |
| GET | `/api/scans/{id}/report/json` | Full structured report |
| GET | `/api/scans/{id}/report/csv` | Issues CSV |

## AI (optional)

All AI endpoints accept an optional `config` object: `{ api_base, api_key, model, temperature, max_tokens }`. Browser values override server environment values for that request only. Without any key the endpoints return `400` with `"AI is not configured…"`.

| Method | Path | Body | Description |
| --- | --- | --- | --- |
| GET | `/api/ai/status` | — | Whether a server key is configured (never returns the key) |
| POST | `/api/ai/test` | `{ "config"? }` | Tiny chat completion to verify the endpoint |
| POST | `/api/ai/explain` | `{ "issue_id", "config"? }` | Simple-language explanation saved on the issue |
| POST | `/api/ai/fix` | `{ "issue_id", "config"? }` | Suggested fix saved on the issue (suggestion only) |
| POST | `/api/ai/summary/{scan_id}` | `{ "config"? }` | Prioritized repair plan saved on the scan |

## Error format

```json
{ "detail": "Human-readable message." }
```

Rate limits: `429 Too Many Requests` with `Retry-After` once the per-IP API limit (60/min) or scan creation limit (10/min) is exceeded.
