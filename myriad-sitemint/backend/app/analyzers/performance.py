"""Performance analysis rules.

All numbers come from real measurements (response timing, byte sizes, headers,
font/format checks). No metric is invented. Core Web Vitals appear only when
PageSpeed Insights is configured and returns data.
"""
from __future__ import annotations

from urllib.parse import urlsplit

from ..models import ParsedPage, SiteContext
from ..rules import Finding, finding

LEGACY_IMAGE_EXT = (".jpg", ".jpeg", ".png", ".gif", ".bmp")


def analyze(page: ParsedPage, ctx: SiteContext) -> list[Finding]:
    out: list[Finding] = []
    if not page.ok or page.soup is None or not page.is_html:
        return out
    url = page.final_url

    # Server response time (measured).
    if page.response_time_ms > 2500:
        out.append(finding("perf-ttfb-very-slow", url, f"Measured response time: {page.response_time_ms:.0f} ms"))
    elif page.response_time_ms > 1000:
        out.append(finding("perf-ttfb-slow", url, f"Measured response time: {page.response_time_ms:.0f} ms"))

    # HTML size (measured).
    if page.size_bytes > 1_500_000:
        out.append(finding("perf-html-very-large", url,
                           f"Measured HTML size: {page.size_bytes / 1024:.0f} KB" +
                           (" (response was cut at the size limit)" if page.too_large else "")))
    elif page.size_bytes > 500_000:
        out.append(finding("perf-html-large", url, f"Measured HTML size: {page.size_bytes / 1024:.0f} KB"))

    # Compression (from response headers).
    headers = page.headers
    encoding = headers.get("content-encoding", "").lower()
    transfer = headers.get("transfer-encoding", "").lower()
    if page.status == 200 and page.size_bytes > 1024 and not encoding and "chunked" not in transfer:
        out.append(finding("perf-no-compression", url,
                           f"No Content-Encoding header. Content-Type: {headers.get('content-type', 'unknown')}, size: {page.size_bytes} bytes."))

    # Images from resource checks: size + format.
    large_imgs: list[str] = []
    huge_imgs: list[str] = []
    legacy_imgs: list[str] = []
    cache_missing: list[str] = []
    for img in page.images:
        if not img.absolute:
            continue
        check = ctx.resource_checks.get(img.absolute)
        path = urlsplit(img.absolute).path.lower()
        ct = (check.content_type if check and check.content_type else "").lower()
        ext = "." + path.rsplit(".", 1)[-1] if "." in path.rsplit("/", 1)[-1] else ""
        is_svg = "svg" in ct or ext == ".svg"
        if not is_svg and (ext in LEGACY_IMAGE_EXT or "jpeg" in ct or "png" in ct or "gif" in ct):
            legacy_imgs.append(img.absolute)
        if check and check.status and 200 <= check.status < 300:
            if check.size:
                if check.size > 1_000_000:
                    huge_imgs.append(f"{img.absolute} ({check.size / 1024:.0f} KB)")
                elif check.size > 200_000:
                    large_imgs.append(f"{img.absolute} ({check.size / 1024:.0f} KB)")
            if check.kind == "image" and not check.cache_control:
                cache_missing.append(img.absolute)

    if huge_imgs:
        out.append(finding("perf-image-very-large", url, "\n".join(huge_imgs[:5])))
    if large_imgs:
        out.append(finding("perf-image-large", url, "\n".join(large_imgs[:5])))
    if legacy_imgs:
        out.append(finding("perf-image-legacy-format", url,
                           f"{len(legacy_imgs)} legacy image(s), for example:\n" + "\n".join(legacy_imgs[:5])))

    # Other static assets without cache headers.
    for res in page.resources:
        if res.kind in ("script", "stylesheet", "font") and res.absolute:
            check = ctx.resource_checks.get(res.absolute)
            if check and check.status and 200 <= check.status < 300 and not check.cache_control:
                cache_missing.append(res.absolute)
    cache_missing = list(dict.fromkeys(cache_missing))
    if cache_missing:
        out.append(finding("perf-cache-missing", url,
                           f"{len(cache_missing)} asset(s) without Cache-Control/Expires:\n" + "\n".join(cache_missing[:5]),
                           ai_fix="Cache-Control: public, max-age=31536000, immutable"))

    # Render blocking.
    blocking_css = [r for r in page.resources if r.kind == "stylesheet" and r.in_head and r.blocking]
    if len(blocking_css) > 3:
        out.append(finding("perf-render-blocking", url,
                           f"{len(blocking_css)} blocking stylesheets in <head>:\n" + "\n".join(r.absolute or r.url for r in blocking_css[:5])))

    sync_scripts = [r for r in page.resources if r.kind == "script" and r.blocking and not r.async_or_defer]
    if sync_scripts:
        out.append(finding("perf-sync-script", url,
                           f"{len(sync_scripts)} synchronous external script(s) in <head>:\n" + "\n".join(r.absolute or r.url for r in sync_scripts[:5]),
                           ai_fix="\n".join(f'<script src="{r.absolute or r.url}" defer></script>' for r in sync_scripts[:5])))

    # Resource count.
    if len(page.resources) > 80:
        out.append(finding("perf-resource-count", url, f"{len(page.resources)} referenced resources on this page."))

    return out


def site_analyze(ctx: SiteContext) -> list[Finding]:
    """Core Web Vitals from PageSpeed Insights when it returned data."""
    out: list[Finding] = []
    psi = ctx.pagespeed or {}
    metrics = psi.get("metrics") or []
    poor = [m for m in metrics if m.get("rating") == "poor"]
    avg = [m for m in metrics if m.get("rating") in ("average", "needs-improvement")]
    if poor:
        out.append(finding("perf-cwv-poor", ctx.start_url,
                           "Source: PageSpeed Insights (" + psi.get("strategy", "mobile") + ")\n" +
                           "\n".join(f"{m['name']}: {m['value']} ({m['rating']})" for m in poor)))
    elif avg:
        out.append(finding("perf-cwv-needs-improvement", ctx.start_url,
                           "Source: PageSpeed Insights (" + psi.get("strategy", "mobile") + ")\n" +
                           "\n".join(f"{m['name']}: {m['value']} ({m['rating']})" for m in avg)))
    return out
