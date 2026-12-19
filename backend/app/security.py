"""SSRF protection and URL validation.

Every URL the scanner touches (target, links, redirects, sitemap entries, robots
entries) must pass through `validate_public_url` before any connection is made.
Resolved IP addresses are returned so the fetcher can pin the connection to the
validated address and prevent DNS rebinding.
"""
from __future__ import annotations

import asyncio
import ipaddress
import socket
from dataclasses import dataclass
from urllib.parse import urlsplit, urlunsplit

ALLOWED_SCHEMES = {"http", "https"}
BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "metadata",
    "instance-data",
}
BLOCKED_PORTS = {22, 23, 25, 53, 110, 143, 445, 3306, 5432, 6379, 11211, 27017}

# Carrier-grade NAT / shared address space, benchmark, documentation and other
# ranges that are not ordinary public unicast addresses.
EXTRA_BLOCKED_V4 = [
    ipaddress.ip_network("100.64.0.0/10"),
    ipaddress.ip_network("192.0.0.0/24"),
    ipaddress.ip_network("192.0.2.0/24"),
    ipaddress.ip_network("198.18.0.0/15"),
    ipaddress.ip_network("198.51.100.0/24"),
    ipaddress.ip_network("203.0.113.0/24"),
    ipaddress.ip_network("240.0.0.0/4"),
    ipaddress.ip_network("255.255.255.255/32"),
]


class UnsafeURLError(ValueError):
    """Raised when a URL is not safe to fetch."""


@dataclass(frozen=True)
class ResolvedTarget:
    url: str
    scheme: str
    hostname: str
    port: int
    ip: str


def _blocked_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    if (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    ):
        return True
    if isinstance(ip, ipaddress.IPv6Address) and ip.is_site_local:
        return True
    if isinstance(ip, ipaddress.IPv4Address):
        return any(ip in net for net in EXTRA_BLOCKED_V4)
    return False


def _normalize(url: str) -> str:
    url = (url or "").strip()
    if not url:
        raise UnsafeURLError("URL is empty.")
    if len(url) > 2048:
        raise UnsafeURLError("URL is too long.")
    if any(ch in url for ch in ("\r", "\n", "\x00", "\t")):
        raise UnsafeURLError("URL contains control characters.")
    parts = urlsplit(url)
    if not parts.scheme:
        url = "https://" + url
        parts = urlsplit(url)
    scheme = parts.scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        raise UnsafeURLError(f"Only http and https URLs are allowed (got '{scheme}').")
    if parts.username or parts.password:
        raise UnsafeURLError("URLs with credentials are not allowed.")
    host = (parts.hostname or "").lower().rstrip(".")
    if not host:
        raise UnsafeURLError("URL has no host.")
    try:
        port = parts.port or (443 if scheme == "https" else 80)
    except ValueError as exc:
        raise UnsafeURLError("URL has an invalid port.") from exc
    if port in BLOCKED_PORTS:
        raise UnsafeURLError(f"Port {port} is not allowed.")
    netloc = host if (parts.port is None or parts.port in (80, 443)) else f"{host}:{parts.port}"
    if ":" in host and not host.startswith("["):
        netloc = f"[{host}]" + (f":{parts.port}" if parts.port else "")
    path = parts.path or "/"
    return urlunsplit((scheme, netloc, path, parts.query, ""))


async def _resolve(host: str, port: int) -> list[str]:
    try:
        ipaddress.ip_address(host)
        return [host]
    except ValueError:
        pass
    loop = asyncio.get_running_loop()
    try:
        infos = await asyncio.wait_for(
            loop.getaddrinfo(host, port, type=socket.SOCK_STREAM), timeout=5.0
        )
    except (socket.gaierror, asyncio.TimeoutError, OSError) as exc:
        raise UnsafeURLError(f"Could not resolve host '{host}'.") from exc
    ips: list[str] = []
    for info in infos:
        ip = info[4][0]
        if ip not in ips:
            ips.append(ip)
    if not ips:
        raise UnsafeURLError(f"Could not resolve host '{host}'.")
    return ips


async def validate_public_url(url: str, *, allow_http: bool = True) -> ResolvedTarget:
    """Validate URL syntax, DNS results and port; block internal destinations."""
    normalized = _normalize(url)
    parts = urlsplit(normalized)
    scheme = parts.scheme.lower()
    if scheme == "http" and not allow_http:
        raise UnsafeURLError("Only https URLs are allowed here.")
    host = parts.hostname or ""
    port = parts.port or (443 if scheme == "https" else 80)

    if host in BLOCKED_HOSTNAMES or host.endswith(".local") or host.endswith(".internal") or host.endswith(".localhost"):
        raise UnsafeURLError(f"Host '{host}' is not a public hostname.")

    ips = await _resolve(host, port)
    for raw_ip in ips:
        try:
            ip = ipaddress.ip_address(raw_ip)
        except ValueError as exc:
            raise UnsafeURLError("Invalid IP address.") from exc
        if _blocked_ip(ip):
            raise UnsafeURLError(
                "URL points to a private, loopback, link-local or reserved network address."
            )
    return ResolvedTarget(url=normalized, scheme=scheme, hostname=host, port=port, ip=ips[0])


def same_site(host_a: str, host_b: str) -> bool:
    """True when two hostnames belong to the same site (subdomain tolerant)."""
    a = (host_a or "").lower().lstrip("www.")
    b = (host_b or "").lower().lstrip("www.")
    if a == b:
        return True
    return a.endswith("." + b) or b.endswith("." + a)


def sanitize_text(value: str, limit: int = 5000) -> str:
    """Remove control characters and trim long text for safe display."""
    if not value:
        return ""
    cleaned = "".join(ch for ch in value if ch == "\n" or ch == "\t" or ord(ch) >= 32)
    return cleaned[:limit]
