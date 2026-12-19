# Security Policy

## Supported versions

| Version | Supported |
| --- | --- |
| 1.x | Yes |

## Reporting a vulnerability

Please do not report security vulnerabilities in public issues, discussions or pull requests.

Use GitHub private vulnerability reporting ("Report a vulnerability" under the Security tab of the repository). Include:

- A clear description of the problem and its impact.
- Steps to reproduce, or a proof-of-concept that does not harm third-party systems.
- Affected version or commit.
- Any suggested fix or mitigation.

What to expect:

- A reply within a few days.
- A fix and a coordinated disclosure timeline agreed with you.
- Credit in the changelog unless you prefer to stay anonymous.

## Scope

In scope:

- SSRF bypasses (private IP ranges, localhost, link-local, metadata endpoints, DNS rebinding, redirect bypass).
- Crashes or resource exhaustion caused by a malicious URL or response (size limits, timeouts, concurrency).
- XSS, HTML injection or unsafe rendering in API responses, reports or the frontend.
- Authentication/authorization issues, secret leakage, API key exposure.
- Rate limit bypass that enables abuse.
- Dependencies with known vulnerabilities that affect SITEMINT.

Out of scope:

- Findings about a website that SITEMINT scans. Report those to the site owner.
- Results of the passive security configuration checks (missing headers are not vulnerabilities in SITEMINT).
- Denial of service by overwhelming your own local instance with unlimited hardware.
- Social engineering, physical access and spam.

## Safe harbor

We support good-faith security research on your own instance of SITEMINT. Do not test against systems you do not own or have permission to test. Do not use SITEMINT to perform intrusive, exploitative or unauthorized testing.

## Security design

See [docs/security.md](docs/security.md) for the implemented SSRF protections, resource limits and API hardening.
