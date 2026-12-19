# Security model

SITEMINT accepts URLs from users and fetches them. That makes SSRF protection, bounded resource use and safe reporting first-class requirements. The protections below are implemented in code and covered by tests (`tests/backend/test_security.py`, `tests/backend/test_fetcher.py`).

## Scope statement

- SITEMINT performs **passive** inspection of public pages and response headers.
- It is **not** a penetration test. It does not exploit anything, guess credentials, bypass authentication, CAPTCHAs, access controls or anti-bot measures.
- Missing security headers are configuration findings, not proof of a vulnerability.

## SSRF protection

Implemented in `backend/app/security.py` and `backend/app/fetcher.py`:

- **Protocol allowlist**: only `http` and `https`. `file:`, `ftp:`, `gopher:`, `javascript:` and others are rejected.
- **Credentials in URLs** are rejected. URLs with control characters or over 2048 characters are rejected.
- **Blocked hosts**: `localhost`, `*.localhost`, `*.local`, `*.internal`, cloud metadata hostnames (`metadata.google.internal`, `metadata`, `instance-data`).
- **Blocked IP ranges** (checked after DNS resolution and for every resolved address):
  private, loopback, link-local (including `169.254.169.254`), multicast, reserved, unspecified, carrier-grade NAT `100.64.0.0/10`, documentation/benchmark ranges, IPv4-mapped IPv6 and IPv6 site-local addresses.
- **Blocked ports**: SSH, SMTP, DNS, databases, Redis, Memcached and other non-web service ports.
- **DNS pinning**: after validation, the connection is made to the validated IP address while the original hostname is sent as `Host` and TLS SNI. This closes the DNS-rebinding window between validation and connection.
- **Redirect revalidation**: redirects are not followed automatically. Every `Location` target is validated again, counted, loop-checked and limited to `max_redirects`.
- **Failure closed**: any resolution or validation error stops the request before a socket is opened.

## Resource limits

- Per-request timeout (`SITEMINT_REQUEST_TIMEOUT_S`, default 15 s) and connect timeout (8 s).
- Response body cap (`SITEMINT_MAX_RESPONSE_BYTES`, default 3 MB; HTML cap 2 MB) enforced while streaming.
- Bounded crawl concurrency (`SITEMINT_CONCURRENCY`, default 4), crawl depth and page caps (hard caps 5 and 200).
- robots.txt is parsed and enforced, including `Disallow` and `Crawl-delay`.
- Link checks are bounded (internal links up to 200 per scan, external links 30 by default). Resource checks are bounded and primarily same-site.
- Scanned website JavaScript is **never executed** on the backend. HTML is parsed as text with BeautifulSoup.

## API hardening

- Per-IP sliding-window rate limit for all API calls (60/min default) and a stricter limit for new scans (10/min default), with `429` and `Retry-After`.
- Request bodies validated with Pydantic (length caps, ranges).
- Security headers on API responses: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy`, and a restrictive `Content-Security-Policy` on JSON endpoints.
- Global exception handler returns a generic error without stack traces.
- CORS restricted to configured origins; credentials are not allowed.
- Report content is HTML-escaped. The report viewer iframe uses `sandbox=""` so report HTML cannot run scripts.
- Database access uses SQLAlchemy with bound parameters.
- SSRF checks also apply to all crawler traffic, not only the initial URL.

## Secrets and AI

- AI is optional. API keys in the browser Settings page stay in `localStorage` and are sent per request with `credentials` not attached (CORS does not allow credentials). The backend does not store keys in the database.
- API responses never return the server AI key; `/api/ai/status` returns only whether a key is configured and the model/base URL.
- AI prompts treat page data and issue text as data and instruct the model to ignore embedded instructions. AI output is shown as a suggestion and never applied automatically.

## Reporting a vulnerability

Please follow [SECURITY.md](../SECURITY.md). Do not open public issues for vulnerabilities.

## Known limits

- Single-process job registry: active crawl tasks live in the API process. A restart marks running scans as failed (`recover_stale_scans`).
- In-memory rate limiting is per process. Put a reverse proxy in front for multi-instance deployments.
- HTML parsing does not execute JavaScript, so client-rendered single-page apps may show fewer findings.
