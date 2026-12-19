"""Internal data structures passed between fetcher, parser, crawler and analyzers."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from bs4 import BeautifulSoup


@dataclass
class LinkRef:
    href: str
    absolute: str | None
    text: str
    is_internal: bool
    rel: str = ""
    nofollow: bool = False


@dataclass
class ResourceRef:
    url: str
    absolute: str | None
    kind: str  # image | script | stylesheet | font | other
    in_head: bool = False
    blocking: bool = False
    async_or_defer: bool = False


@dataclass
class ImageRef:
    src: str
    absolute: str | None
    alt: str | None
    has_alt: bool
    decorative: bool = False
    width: str | None = None
    height: str | None = None
    loading: str | None = None


@dataclass
class ResourceCheck:
    url: str
    kind: str
    status: int | None = None
    size: int | None = None
    content_type: str = ""
    cache_control: str = ""
    error: str | None = None


@dataclass
class LinkCheck:
    url: str
    status: int | None = None
    final_url: str = ""
    error: str | None = None
    redirects: int = 0


@dataclass
class ParsedPage:
    url: str
    final_url: str
    depth: int = 0
    status: int | None = None
    headers: dict[str, str] = field(default_factory=dict)
    set_cookies: list[str] = field(default_factory=list)
    response_time_ms: float = 0.0
    size_bytes: int = 0
    content_type: str = ""
    html: str = ""
    soup: BeautifulSoup | None = None
    error: str | None = None
    redirect_chain: list[str] = field(default_factory=list)
    too_large: bool = False

    # Extracted summaries.
    title: str | None = None
    meta_description: str | None = None
    canonical: str | None = None
    canonical_all: list[str] = field(default_factory=list)
    h1: str | None = None
    h1_all: list[str] = field(default_factory=list)
    headings: list[tuple[int, str]] = field(default_factory=list)
    words: int = 0
    html_lang: str | None = None
    viewport: str | None = None
    links: list[LinkRef] = field(default_factory=list)
    images: list[ImageRef] = field(default_factory=list)
    resources: list[ResourceRef] = field(default_factory=list)
    favicon_links: list[str] = field(default_factory=list)
    robots_meta: str = ""
    og_tags: dict[str, str] = field(default_factory=dict)
    twitter_tags: dict[str, str] = field(default_factory=dict)
    json_ld: list[str] = field(default_factory=list)
    charset_meta: bool = False
    link_checks: list[tuple[LinkRef, LinkCheck]] = field(default_factory=list)
    favicon_ok: bool | None = None
    pagespeed: dict[str, Any] | None = None

    @property
    def ok(self) -> bool:
        return self.status is not None and 200 <= self.status < 300 and not self.error

    @property
    def is_html(self) -> bool:
        if self.content_type:
            return "html" in self.content_type.lower()
        return self.soup is not None


@dataclass
class SiteContext:
    start_url: str
    site_host: str
    depth_limit: int
    max_pages: int
    robots_txt: str | None = None
    robots_status: int | None = None
    robots_blocks_all: bool = False
    sitemap_urls: list[str] = field(default_factory=list)
    sitemap_found: bool = False
    sitemap_locations: list[str] = field(default_factory=list)
    https_available: bool | None = None
    http_redirects_to_https: bool | None = None
    pages: list[ParsedPage] = field(default_factory=list)
    canonical_checks: dict[str, LinkCheck] = field(default_factory=dict)
    resource_checks: dict[str, ResourceCheck] = field(default_factory=dict)
    link_checks: dict[str, LinkCheck] = field(default_factory=dict)
    pagespeed: dict[str, Any] | None = None
    notes: list[str] = field(default_factory=list)
