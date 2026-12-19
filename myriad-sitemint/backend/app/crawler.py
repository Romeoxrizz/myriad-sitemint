"""Asynchronous website crawler with robots.txt, sitemap discovery and bounded checks."""
from __future__ import annotations

import asyncio
import re
import time
import xml.etree.ElementTree as ET
from typing import Awaitable, Callable
from urllib.parse import urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser

from .config import Settings
from .fetcher import FetchResult, SafeFetcher
from .models import LinkCheck, ParsedPage, ResourceCheck, SiteContext
from .parser import ASSET_EXT, canonical_key, normalize_url, parse_html
from .security import UnsafeURLError, same_site, validate_public_url

ProgressCb = Callable[[str, int, int], Awaitable[None]]


def _origin(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}"


def _url_has_asset_ext(url: str) -> bool:
    path = urlsplit(url).path.lower()
    return any(path.endswith(ext) for ext in ASSET_EXT)


def _parse_robots(text: str, base: str) -> tuple[RobotFileParser, float, list[str], bool]:
    rp = RobotFileParser()
    rp.parse(text.splitlines())
    delay_s = 0.0
    delay_match = re.search(r"(?im)^\s*crawl-delay\s*:\s*([\d.]+)", text)
    if delay_match:
        try:
            delay_s = max(0.0, float(delay_match.group(1)))
        except ValueError:
            delay_s = 0.0
    sitemaps = re.findall(r"(?im)^\s*sitemap\s*:\s*(\S+)", text)
    resolved_sitemaps = [normalize_url(s, base) for s in sitemaps]
    # Detect a global block for all agents.
    blocks_all = False
    current_agents: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip().lower()
        value = value.strip()
        if key == "user-agent":
            current_agents.append(value.lower())
        elif key == "disallow":
            if value == "/" and ("*" in current_agents):
                blocks_all = True
        elif key == "allow":
            if value in ("/", "") and "*" in current_agents:
                blocks_all = False
    return rp, delay_s, [s for s in resolved_sitemaps if s], blocks_all


def _extract_sitemap_locs(xml_text: str) -> tuple[list[str], list[str]]:
    """Return (page_urls, nested_sitemap_urls) from a sitemap or index."""
    urls: list[str] = []
    nested: list[str] = []
    try:
        root = ET.fromstring(xml_text.strip())
    except ET.ParseError:
        return urls, nested

    def local(tag: str) -> str:
        return tag.rsplit("}", 1)[-1].lower()

    if local(root.tag) == "sitemapindex":
        for child in root:
            if local(child.tag) == "sitemap":
                for el in child:
                    if local(el.tag) == "loc" and el.text:
                        nested.append(el.text.strip())
        return urls, nested
    for el in root.iter():
        if local(el.tag) == "url":
            for sub in el:
                if local(sub.tag) == "loc" and sub.text:
                    urls.append(sub.text.strip())
    return urls, nested


class _ActiveCrawl:
    def __init__(self, start_url: str, max_depth: int, max_pages: int, settings: Settings,
                 on_progress: ProgressCb | None, cancel_event: asyncio.Event | None):
        self.start_url = start_url
        self.max_depth = max_depth
        self.max_pages = max_pages
        self.settings = settings
        self.on_progress = on_progress
        self.cancel_event = cancel_event or asyncio.Event()
        self.fetcher = SafeFetcher(settings)
        self.ctx = SiteContext(
            start_url=start_url,
            site_host=urlsplit(start_url).hostname or "",
            depth_limit=max_depth,
            max_pages=max_pages,
        )
        self.robots: RobotFileParser | None = None
        self.delay_s = settings.crawl_delay_ms / 1000.0
        self.visited: set[str] = set()
        self._sem = asyncio.Semaphore(max(1, settings.concurrency))
        self.progress = "Starting crawl"

    async def notify(self) -> None:
        if self.on_progress:
            await self.on_progress(self.progress, len(self.ctx.pages), self.ctx.max_pages)

    async def run(self) -> SiteContext:
        try:
            await self._crawl()
        except asyncio.CancelledError:
            self.ctx.notes.append("Crawl was cancelled; results cover the pages fetched so far.")
        finally:
            await self.fetcher.aclose()
        return self.ctx

    async def _crawl(self) -> None:
        ctx = self.ctx
        origin = _origin(self.start_url)

        # 1. robots.txt
        self.progress = "Reading robots.txt"
        await self.notify()
        robots_res = await self.fetcher.fetch(f"{origin}/robots.txt", max_bytes=512_000)
        ctx.robots_status = robots_res.status
        if robots_res.status == 200 and robots_res.text:
            ctx.robots_txt = robots_res.text[:200_000]
            rp, delay_s, sitemaps, blocks_all = _parse_robots(ctx.robots_txt, origin)
            self.robots = rp
            self.delay_s = max(self.settings.crawl_delay_ms / 1000.0, min(delay_s, 5.0))
            ctx.robots_blocks_all = blocks_all
            ctx.sitemap_locations.extend(sitemaps)

        # 2. sitemap discovery
        self.progress = "Discovering sitemap"
        await self.notify()
        candidates = list(dict.fromkeys(ctx.sitemap_locations + [f"{origin}/sitemap.xml"]))
        seen_maps: set[str] = set()
        sitemap_urls: list[str] = []
        queue = candidates[:4]
        fetched_maps = 0
        while queue and fetched_maps < 6:
            map_url = queue.pop(0)
            if map_url in seen_maps:
                continue
            seen_maps.add(map_url)
            res = await self.fetcher.fetch(map_url, max_bytes=1_500_000)
            fetched_maps += 1
            if res.status == 200 and res.text and ("<urlset" in res.text or "<sitemapindex" in res.text):
                ctx.sitemap_found = True
                pages, nested = _extract_sitemap_locs(res.text)
                sitemap_urls.extend(pages)
                for nested_url in nested[:5]:
                    resolved = normalize_url(nested_url, map_url)
                    if resolved and resolved not in seen_maps and same_site(urlsplit(resolved).hostname or "", ctx.site_host):
                        queue.append(resolved)
                if len(sitemap_urls) > 500:
                    break
        valid_sitemap_urls: list[str] = []
        for raw in sitemap_urls:
            resolved = normalize_url(raw)
            if resolved and same_site(urlsplit(resolved).hostname or "", ctx.site_host) and not _url_has_asset_ext(resolved):
                if resolved not in valid_sitemap_urls:
                    valid_sitemap_urls.append(resolved)
        ctx.sitemap_urls = valid_sitemap_urls[:500]

        # 3. HTTPS availability and http->https redirect (passive check).
        self.progress = "Checking HTTPS configuration"
        await self.notify()
        await self._check_https()

        # 4. BFS crawl by depth level.
        start_allowed = self._allowed(self.start_url)
        frontier: list[tuple[str, int]] = []
        if start_allowed:
            frontier.append((self.start_url, 0))
        seeds = [u for u in ctx.sitemap_urls if self._allowed(u) and canonical_key(u) not in {canonical_key(self.start_url)}]
        if self.max_depth >= 1:
            for u in seeds[: self.max_pages]:
                frontier.append((u, 1))
        ctx.notes.append(f"Sitemap URLs discovered: {len(ctx.sitemap_urls)}")
        if not start_allowed:
            ctx.notes.append("robots.txt disallows the start URL, so it was not fetched.")

        pages_by_key: dict[str, ParsedPage] = {}
        while frontier and len(self.visited) < self.max_pages:
            if self.cancel_event.is_set():
                raise asyncio.CancelledError()
            remaining = self.max_pages - len(self.visited)
            batch = frontier[:remaining]
            frontier = frontier[remaining:]
            next_frontier: list[tuple[str, int]] = []
            tasks = []
            pairs: list[tuple[str, int]] = []
            seen_in_batch: set[str] = set()
            for url, depth in batch:
                key = canonical_key(url)
                if key in self.visited or key in seen_in_batch:
                    continue
                if not self._allowed(url):
                    continue
                seen_in_batch.add(key)
                self.visited.add(key)
                pairs.append((url, depth))
                tasks.append(self._fetch_page(url, depth))
            if not tasks:
                continue
            results = await asyncio.gather(*tasks, return_exceptions=True)
            for (url, depth), item in zip(pairs, results):
                if isinstance(item, BaseException) or item is None:
                    continue
                page = item
                # Deduplicate by final URL too.
                fkey = canonical_key(page.final_url or page.url)
                if fkey in pages_by_key and pages_by_key[fkey] is not page:
                    continue
                pages_by_key[fkey] = page
                ctx.pages.append(page)
                if page.is_html and page.ok:
                    for link in page.links:
                        if not link.is_internal or not link.absolute:
                            continue
                        if _url_has_asset_ext(link.absolute):
                            continue
                        lkey = canonical_key(link.absolute)
                        if lkey in self.visited or lkey in seen_in_batch:
                            continue
                        next_frontier.append((link.absolute, depth + 1))
                await self.notify()

            # Only descend if depth allows.
            frontier.extend([(u, d) for u, d in next_frontier if d <= self.max_depth])
            frontier = list({canonical_key(u): (u, d) for u, d in frontier}.values())
            if self.delay_s > 0 and frontier:
                await asyncio.sleep(min(self.delay_s, 0.5))

        await self._run_checks()

    def _allowed(self, url: str) -> bool:
        if self.robots is None:
            return True
        try:
            return self.robots.can_fetch("*", url)
        except Exception:
            return True

    async def _fetch_page(self, url: str, depth: int) -> ParsedPage | None:
        async with self._sem:
            if self.cancel_event.is_set():
                raise asyncio.CancelledError()
            if self.delay_s > 0:
                await asyncio.sleep(self.delay_s)
            res: FetchResult = await self.fetcher.fetch(url, max_bytes=self.settings.max_html_bytes)
            return parse_html(res, start_url=self.start_url, depth=depth)

    async def _check_https(self) -> None:
        ctx = self.ctx
        parts = urlsplit(self.start_url)
        if parts.scheme == "https":
            ctx.https_available = True
            http_url = urlunsplit(("http", parts.netloc, parts.path or "/", parts.query, ""))
            res = await self.fetcher.fetch(http_url, method="GET", read_body=False)
            if res.error:
                ctx.http_redirects_to_https = None  # could not verify
            elif (res.final_url or "").lower().startswith("https://") and len(res.redirect_chain) > 1 and res.status and res.status < 400:
                # The fetcher follows redirects, so ending on https:// proves the http->https redirect.
                ctx.http_redirects_to_https = True
            elif res.status in (301, 302, 303, 307, 308):
                loc = res.headers.get("location", "")
                resolved = normalize_url(loc, http_url) or ""
                ctx.http_redirects_to_https = resolved.lower().startswith("https://")
            elif res.status and 200 <= res.status < 300:
                ctx.http_redirects_to_https = False
        else:
            https_url = urlunsplit(("https", parts.netloc, parts.path or "/", parts.query, ""))
            res = await self.fetcher.fetch(https_url, method="GET", read_body=False)
            ctx.https_available = bool(res.status and 200 <= res.status < 400 and not res.error)
            http_res = await self.fetcher.fetch(self.start_url, method="GET", read_body=False)
            ctx.http_redirects_to_https = bool(
                not http_res.error
                and (http_res.final_url or "").lower().startswith("https://")
                and len(http_res.redirect_chain) > 1
            )

    async def _check_url(self, url: str) -> LinkCheck:
        """HEAD, then fallback GET (headers only) for a link status check."""
        cached = self.ctx.link_checks.get(url)
        if cached is not None:
            return cached
        async with self._sem:
            if self.cancel_event.is_set():
                raise asyncio.CancelledError()
            res = await self.fetcher.fetch(url, method="HEAD", read_body=False)
            if res.error and "Redirect loop" not in res.error and "Unsafe" not in res.error:
                # Some hosts reject HEAD or do not answer it; try GET without body.
                res = await self.fetcher.fetch(url, method="GET", read_body=False)
            elif res.status in (403, 405, 501):
                res = await self.fetcher.fetch(url, method="GET", read_body=False)
        if "Redirect loop" in (res.error or "") or "Too many redirects" in (res.error or ""):
            check = LinkCheck(url=url, status=res.status, final_url=res.final_url, error=res.error,
                              redirects=len(res.redirect_chain) - 1)
        elif res.error and res.status is None:
            check = LinkCheck(url=url, status=None, final_url=url, error=res.error, redirects=0)
        else:
            redirects = max(0, len(res.redirect_chain) - 1)
            check = LinkCheck(url=url, status=res.status, final_url=res.final_url, error=res.error, redirects=redirects)
            if res.status and res.status >= 400:
                check.error = res.error or ""
        self.ctx.link_checks[url] = check
        return check

    async def _run_checks(self) -> None:
        ctx = self.ctx
        html_pages = [p for p in ctx.pages if p.is_html and p.ok and p.soup is not None]

        # Preload statuses of crawled pages so links to them need no extra request.
        crawled_checks: dict[str, LinkCheck] = {}
        for page in ctx.pages:
            if page.error and page.status is None:
                err = "Fetch failed"
                if "Redirect loop" in page.error or "Too many redirects" in page.error:
                    err = page.error
                crawled_checks[canonical_key(page.final_url or page.url)] = LinkCheck(
                    url=page.final_url or page.url, status=None, final_url=page.final_url or page.url, error=err
                )
            else:
                crawled_checks[canonical_key(page.final_url or page.url)] = LinkCheck(
                    url=page.url, status=page.status, final_url=page.final_url or page.url
                )

        # Links.
        self.progress = "Checking links"
        await self.notify()
        internal_urls: list[str] = []
        external_urls: list[str] = []
        for page in html_pages:
            for link in page.links:
                if not link.absolute:
                    continue
                if link.is_internal:
                    if link.absolute not in internal_urls:
                        internal_urls.append(link.absolute)
                elif link.absolute not in external_urls:
                    external_urls.append(link.absolute)
        # Internal links: reuse crawled status when possible.
        to_check: list[str] = []
        for url in internal_urls[:200]:
            key = canonical_key(url)
            if key in crawled_checks:
                ctx.link_checks[url] = crawled_checks[key]
            else:
                to_check.append(url)
        to_check.extend(external_urls[: self.settings.max_external_link_checks])
        await asyncio.gather(*[self._check_url(u) for u in to_check])
        for page in html_pages:
            checks: list[tuple] = []
            for link in page.links:
                if link.absolute and link.absolute in ctx.link_checks:
                    checks.append((link, ctx.link_checks[link.absolute]))
            page.link_checks = checks

        # Resources (images, scripts, stylesheets).
        self.progress = "Checking images and assets"
        await self.notify()
        resources: dict[str, tuple[str, bool]] = {}
        for page in html_pages:
            for res in page.resources:
                if not res.absolute:
                    continue
                host = urlsplit(res.absolute).hostname or ""
                internal = same_site(host, ctx.site_host)
                if not internal and res.kind != "image":
                    continue
                resources.setdefault(res.absolute, (res.kind, internal))
        # Internal assets first, then bounded external images.
        ordered = sorted(resources.items(), key=lambda kv: (not kv[1][1], kv[0]))
        ordered = ordered[:150]
        async def check_resource(url: str, kind: str) -> None:
            async with self._sem:
                if self.cancel_event.is_set():
                    raise asyncio.CancelledError()
                res = await self.fetcher.fetch(url, method="HEAD", read_body=False)
                if res.error or res.status in (403, 405, 501) or (res.error is None and res.status is None):
                    res = await self.fetcher.fetch(url, method="GET", read_body=False)
                size = None
                cl = res.headers.get("content-length", "")
                if cl.isdigit():
                    size = int(cl)
                elif res.size_bytes:
                    size = res.size_bytes
                cache = res.headers.get("cache-control") or res.headers.get("expires") or ""
                ctx.resource_checks[url] = ResourceCheck(
                    url=url, kind=kind, status=res.status, size=size,
                    content_type=res.content_type, cache_control=cache, error=res.error,
                )
        await asyncio.gather(*[check_resource(url, info[0]) for url, info in ordered])

        # Favicon on the primary page.
        if html_pages:
            primary = html_pages[0]
            favicon_url = primary.favicon_links[0] if primary.favicon_links else normalize_url("/favicon.ico", _origin(primary.final_url))
            if favicon_url:
                fres = await self.fetcher.fetch(favicon_url, method="GET", read_body=False)
                ct = fres.content_type.lower()
                primary.favicon_ok = bool(fres.status and 200 <= fres.status < 300 and ("image" in ct or "icon" in ct or ct == ""))

        # Canonical targets.
        canon_urls: list[str] = []
        for page in html_pages:
            for canonical in page.canonical_all:
                if canonical not in crawled_checks and canonical not in canon_urls:
                    canon_urls.append(canonical)
        await asyncio.gather(*[self._check_canonical(u) for u in canon_urls[:40]])

        # Optional PageSpeed Insights.
        pagespeed_key = self.settings.pagespeed_api_key
        if pagespeed_key:
            self.progress = "Requesting PageSpeed Insights"
            await self.notify()
            from .pagespeed import fetch_pagespeed
            ctx.pagespeed = await fetch_pagespeed(self.start_url, pagespeed_key, timeout=self.settings.request_timeout_s * 2)
        else:
            ctx.notes.append("Core Web Vitals not measured: PAGESPEED_API_KEY is not configured.")

    async def _check_canonical(self, url: str) -> None:
        res = await self._check_url(url)
        self.ctx.canonical_checks[url] = res


async def crawl(
    start_url: str,
    *,
    max_depth: int,
    max_pages: int,
    settings: Settings,
    on_progress: ProgressCb | None = None,
    cancel_event: asyncio.Event | None = None,
) -> SiteContext:
    """Crawl a public site and return the full SiteContext (pages, checks, notes)."""
    target = await validate_public_url(start_url)
    crawl_job = _ActiveCrawl(target.url, max_depth, max_pages, settings, on_progress, cancel_event)
    return await crawl_job.run()


__all__ = ["crawl", "UnsafeURLError"]
