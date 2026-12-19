"""Crawler integration tests with an in-memory fake fetcher."""
from __future__ import annotations

import pytest

from app import crawler as crawler_module
from app.config import Settings
from app.fetcher import FetchResult
from app.scanner import analyze_context
from app.scoring import compute_scores


def _page(title: str, body: str, extra_head: str = "") -> str:
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{title}</title>
<meta name="description" content="A description that is long enough to pass the recommended minimum length for meta descriptions.">
<link rel="canonical" href="https://example.com/"><link rel="icon" href="/favicon.ico">{extra_head}</head>
<body><main><h1>{title}</h1>{body}<img src="/img.png" alt="Logo"></main></body></html>"""


SITE = {
    ("https://example.com/", "GET"): FetchResult(
        url="https://example.com/", final_url="https://example.com/", status=200,
        headers={"content-type": "text/html; charset=utf-8", "content-encoding": "gzip"},
        text=_page("Home page title that is long enough", '<a href="/a">Page A</a><a href="/b">Page B</a><a href="/broken">Broken</a><a href="https://external.test/x">Ext</a><a href="/file.pdf">PDF</a>'),
        elapsed_ms=120.0,
    ),
    ("https://example.com/a", "GET"): FetchResult(
        url="https://example.com/a", final_url="https://example.com/a", status=200,
        headers={"content-type": "text/html; charset=utf-8"},
        text=_page("Page A title that is long enough here", '<a href="/">Home</a>'), elapsed_ms=80.0,
    ),
    ("https://example.com/b", "GET"): FetchResult(
        url="https://example.com/b", final_url="https://example.com/b", status=200,
        headers={"content-type": "text/html; charset=utf-8"},
        text=_page("Page B title that is long enough here", '<a href="/a">A</a>'), elapsed_ms=80.0,
    ),
    ("https://example.com/c", "GET"): FetchResult(
        url="https://example.com/c", final_url="https://example.com/c", status=200,
        headers={"content-type": "text/html; charset=utf-8"},
        text=_page("Page C title that is long enough here", '<a href="/">Home</a>'), elapsed_ms=80.0,
    ),
    ("https://example.com/broken", "GET"): FetchResult(
        url="https://example.com/broken", final_url="https://example.com/broken", status=404,
        headers={"content-type": "text/html"}, text="<html><body>Not found</body></html>", elapsed_ms=40.0,
    ),
    ("https://example.com/robots.txt", "GET"): FetchResult(
        url="https://example.com/robots.txt", final_url="https://example.com/robots.txt", status=200,
        headers={"content-type": "text/plain"}, text="User-agent: *\nAllow: /\nSitemap: https://example.com/sitemap.xml\n", elapsed_ms=20.0,
    ),
    ("https://example.com/sitemap.xml", "GET"): FetchResult(
        url="https://example.com/sitemap.xml", final_url="https://example.com/sitemap.xml", status=200,
        headers={"content-type": "application/xml"},
        text='<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
             "<url><loc>https://example.com/a</loc></url><url><loc>https://example.com/c</loc></url>"
             "<url><loc>https://evil.test/out</loc></url></urlset>", elapsed_ms=20.0,
    ),
    ("http://example.com/", "GET"): FetchResult(
        url="http://example.com/", final_url="https://example.com/", status=301,
        headers={"location": "https://example.com/", "content-type": "text/html"},
        redirect_chain=["http://example.com/", "https://example.com/"], elapsed_ms=10.0,
    ),
    ("https://example.com/file.pdf", "HEAD"): FetchResult(
        url="https://example.com/file.pdf", final_url="https://example.com/file.pdf", status=200,
        headers={"content-type": "application/pdf", "content-length": "1200"}, elapsed_ms=15.0,
    ),
    ("https://example.com/img.png", "HEAD"): FetchResult(
        url="https://example.com/img.png", final_url="https://example.com/img.png", status=200,
        headers={"content-type": "image/png", "content-length": "500000"}, elapsed_ms=15.0,
    ),
    ("https://example.com/favicon.ico", "GET"): FetchResult(
        url="https://example.com/favicon.ico", final_url="https://example.com/favicon.ico", status=200,
        headers={"content-type": "image/x-icon"}, elapsed_ms=10.0,
    ),
    ("https://external.test/x", "HEAD"): FetchResult(
        url="https://external.test/x", final_url="https://external.test/x", status=200,
        headers={"content-type": "text/html"}, elapsed_ms=25.0,
    ),
    ("https://example.com/broken", "HEAD"): FetchResult(
        url="https://example.com/broken", final_url="https://example.com/broken", status=404,
        headers={"content-type": "text/html"}, elapsed_ms=10.0,
    ),
    ("https://example.com/file.pdf", "GET"): FetchResult(
        url="https://example.com/file.pdf", final_url="https://example.com/file.pdf", status=200,
        headers={"content-type": "application/pdf", "content-length": "1200"}, elapsed_ms=15.0,
    ),
}


class FakeFetcher:
    calls: list[tuple[str, str]] = []

    def __init__(self, settings=None, client=None):
        self.settings = settings

    async def fetch(self, url, *, method="GET", max_bytes=None, allow_text=True, read_body=True):
        FakeFetcher.calls.append((method, url))
        res = SITE.get((url, method)) or SITE.get((url, "GET"))
        if res is None:
            return FetchResult(url=url, final_url=url, status=404 if url.endswith("/robots.txt") else None,
                               error=None if url.endswith("/robots.txt") else "Could not resolve host", elapsed_ms=5.0)
        return res

    async def aclose(self):
        return None


@pytest.fixture()
def fake_site(monkeypatch):
    FakeFetcher.calls = []
    monkeypatch.setattr(crawler_module, "SafeFetcher", FakeFetcher)


async def test_crawl_discovers_pages_and_checks(fake_site):
    settings = Settings(crawl_delay_ms=0, concurrency=2)
    progress: list[tuple[str, int, int]] = []

    async def on_progress(message, crawled, found):
        progress.append((message, crawled, found))

    ctx = await crawler_module.crawl(
        "https://example.com/", max_depth=1, max_pages=10, settings=settings, on_progress=on_progress
    )
    urls = {p.url for p in ctx.pages}
    assert "https://example.com/" in urls
    assert "https://example.com/a" in urls
    assert "https://example.com/b" in urls
    assert "https://example.com/c" in urls  # from the sitemap
    assert "https://evil.test/out" not in urls  # external sitemap entries are ignored
    assert ctx.sitemap_found is True
    assert ctx.robots_status == 200
    assert ctx.http_redirects_to_https is True
    assert "https://example.com/a" in ctx.sitemap_urls
    assert "https://evil.test/out" not in ctx.sitemap_urls
    assert progress, "progress callback must be called"

    checks = ctx.link_checks
    assert checks["https://example.com/broken"].status == 404
    assert checks["https://external.test/x"].status == 200
    # External links were checked in bounded mode.
    assert any(url == "https://external.test/x" for _, url in FakeFetcher.calls)
    # Resource checks captured measured image size and missing cache headers.
    img = ctx.resource_checks.get("https://example.com/img.png")
    assert img is not None and img.size == 500_000 and img.cache_control == ""
    assert ctx.pages[0].favicon_ok is True

    findings = analyze_context(ctx)
    rule_ids = {f.rule_id for f in findings}
    assert "tech-broken-internal-link" in rule_ids
    assert "tech-client-error" in rule_ids
    assert "perf-image-large" in rule_ids
    assert "perf-image-legacy-format" in rule_ids
    assert "perf-cache-missing" in rule_ids
    scores = compute_scores([
        {"rule_id": f.rule_id, "category": f.category, "severity": f.severity, "resolved": False} for f in findings
    ], settings.default_weights())
    assert 0 <= scores["overall"]["score"] <= 100
    assert set(scores["categories"]) == {"seo", "performance", "accessibility", "security", "technical"}


async def test_robots_disallow_sets_finding(fake_site):
    SITE[("https://example.com/robots.txt", "GET")] = FetchResult(
        url="https://example.com/robots.txt", final_url="https://example.com/robots.txt", status=200,
        headers={"content-type": "text/plain"}, text="User-agent: *\nDisallow: /\n", elapsed_ms=20.0,
    )
    try:
        settings = Settings(crawl_delay_ms=0, concurrency=1)
        ctx = await crawler_module.crawl("https://example.com/", max_depth=1, max_pages=3, settings=settings)
        assert ctx.robots_blocks_all is True
        assert ctx.pages == []  # nothing crawled because robots.txt disallows it
        findings = analyze_context(ctx)
        rule_ids = {f.rule_id for f in findings}
        assert "seo-robots-blocks-site" in rule_ids
    finally:
        SITE[("https://example.com/robots.txt", "GET")] = FetchResult(
            url="https://example.com/robots.txt", final_url="https://example.com/robots.txt", status=200,
            headers={"content-type": "text/plain"}, text="User-agent: *\nAllow: /\nSitemap: https://example.com/sitemap.xml\n", elapsed_ms=20.0,
        )


async def test_max_depth_zero_limits_to_start_page(fake_site):
    settings = Settings(crawl_delay_ms=0, concurrency=1)
    ctx = await crawler_module.crawl("https://example.com/", max_depth=0, max_pages=5, settings=settings)
    urls = {p.url for p in ctx.pages}
    assert urls == {"https://example.com/"}


async def test_max_pages_cap(fake_site):
    settings = Settings(crawl_delay_ms=0, concurrency=1)
    ctx = await crawler_module.crawl("https://example.com/", max_depth=2, max_pages=2, settings=settings)
    assert len(ctx.pages) <= 2
