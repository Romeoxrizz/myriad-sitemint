"""Fetcher security tests using a mock transport."""
from __future__ import annotations

import httpx

from app.config import Settings
from app.fetcher import SafeFetcher


def make_settings(**kw) -> Settings:
    defaults = dict(crawl_delay_ms=0, request_timeout_s=5.0, max_response_bytes=1024, max_redirects=3)
    defaults.update(kw)
    return Settings(**defaults)


async def test_request_is_pinned_to_validated_ip():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["host"] = request.headers.get("host")
        return httpx.Response(200, headers={"content-type": "text/html; charset=utf-8"}, text="<html><body>hi</body></html>")

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=False)
    fetcher = SafeFetcher(make_settings(), client=client)
    res = await fetcher.fetch("https://93.184.216.34/page")
    assert res.status == 200
    assert res.text.startswith("<html>")
    assert seen["host"] == "93.184.216.34"
    assert "93.184.216.34" in seen["url"]
    await client.aclose()


async def test_redirect_to_private_ip_is_blocked():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/":
            return httpx.Response(302, headers={"location": "http://127.0.0.1/secret"})
        return httpx.Response(200, text="secret")

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=False)
    fetcher = SafeFetcher(make_settings(), client=client)
    res = await fetcher.fetch("https://93.184.216.34/")
    assert res.error and "Unsafe redirect blocked" in res.error
    assert "secret" not in res.text
    await client.aclose()


async def test_redirect_loop_detected():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"location": "/"})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=False)
    fetcher = SafeFetcher(make_settings(), client=client)
    res = await fetcher.fetch("https://93.184.216.34/")
    assert res.error == "Redirect loop detected"
    await client.aclose()


async def test_too_many_redirects():
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        nxt = int(path.strip("/") or "0") + 1
        return httpx.Response(302, headers={"location": f"/{nxt}"})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=False)
    fetcher = SafeFetcher(make_settings(max_redirects=2), client=client)
    res = await fetcher.fetch("https://93.184.216.34/")
    assert res.error == "Too many redirects"
    await client.aclose()


async def test_response_size_limit():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, headers={"content-type": "text/plain"}, content=b"a" * 5000)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=False)
    fetcher = SafeFetcher(make_settings(max_response_bytes=100), client=client)
    res = await fetcher.fetch("https://93.184.216.34/")
    assert res.too_large is True
    assert len(res.content) == 100
    await client.aclose()


async def test_brotli_and_gzip_responses_are_decoded():
    import gzip

    import brotli

    html = b"<html><head><title>Compressed page title</title></head><body>ok</body></html>"

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/br":
            return httpx.Response(200, headers={"content-type": "text/html; charset=utf-8", "content-encoding": "br"}, content=brotli.compress(html))
        return httpx.Response(200, headers={"content-type": "text/html; charset=utf-8", "content-encoding": "gzip"}, content=gzip.compress(html))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=False)
    fetcher = SafeFetcher(make_settings(), client=client)
    for path in ("/br", "/gzip"):
        res = await fetcher.fetch(f"https://93.184.216.34{path}")
        assert res.status == 200
        assert "Compressed page title" in res.text, path
    await client.aclose()


async def test_private_url_never_reaches_transport():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        return httpx.Response(200, text="ok")

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=False)
    fetcher = SafeFetcher(make_settings(), client=client)
    for bad in ["http://127.0.0.1/", "http://localhost/", "http://169.254.169.254/", "file:///etc/passwd"]:
        res = await fetcher.fetch(bad)
        assert res.error
    assert calls == []
    await client.aclose()
