"""Analyzer rule tests using synthetic HTML."""
from __future__ import annotations

from app.analyzers import accessibility, performance, security, seo, technical
from app.fetcher import FetchResult
from app.models import LinkCheck, LinkRef, ParsedPage, ResourceCheck, SiteContext
from app.parser import parse_html
from app.scoring import compute_scores


def make_page(url: str, html: str, *, status: int = 200, headers: dict | None = None,
              content_type: str = "text/html; charset=utf-8", elapsed_ms: float = 120.0) -> ParsedPage:
    res = FetchResult(
        url=url, final_url=url, status=status, headers=headers or {"content-type": content_type},
        content=html.encode(), text=html, elapsed_ms=elapsed_ms, size_bytes=len(html.encode()),
        redirect_chain=[url], content_type=content_type,
    )
    return parse_html(res, start_url=url)


def ids(findings):
    return {f.rule_id for f in findings}


GOOD_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Example Page Title That Is Long Enough Here</title>
  <meta name="description" content="This is a full meta description that explains the page clearly and reaches a good length for search engines.">
  <link rel="canonical" href="https://example.com/good">
  <meta property="og:title" content="OG">
  <meta property="og:description" content="OG desc">
  <meta property="og:image" content="https://example.com/og.png">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="Tw">
  <meta name="twitter:description" content="Tw desc">
  <script type="application/ld+json">{"@context":"https://schema.org","@type":"WebPage"}</script>
  <link rel="icon" href="/favicon.ico">
  <link rel="stylesheet" href="/a.css">
</head>
<body>
  <main>
    <h1>Good Page</h1>
    <p>""" + ("Useful content text for readers and search engines. " * 20) + """</p>
    <a href="/about">About our team</a>
    <img src="/pic.webp" alt="A clear description">
    <label for="email">Email</label><input id="email" type="email">
    <button type="button">Send message</button>
  </main>
</body>
</html>"""


def test_clean_page_produces_no_page_level_findings():
    page = make_page("https://example.com/good", GOOD_HTML, headers={
        "content-type": "text/html; charset=utf-8", "content-encoding": "gzip",
    })
    ctx = SiteContext(start_url="https://example.com/good", site_host="example.com", depth_limit=1, max_pages=5)
    ctx.pages = [page]
    ctx.resource_checks = {
        "https://example.com/pic.webp": ResourceCheck(url="https://example.com/pic.webp", kind="image", status=200,
                                                      size=50_000, content_type="image/webp", cache_control="public, max-age=3600"),
        "https://example.com/a.css": ResourceCheck(url="https://example.com/a.css", kind="stylesheet", status=200,
                                                   size=2000, content_type="text/css", cache_control="max-age=3600"),
    }
    all_findings = []
    for module in (seo, performance, accessibility, security, technical):
        all_findings.extend(module.analyze(page, ctx))
    assert ids(all_findings) == set(), [f.rule_id for f in all_findings]


BAD_HTML = """<html>
<head><title>x</title><meta name="robots" content="noindex"><link rel="canonical" href="https://example.com/a">
<link rel="canonical" href="https://example.com/b"></head>
<body>
<h3>Gap</h3><h1>One</h1><h1>Two</h1>
<img src="/a.png">
<table><tr><td><button></button></td></tr></table>
<input type="text" name="q">
<a href="/next"></a><a href="/more">click here</a>
<iframe src="/frame"></iframe>
<div aria-hidden="true"><a href="/hidden">Hidden link</a></div>
<div style="color:#aaa;background:#fff">Low contrast text</div>
<div tabindex="3">Focus</div>
<div aria-labelledby="missing-id">Ref</div>
<img src="http://insecure.example.com/x.png" alt="Insecure">
<video src="/v.mp4"></video>
<meta name="viewport" content="width=device-width, user-scalable=no">
</body></html>"""


def _bad_page():
    return make_page("https://example.com/Bad_Page", BAD_HTML, headers={
        "content-type": "text/html; charset=utf-8",
        "server": "nginx/1.24.0",
        "x-powered-by": "PHP/8.2",
    })


def test_bad_page_seo_rules():
    page = _bad_page()
    ctx = SiteContext(start_url=page.url, site_host="example.com", depth_limit=1, max_pages=5)
    ctx.pages = [page]
    found = ids(seo.analyze(page, ctx))
    assert "seo-title-short" in found
    assert "seo-description-missing" in found
    assert "seo-h1-multiple" in found
    assert "seo-canonical-multiple" in found
    assert "seo-noindex" in found
    assert "seo-heading-order" in found
    assert "seo-og-missing" in found
    assert "seo-twitter-missing" in found
    assert "seo-structured-data-missing" in found
    assert "seo-url-unreadable" in found


def test_bad_page_accessibility_rules():
    page = _bad_page()
    ctx = SiteContext(start_url=page.url, site_host="example.com", depth_limit=1, max_pages=5)
    ctx.pages = [page]
    found = ids(accessibility.analyze(page, ctx))
    assert "a11y-img-alt-missing" in found
    assert "a11y-form-label-missing" in found
    assert "a11y-button-name-empty" in found
    assert "a11y-link-name-empty" in found
    assert "a11y-link-name-generic" in found
    assert "a11y-html-lang-missing" in found
    assert "a11y-heading-order" in found
    assert "a11y-landmark-main-missing" in found
    assert "a11y-tabindex-positive" in found
    assert "a11y-aria-hidden-focusable" in found
    assert "a11y-aria-reference-broken" in found
    assert "a11y-contrast-inline" in found
    assert "a11y-iframe-title-missing" in found
    assert "a11y-viewport-zoom-disabled" in found
    assert "a11y-video-captions" in found


def test_bad_page_security_rules():
    page = _bad_page()
    ctx = SiteContext(start_url=page.url, site_host="example.com", depth_limit=1, max_pages=5)
    ctx.pages = [page]
    found = ids(security.analyze(page, ctx))
    assert "sec-mixed-content" in found
    site_found = ids(security.site_analyze(ctx))
    for rule in ("sec-hsts-missing", "sec-csp-missing", "sec-xcto-missing",
                 "sec-referrer-policy-missing", "sec-permissions-policy-missing",
                 "sec-x-frame-options-missing", "sec-server-disclosure"):
        assert rule in site_found, rule


def test_security_site_rules_for_headers_and_cookies():
    html = GOOD_HTML
    page = make_page("https://example.com/good", html, headers={
        "content-type": "text/html; charset=utf-8",
        "strict-transport-security": "max-age=63072000",
        "content-security-policy": "default-src 'self'; script-src 'self' 'unsafe-inline'",
        "x-content-type-options": "nosniff",
        "referrer-policy": "strict-origin-when-cross-origin",
        "permissions-policy": "camera=()",
        "x-frame-options": "DENY",
        "access-control-allow-origin": "*",
        "access-control-allow-credentials": "true",
    })
    page.set_cookies = ["session=abc; Path=/"]
    ctx = SiteContext(start_url=page.url, site_host="example.com", depth_limit=1, max_pages=5)
    ctx.pages = [page]
    site = ids(security.site_analyze(ctx))
    assert "sec-csp-unsafe" in site
    assert "sec-cookie-insecure" in site
    assert "sec-cors-wildcard" in site
    assert "sec-hsts-missing" not in site
    assert "sec-xcto-missing" not in site


def test_https_configuration_findings():
    page = make_page("https://example.com/good", GOOD_HTML)
    ctx = SiteContext(start_url=page.url, site_host="example.com", depth_limit=1, max_pages=5)
    ctx.pages = [page]
    ctx.https_available = False
    ctx.http_redirects_to_https = False
    found = ids(security.site_analyze(ctx))
    assert "sec-https-unavailable" in found
    assert "sec-no-https-redirect" in found


def test_performance_rules():
    big = "x" * 600_000
    html = GOOD_HTML.replace("</main>", f'<script src="/app.js"></script><p>{big[:100]}</p></main>')
    page = make_page("https://example.com/good", html, elapsed_ms=1300.0,
                     headers={"content-type": "text/html; charset=utf-8"})
    page.size_bytes = 600_000
    page.resources.append(__import__("app.models", fromlist=["ResourceRef"]).ResourceRef(
        url="/app.js", absolute="https://example.com/app.js", kind="script", in_head=True, blocking=True))
    ctx = SiteContext(start_url=page.url, site_host="example.com", depth_limit=1, max_pages=5)
    ctx.pages = [page]
    ctx.resource_checks = {
        "https://example.com/a.png": ResourceCheck(url="https://example.com/a.png", kind="image", status=200,
                                                   size=2_000_000, content_type="image/png"),
    }
    page.images = [i for i in page.images] + [__import__("app.models", fromlist=["ImageRef"]).ImageRef(
        src="/a.png", absolute="https://example.com/a.png", alt="x", has_alt=True)]
    # Cache check should see the missing header too.
    found = ids(performance.analyze(page, ctx))
    assert "perf-ttfb-slow" in found
    assert "perf-html-large" in found
    assert "perf-no-compression" in found
    assert "perf-image-very-large" in found
    assert "perf-cache-missing" in found
    assert "perf-sync-script" in found


def test_performance_very_slow_and_large():
    page = make_page("https://example.com/good", GOOD_HTML, elapsed_ms=3000.0,
                     headers={"content-type": "text/html; charset=utf-8"})
    page.size_bytes = 2_000_000
    ctx = SiteContext(start_url=page.url, site_host="example.com", depth_limit=1, max_pages=5)
    ctx.pages = [page]
    found = ids(performance.analyze(page, ctx))
    assert {"perf-ttfb-very-slow", "perf-html-very-large"} <= found


def test_technical_broken_links_and_status():
    page = make_page("https://example.com/good", GOOD_HTML)
    link_bad = LinkRef(href="/gone", absolute="https://example.com/gone", text="Gone", is_internal=True)
    link_ext = LinkRef(href="https://other.example/x", absolute="https://other.example/x", text="Ext", is_internal=False)
    page.link_checks = [
        (link_bad, LinkCheck(url="https://example.com/gone", status=404)),
        (link_ext, LinkCheck(url="https://other.example/x", error="TimeoutException")),
    ]
    page.favicon_ok = False
    ctx = SiteContext(start_url=page.url, site_host="example.com", depth_limit=1, max_pages=5)
    ctx.pages = [page]
    found = ids(technical.analyze(page, ctx))
    assert "tech-broken-internal-link" in found
    assert "tech-broken-external-link" in found
    assert "tech-favicon-missing" in found

    err = make_page("https://example.com/good", "<html></html>", status=503)
    ctx2 = SiteContext(start_url=err.url, site_host="example.com", depth_limit=1, max_pages=5)
    ctx2.pages = [err]
    assert "tech-server-error" in ids(technical.analyze(err, ctx2))

    missing = make_page("https://example.com/good", "<html></html>", status=404)
    ctx3 = SiteContext(start_url=missing.url, site_host="example.com", depth_limit=1, max_pages=5)
    ctx3.pages = [missing]
    assert "tech-client-error" in ids(technical.analyze(missing, ctx3))


def test_technical_redirect_chain_and_charset():
    page = make_page("https://example.com/good", GOOD_HTML.replace('<meta charset="utf-8">', ""),
                     headers={"content-type": "text/html"})
    page.redirect_chain = ["https://example.com/a", "https://example.com/b", "https://example.com/good"]
    ctx = SiteContext(start_url=page.url, site_host="example.com", depth_limit=1, max_pages=5)
    ctx.pages = [page]
    found = ids(technical.analyze(page, ctx))
    assert "tech-redirect-chain" in found
    assert "tech-no-charset" in found


def test_site_level_seo_duplicates_and_sitemap():
    ctx = SiteContext(start_url="https://example.com/", site_host="example.com", depth_limit=1, max_pages=5)
    p1 = make_page("https://example.com/", GOOD_HTML.replace("https://example.com/good", "https://example.com/"))
    p2 = make_page("https://example.com/dup", GOOD_HTML.replace("https://example.com/good", "https://example.com/dup"))
    ctx.pages = [p1, p2]
    ctx.robots_status = 404
    ctx.sitemap_found = False
    ctx.pages[0].links.append(LinkRef(href="/dup", absolute="https://example.com/dup", text="Dup", is_internal=True))
    found = ids(seo.site_analyze(ctx))
    assert "seo-title-duplicate" in found
    assert "seo-description-duplicate" in found
    assert "seo-robots-missing" in found
    assert "seo-sitemap-missing" in found


def test_robots_blocks_site():
    ctx = SiteContext(start_url="https://example.com/", site_host="example.com", depth_limit=1, max_pages=5)
    ctx.pages = [make_page("https://example.com/", GOOD_HTML)]
    ctx.robots_status = 200
    ctx.robots_blocks_all = True
    assert "seo-robots-blocks-site" in ids(seo.site_analyze(ctx))


def test_canonical_broken_and_orphan():
    ctx = SiteContext(start_url="https://example.com/", site_host="example.com", depth_limit=1, max_pages=5)
    page = make_page("https://example.com/orphan", GOOD_HTML.replace("https://example.com/good", "https://example.com/orphan"))
    ctx.pages = [page]
    ctx.canonical_checks = {"https://example.com/orphan": LinkCheck(url="https://example.com/orphan", status=404)}
    found = ids(seo.site_analyze(ctx))
    assert "seo-canonical-broken" in found
    assert "seo-orphan-page" in found


def test_psi_cwv_findings():
    ctx = SiteContext(start_url="https://example.com/", site_host="example.com", depth_limit=1, max_pages=5)
    ctx.pagespeed = {"strategy": "mobile", "metrics": [{"name": "Largest Contentful Paint", "value": "5.2 s", "rating": "poor"}]}
    assert "perf-cwv-poor" in ids(performance.site_analyze(ctx))
    ctx.pagespeed = {"strategy": "mobile", "metrics": [{"name": "Largest Contentful Paint", "value": "3.1 s", "rating": "average"}]}
    assert "perf-cwv-needs-improvement" in ids(performance.site_analyze(ctx))


def test_contrast_ratio_math():
    assert accessibility.contrast_ratio((0, 0, 0), (255, 255, 255)) > 20
    assert accessibility.contrast_ratio((200, 200, 200), (255, 255, 255)) < 2
