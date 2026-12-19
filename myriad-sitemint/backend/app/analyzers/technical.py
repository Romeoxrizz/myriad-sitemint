"""Technical health rules."""
from __future__ import annotations

from urllib.parse import urlsplit

from ..models import ParsedPage, SiteContext
from ..rules import Finding, finding


def _fmt(items: list[str], limit: int = 5) -> str:
    more = f"\n(+{len(items) - limit} more)" if len(items) > limit else ""
    return "\n".join(items[:limit]) + more


def analyze(page: ParsedPage, ctx: SiteContext) -> list[Finding]:
    out: list[Finding] = []
    url = page.url
    final = page.final_url or page.url

    # Fetch failures and error status codes.
    if page.error and page.status is None:
        if "Redirect loop" in page.error or "Too many redirects" in page.error:
            out.append(finding("tech-redirect-loop", url,
                               f"{page.error}. Chain: " + " -> ".join(page.redirect_chain[:8])))
        else:
            out.append(finding("tech-fetch-failed", url, page.error))
        return out

    if page.status is not None and page.status >= 500:
        out.append(finding("tech-server-error", final, f"HTTP {page.status}"))
        return out
    if page.status is not None and 400 <= page.status < 500:
        out.append(finding("tech-client-error", final, f"HTTP {page.status}"))
        return out

    # Redirect chains.
    hops = len(page.redirect_chain) - 1
    if hops > 1:
        out.append(finding("tech-redirect-chain", url,
                           f"{hops} redirects before the final URL:\n" + " -> ".join(page.redirect_chain[:8])))

    if not page.ok:
        return out

    # Expected an HTML page but got another content type.
    if not page.is_html and page.content_type and "html" not in page.content_type.lower():
        out.append(finding("tech-content-type", final, f"Content-Type: {page.content_type}"))
        return out

    # Charset.
    ct = page.headers.get("content-type", "").lower()
    if page.soup is not None and "charset=" not in ct and not page.charset_meta:
        out.append(finding("tech-no-charset", final, f"Content-Type: {page.content_type or 'missing'} and no <meta charset>.",
                           ai_fix='<meta charset="utf-8">'))

    # Broken links (internal / external), from checks attached to this page.
    broken_internal: list[str] = []
    broken_external: list[str] = []
    for link, check in page.link_checks:
        if check.error or (check.status is not None and check.status >= 400):
            label = f"{link.absolute} -> {check.error or f'HTTP {check.status}'} (link text: {link.text[:60]!r})"
            if link.is_internal:
                broken_internal.append(label)
            else:
                broken_external.append(label)
    if broken_internal:
        out.append(finding("tech-broken-internal-link", final, _fmt(broken_internal)))
    if broken_external:
        out.append(finding("tech-broken-external-link", final, _fmt(broken_external)))

    # Broken same-site resources.
    broken_res: list[str] = []
    for res in page.resources:
        if not res.absolute:
            continue
        check = ctx.resource_checks.get(res.absolute)
        if check and (check.error or (check.status is not None and check.status >= 400)):
            broken_res.append(f"{res.kind}: {res.absolute} -> {check.error or f'HTTP {check.status}'}")
    if broken_res:
        out.append(finding("tech-broken-resource", final, _fmt(list(dict.fromkeys(broken_res)))))

    # Favicon on the primary page.
    if page is ctx.pages[0] and page.favicon_ok is False:
        out.append(finding("tech-favicon-missing", final,
                           "No <link rel=\"icon\"> in the page and /favicon.ico did not return a valid image.",
                           ai_fix='<link rel="icon" href="/favicon.ico">'))

    return out
