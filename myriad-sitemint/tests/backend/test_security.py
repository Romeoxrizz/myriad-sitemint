"""SSRF protection tests."""
from __future__ import annotations

import pytest

from app.security import UnsafeURLError, _blocked_ip, same_site, validate_public_url, sanitize_text
import ipaddress


@pytest.mark.parametrize("url", [
    "http://localhost/",
    "http://127.0.0.1/",
    "http://127.0.0.1:8000/",
    "http://10.0.0.5/",
    "http://192.168.1.10/",
    "http://172.16.0.1/",
    "http://169.254.169.254/latest/meta-data/",
    "http://[::1]/",
    "http://[::ffff:127.0.0.1]/",
    "http://[fd00::1]/",
    "http://[fe80::1]/",
    "http://metadata.google.internal/",
    "http://foo.localhost/",
    "http://service.internal/",
    "http://printer.local/",
    "http://0.0.0.0/",
    "http://100.64.0.1/",
    "file:///etc/passwd",
    "ftp://93.184.216.34/",
    "gopher://93.184.216.34/",
    "javascript:alert(1)",
    "http://user:pass@93.184.216.34/",
    "http://93.184.216.34:22/",
])
async def test_unsafe_urls_are_blocked(url):
    with pytest.raises(UnsafeURLError):
        await validate_public_url(url)


async def test_public_ip_is_allowed():
    target = await validate_public_url("https://93.184.216.34/path?x=1#frag")
    assert target.scheme == "https"
    assert target.ip == "93.184.216.34"
    assert "#" not in target.url


async def test_url_gets_https_default():
    target = await validate_public_url("93.184.216.34")
    assert target.url == "https://93.184.216.34/"


async def test_controls_and_length():
    with pytest.raises(UnsafeURLError):
        await validate_public_url("")
    with pytest.raises(UnsafeURLError):
        await validate_public_url("https://93.184.216.34/a\nb")
    with pytest.raises(UnsafeURLError):
        await validate_public_url("https://93.184.216.34/" + "a" * 2100)


def test_blocked_ip_ranges():
    for raw in ["127.0.0.1", "10.1.2.3", "172.31.255.255", "192.168.0.1", "169.254.169.254",
                "100.64.0.1", "0.0.0.0", "224.0.0.1", "::1", "fe80::1", "fd12::1", "::ffff:10.0.0.1"]:
        assert _blocked_ip(ipaddress.ip_address(raw)), raw
    for raw in ["93.184.216.34", "1.1.1.1", "8.8.8.8", "2606:4700:4700::1111"]:
        assert not _blocked_ip(ipaddress.ip_address(raw)), raw


def test_same_site():
    assert same_site("www.example.com", "example.com")
    assert same_site("blog.example.com", "example.com")
    assert not same_site("evil-example.com", "example.com")
    assert not same_site("example.org", "example.com")


def test_sanitize_text():
    assert "\x00" not in sanitize_text("a\x00b")
    assert len(sanitize_text("x" * 100, 10)) == 10
