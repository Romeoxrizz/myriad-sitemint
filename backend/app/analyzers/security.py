"""Passive security configuration checks.

This module inspects public HTTP response headers and page markup only. It does
not test exploitability and is not a penetration test.
"""
from __future__ import annotations

import re
from urllib.parse import urlsplit

from ..models import ParsedPage, SiteContext
from ..rules import Finding, finding


def analyze(page: ParsedPage, ctx: SiteContext) -> list[Finding]:
    """Per-page checks: mixed content."""
    out: list[Finding] = []
    if not page.ok or page.soup is None or not page.is_html:
        return out
    if urlsplit(page.final_url).scheme != "https":
        return out
    mixed: list[str] = []
    for res in page.resources:
        if res.absolute and res.absolute.lower().startswith("http://"):
            mixed.append(res.absolute)
    # Also catch http:// URLs in srcset or inline CSS url().
    for match in re.findall(r"url\(\s*['\"]?(http://[^)'\"\s]+)", page.html or "", flags=re.I):
        mixed.append(match)
    # Check srcset content directly from the soup.
    for tag in page.soup.find_all(["img", "source"], srcset=True):
        for candidate in str(tag.get("srcset")).split(","):
            part = candidate.strip().split(" ")[0]
            if part.lower().startswith("http://"):
                mixed.append(part)
    mixed = list(dict.fromkeys(mixed))
    if mixed:
        out.append(finding("sec-mixed-content", page.final_url,
                           f"{len(mixed)} insecure resource(s):\n" + "\n".join(mixed[:5])))
    return out


def _csp_from_page(page: ParsedPage) -> str | None:
    header = page.headers.get("content-security-policy")
    if header:
        return header
    if page.soup is not None:
        for meta in page.soup.find_all("meta"):
            if (meta.get("http-equiv") or "").lower() == "content-security-policy" and meta.get("content"):
                return str(meta.get("content"))
    return None


def site_analyze(ctx: SiteContext) -> list[Finding]:
    out: list[Finding] = []
    html_pages = [p for p in ctx.pages if p.ok and p.is_html and p.soup is not None]
    if not html_pages:
        return out
    primary = html_pages[0]
    headers = primary.headers
    start = ctx.start_url
    is_https = urlsplit(primary.final_url).scheme == "https"

    # HTTPS availability / redirect.
    if ctx.https_available is False:
        out.append(finding("sec-https-unavailable", start,
                           "The https:// version of this URL could not be fetched."))
    if ctx.http_redirects_to_https is False:
        out.append(finding("sec-no-https-redirect", start,
                           "http:// version returned content without redirecting to https://."))

    if is_https:
        if "strict-transport-security" not in headers:
            out.append(finding("sec-hsts-missing", primary.final_url,
                               "Missing header: Strict-Transport-Security",
                               ai_fix="Strict-Transport-Security: max-age=31536000; includeSubDomains"))
        csp = _csp_from_page(primary)
        if not csp:
            out.append(finding("sec-csp-missing", primary.final_url, "No Content-Security-Policy header or meta tag.",
                               ai_fix="Content-Security-Policy: default-src 'self'; script-src 'self'; object-src 'none'; base-uri 'self'"))
        else:
            lower = csp.lower()
            directives = [d.strip() for d in lower.split(";")]
            script_src = next((d for d in directives if d.startswith("script-src")), "")
            default_src = next((d for d in directives if d.startswith("default-src")), "")
            src = script_src or default_src
            if "'unsafe-inline'" in src or "'unsafe-eval'" in src:
                out.append(finding("sec-csp-unsafe", primary.final_url,
                                   f"script-src/default-src allows unsafe keywords: {csp[:300]}"))

        # Cookies.
        weak_cookies: list[str] = []
        for raw in primary.set_cookies:
            name = raw.split("=", 1)[0].strip()
            lower = raw.lower()
            missing = []
            if "secure" not in lower:
                missing.append("Secure")
            if "httponly" not in lower:
                missing.append("HttpOnly")
            if "samesite" not in lower:
                missing.append("SameSite")
            if missing:
                weak_cookies.append(f"{name}: missing {', '.join(missing)}")
        if weak_cookies:
            out.append(finding("sec-cookie-insecure", primary.final_url, "\n".join(weak_cookies[:5]),
                               ai_fix="Set-Cookie: session=...; Secure; HttpOnly; SameSite=Lax; Path=/"))

    if "x-content-type-options" not in headers:
        out.append(finding("sec-xcto-missing", primary.final_url, "Missing header: X-Content-Type-Options: nosniff",
                           ai_fix="X-Content-Type-Options: nosniff"))
    if "referrer-policy" not in headers:
        out.append(finding("sec-referrer-policy-missing", primary.final_url, "Missing header: Referrer-Policy",
                           ai_fix="Referrer-Policy: strict-origin-when-cross-origin"))
    if "permissions-policy" not in headers:
        out.append(finding("sec-permissions-policy-missing", primary.final_url, "Missing header: Permissions-Policy",
                           ai_fix="Permissions-Policy: camera=(), microphone=(), geolocation=()"))

    csp = _csp_from_page(primary) or ""
    if "x-frame-options" not in headers and "frame-ancestors" not in csp.lower():
        out.append(finding("sec-x-frame-options-missing", primary.final_url,
                           "Missing X-Frame-Options and CSP frame-ancestors.",
                           ai_fix="X-Frame-Options: DENY"))

    server_vals = []
    if headers.get("server"):
        server_vals.append(f"Server: {headers['server']}")
    if headers.get("x-powered-by"):
        server_vals.append(f"X-Powered-By: {headers['x-powered-by']}")
    if server_vals:
        out.append(finding("sec-server-disclosure", primary.final_url, "\n".join(server_vals)))

    acao = headers.get("access-control-allow-origin", "")
    acac = headers.get("access-control-allow-credentials", "").lower()
    if acao == "*" and acac == "true":
        out.append(finding("sec-cors-wildcard", primary.final_url,
                           "Access-Control-Allow-Origin: * with Access-Control-Allow-Credentials: true"))

    return out
