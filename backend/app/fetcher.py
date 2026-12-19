"""SSRF-safe asynchronous HTTP fetcher.

Each request (and each redirect hop) is validated, then connected to the
validated IP address with the original hostname sent as Host header and TLS
SNI. This closes the DNS-rebinding window between validation and connection.
"""
from __future__ import annotations

import ipaddress
import time
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlsplit, urlunsplit

import httpx

from .config import Settings, get_settings
from .security import UnsafeURLError, validate_public_url

try:  # Brotli decoding is available when the optional `brotli` package is installed.
    import brotli as _brotli  # noqa: F401

    _ENCODINGS = "gzip, deflate, br"
except ImportError:  # pragma: no cover - depends on environment
    _ENCODINGS = "gzip, deflate"


@dataclass
class FetchResult:
    url: str
    final_url: str = ""
    status: int | None = None
    headers: dict[str, str] = field(default_factory=dict)
    set_cookies: list[str] = field(default_factory=list)
    content: bytes = b""
    text: str = ""
    elapsed_ms: float = 0.0
    error: str | None = None
    redirect_chain: list[str] = field(default_factory=list)
    too_large: bool = False
    content_type: str = ""
    size_bytes: int = 0

    @property
    def ok(self) -> bool:
        return self.status is not None and 200 <= self.status < 400 and not self.error


class SafeFetcher:
    def __init__(self, settings: Settings | None = None, client: httpx.AsyncClient | None = None):
        self.settings = settings or get_settings()
        self._own_client = client is None
        self.client = client or httpx.AsyncClient(
            follow_redirects=False,
            trust_env=False,
            timeout=httpx.Timeout(self.settings.request_timeout_s, connect=8.0),
            headers={"User-Agent": "MyriadSitemintBot/1.0 (+https://github.com/Romeoxrizz/myriad-sitemint; open-source website audit)"},
        )

    async def aclose(self) -> None:
        if self._own_client:
            await self.client.aclose()

    def _pinned_request(self, target_url: str, ip: str, headers: dict[str, str]) -> tuple[str, dict[str, str], dict]:
        parts = urlsplit(target_url)
        hostname = parts.hostname or ""
        host_header = hostname if parts.port in (None, 80, 443) else f"{hostname}:{parts.port}"
        ip_host = f"[{ip}]" if isinstance(ipaddress.ip_address(ip), ipaddress.IPv6Address) else ip
        netloc = f"{ip_host}:{parts.port}" if parts.port else ip_host
        pinned = urlunsplit((parts.scheme, netloc, parts.path or "/", parts.query, ""))
        req_headers = dict(headers)
        req_headers["Host"] = host_header
        extensions: dict = {}
        if parts.scheme == "https":
            extensions["sni_hostname"] = hostname
        return pinned, req_headers, extensions

    async def fetch(
        self,
        url: str,
        *,
        method: str = "GET",
        max_bytes: int | None = None,
        allow_text: bool = True,
        read_body: bool = True,
    ) -> FetchResult:
        """Fetch a public URL with manual redirect handling and size limits."""
        limit = max_bytes or self.settings.max_response_bytes
        result = FetchResult(url=url)
        current = url
        seen: set[str] = set()
        started = time.perf_counter()

        try:
            target = await validate_public_url(current)
        except UnsafeURLError as exc:
            result.error = str(exc)
            result.final_url = url
            return result
        result.redirect_chain = [target.url]
        seen.add(target.url)
        current = target.url

        for hop in range(self.settings.max_redirects + 1):
            parts = urlsplit(current)
            try:
                target = await validate_public_url(current)
            except UnsafeURLError as exc:
                result.error = str(exc)
                result.elapsed_ms = (time.perf_counter() - started) * 1000
                return result

            pinned, req_headers, extensions = self._pinned_request(target.url, target.ip, {})
            req_headers["Accept"] = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
            req_headers["Accept-Encoding"] = _ENCODINGS
            if method == "HEAD":
                req_headers.pop("Accept-Encoding", None)

            try:
                req = self.client.build_request(
                    method, pinned, headers=req_headers, extensions=extensions
                )
                resp = await self.client.send(req, stream=True)
            except (httpx.TimeoutException, httpx.HTTPError, OSError) as exc:
                result.error = f"{type(exc).__name__}: {exc}"[:300]
                result.elapsed_ms = (time.perf_counter() - started) * 1000
                result.final_url = current
                return result

            try:
                location = resp.headers.get("location")
                if resp.status_code in (301, 302, 303, 307, 308) and location:
                    next_url = urljoin(current, location.strip())
                    try:
                        next_target = await validate_public_url(next_url)
                    except UnsafeURLError as exc:
                        result.error = f"Unsafe redirect blocked: {exc}"
                        result.status = resp.status_code
                        result.final_url = current
                        result.elapsed_ms = (time.perf_counter() - started) * 1000
                        return result
                    if next_target.url in seen:
                        result.error = "Redirect loop detected"
                        result.status = resp.status_code
                        result.final_url = next_target.url
                        result.redirect_chain.append(next_target.url)
                        result.elapsed_ms = (time.perf_counter() - started) * 1000
                        return result
                    if hop >= self.settings.max_redirects:
                        result.error = "Too many redirects"
                        result.status = resp.status_code
                        result.elapsed_ms = (time.perf_counter() - started) * 1000
                        return result
                    seen.add(next_target.url)
                    result.redirect_chain.append(next_target.url)
                    current = next_target.url
                    continue

                headers: dict[str, str] = {}
                set_cookies: list[str] = []
                for key, value in resp.headers.multi_items():
                    lk = key.lower()
                    if lk == "set-cookie":
                        set_cookies.append(value)
                    elif lk in headers:
                        headers[lk] = headers[lk] + ", " + value
                    else:
                        headers[lk] = value

                result.status = resp.status_code
                result.final_url = current
                result.headers = headers
                result.set_cookies = set_cookies
                result.content_type = headers.get("content-type", "")
                result.elapsed_ms = (time.perf_counter() - started) * 1000

                if not read_body:
                    cl = headers.get("content-length")
                    if cl and cl.isdigit():
                        result.size_bytes = int(cl)
                    return result

                chunks: list[bytes] = []
                total = 0
                async for chunk in resp.aiter_bytes():
                    chunks.append(chunk)
                    total += len(chunk)
                    if total > limit:
                        result.too_large = True
                        total = limit
                        break
                raw = b"".join(chunks)
                if result.too_large:
                    raw = raw[:limit]
                result.content = raw
                result.size_bytes = total
                if allow_text:
                    charset = resp.charset_encoding or _charset_from_content_type(result.content_type) or "utf-8"
                    try:
                        result.text = raw.decode(charset, errors="replace")
                    except LookupError:
                        result.text = raw.decode("utf-8", errors="replace")
                result.elapsed_ms = (time.perf_counter() - started) * 1000
                return result
            finally:
                await resp.aclose()

        result.error = "Too many redirects"
        result.final_url = current
        result.elapsed_ms = (time.perf_counter() - started) * 1000
        return result


def _charset_from_content_type(content_type: str) -> str | None:
    for part in content_type.split(";")[1:]:
        k, _, v = part.strip().partition("=")
        if k.lower() == "charset" and v:
            return v.strip("\"' ")
    return None
