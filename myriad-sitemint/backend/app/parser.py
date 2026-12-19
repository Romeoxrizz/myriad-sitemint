"""HTML parsing: turns a FetchResult into a ParsedPage with extracted summaries."""
from __future__ import annotations

import re
from urllib.parse import urljoin, urlsplit, urlunsplit

from bs4 import BeautifulSoup

from .fetcher import FetchResult
from .models import ImageRef, LinkRef, ParsedPage, ResourceRef
from .security import sanitize_text, same_site

SKIP_SCHEMES = ("mailto:", "tel:", "javascript:", "data:", "blob:", "sms:", "geo:")
ASSET_EXT = {
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".avif", ".svg", ".ico", ".bmp",
    ".css", ".js", ".mjs", ".woff", ".woff2", ".ttf", ".otf", ".eot", ".mp4",
    ".webm", ".mp3", ".pdf", ".zip", ".json", ".xml",
}


def normalize_url(url: str, base: str | None = None) -> str | None:
    """Resolve a URL against a base, drop the fragment and normalize the scheme/host."""
    raw = (url or "").strip()
    if not raw:
        return None
    if raw.startswith("#") or raw.lower().startswith(SKIP_SCHEMES):
        return None
    absolute = urljoin(base or "", raw) if base else raw
    parts = urlsplit(absolute)
    if parts.scheme.lower() not in ("http", "https"):
        return None
    host = (parts.hostname or "").lower().rstrip(".")
    if not host:
        return None
    port = parts.port
    netloc = host
    if ":" in host:
        netloc = f"[{host}]"
    if parts.username or parts.password:
        return None
    if port and not ((parts.scheme == "http" and port == 80) or (parts.scheme == "https" and port == 443)):
        netloc = f"{netloc}:{port}"
    path = parts.path or "/"
    return urlunsplit((parts.scheme.lower(), netloc, path, parts.query, ""))


def canonical_key(url: str) -> str:
    """Key used to detect duplicate URLs."""
    parts = urlsplit(url)
    host = parts.hostname or ""
    if host.startswith("www."):
        host = host[4:]
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme, host, path, parts.query, ""))


def parse_html(result: FetchResult, *, start_url: str, depth: int = 0) -> ParsedPage:
    page = ParsedPage(
        url=result.url,
        final_url=result.final_url or result.url,
        depth=depth,
        status=result.status,
        headers=result.headers,
        set_cookies=result.set_cookies,
        response_time_ms=result.elapsed_ms,
        size_bytes=result.size_bytes,
        content_type=result.content_type,
        html=result.text if (allow_html(result.content_type) and result.text) else "",
        error=result.error,
        redirect_chain=list(result.redirect_chain),
        too_large=result.too_large,
    )
    if result.error and not result.text:
        return page
    if not allow_html(result.content_type):
        return page
    if not result.text:
        return page

    soup = BeautifulSoup(result.text, "html.parser")
    page.soup = soup
    base_url = page.final_url
    base_tag = soup.find("base", href=True)
    if base_tag:
        resolved = urljoin(base_url, base_tag["href"])
        base_url = resolved

    head = soup.head or soup
    html_el = soup.find("html")
    if html_el is not None:
        lang = html_el.get("lang")
        page.html_lang = str(lang).strip() if lang else None

    title_tag = soup.find("title")
    if title_tag:
        page.title = sanitize_text(title_tag.get_text(" ", strip=True), 500) or None

    def meta_content(attr: str, value: str) -> str | None:
        for tag in soup.find_all("meta"):
            key = tag.get(attr)
            if key and key.lower() == value:
                content = tag.get("content")
                return str(content).strip() if content is not None else ""
        return None

    desc = meta_content("name", "description")
    if desc is None:
        desc = meta_content("property", "og:description")
    page.meta_description = sanitize_text(desc, 2000) if desc else None

    robots = meta_content("name", "robots")
    page.robots_meta = (robots or "").lower()

    viewport = meta_content("name", "viewport")
    page.viewport = viewport.lower() if viewport else None

    page.charset_meta = bool(soup.find("meta", charset=True)) or bool(
        meta_content("http-equiv", "content-type")
    )
    for tag in soup.find_all("meta", attrs={"charset": True}):
        page.charset_meta = True
    for tag in soup.find_all("meta"):
        http_equiv = (tag.get("http-equiv") or "").lower()
        if http_equiv == "content-type" and tag.get("content"):
            page.charset_meta = True

    for tag in soup.find_all("meta"):
        prop = (tag.get("property") or "").lower()
        name = (tag.get("name") or "").lower()
        content = tag.get("content")
        if content is None:
            continue
        if prop.startswith("og:"):
            page.og_tags[prop] = str(content).strip()
        if name.startswith("twitter:"):
            page.twitter_tags[name] = str(content).strip()

    # Canonical links.
    canonicals: list[str] = []
    for tag in soup.find_all("link", href=True):
        rels = [r.lower() for r in (tag.get("rel") or [])]
        href = str(tag["href"]).strip()
        if "canonical" in rels:
            resolved = normalize_url(href, base_url)
            if resolved:
                canonicals.append(resolved)
        if "icon" in rels and "apple-touch-icon" not in rels:
            resolved = normalize_url(href, base_url)
            if resolved:
                page.favicon_links.append(resolved)
    page.canonical_all = canonicals
    page.canonical = canonicals[0] if canonicals else None

    # Headings.
    headings: list[tuple[int, str]] = []
    for level in range(1, 7):
        for tag in soup.find_all(f"h{level}"):
            text = sanitize_text(tag.get_text(" ", strip=True), 300)
            if text:
                headings.append((level, text))
    page.headings = headings
    page.h1_all = [t for lvl, t in headings if lvl == 1]
    page.h1 = page.h1_all[0] if page.h1_all else None

    # Structured data must be read before scripts are removed for word counting.
    for tag in soup.find_all("script", attrs={"type": "application/ld+json"}):
        page.json_ld.append(tag.string or tag.get_text() or "")

    # Visible text word count.
    for junk in soup(["script", "style", "noscript", "template", "svg"]):
        junk.decompose()
    body = soup.body or soup
    text = body.get_text(" ", strip=True)
    page.words = len(re.findall(r"[A-Za-z0-9\u00C0-\u024F']+", text))

    # Links.
    seen_links: set[str] = set()
    for tag in soup.find_all("a", href=True):
        href = str(tag["href"]).strip()
        absolute = normalize_url(href, base_url)
        if not absolute or absolute in seen_links:
            continue
        seen_links.add(absolute)
        rels = " ".join(tag.get("rel") or []).lower()
        host = urlsplit(absolute).hostname or ""
        page.links.append(
            LinkRef(
                href=href,
                absolute=absolute,
                text=sanitize_text(tag.get_text(" ", strip=True) or str(tag.get("aria-label") or ""), 200),
                is_internal=same_site(host, urlsplit(base_url).hostname or ""),
                rel=rels,
                nofollow="nofollow" in rels,
            )
        )

    # Images and resources.
    for tag in soup.find_all("img"):
        src = str(tag.get("src") or tag.get("data-src") or "").strip()
        absolute = normalize_url(src, base_url) if src else None
        has_alt = tag.has_attr("alt")
        alt = str(tag.get("alt")) if has_alt else None
        decorative = (tag.get("role") or "").lower() == "presentation" or (tag.get("aria-hidden") or "").lower() == "true"
        page.images.append(
            ImageRef(
                src=src,
                absolute=absolute,
                alt=alt,
                has_alt=has_alt,
                decorative=decorative,
                width=tag.get("width"),
                height=tag.get("height"),
                loading=tag.get("loading"),
            )
        )
        if absolute:
            page.resources.append(ResourceRef(url=src, absolute=absolute, kind="image"))

    for tag in soup.find_all("script", src=True):
        absolute = normalize_url(str(tag["src"]), base_url)
        if not absolute:
            continue
        in_head = tag.find_parent("head") is not None
        script_type = (tag.get("type") or "").lower()
        is_module = script_type == "module"
        has_defer = tag.has_attr("defer") or tag.has_attr("async") or is_module
        page.resources.append(
            ResourceRef(
                url=str(tag["src"]),
                absolute=absolute,
                kind="script",
                in_head=in_head,
                blocking=in_head and not has_defer,
                async_or_defer=has_defer,
            )
        )

    for tag in soup.find_all("link", href=True):
        rels = [r.lower() for r in (tag.get("rel") or [])]
        absolute = normalize_url(str(tag["href"]), base_url)
        if not absolute:
            continue
        if "stylesheet" in rels:
            in_head = tag.find_parent("head") is not None
            page.resources.append(
                ResourceRef(url=str(tag["href"]), absolute=absolute, kind="stylesheet",
                            in_head=in_head, blocking=in_head)
            )
        elif any(r in rels for r in ("preload", "modulepreload", "manifest")):
            page.resources.append(ResourceRef(url=str(tag["href"]), absolute=absolute, kind="other"))
        elif "apple-touch-icon" in rels:
            page.resources.append(ResourceRef(url=str(tag["href"]), absolute=absolute, kind="image"))

    for tag in soup.find_all("source", srcset=True):
        for candidate in str(tag["srcset"]).split(","):
            url_part = candidate.strip().split(" ")[0]
            absolute = normalize_url(url_part, base_url)
            if absolute:
                page.resources.append(ResourceRef(url=url_part, absolute=absolute, kind="image"))

    return page


def allow_html(content_type: str) -> bool:
    if not content_type:
        return True
    ct = content_type.lower()
    return "html" in ct or "xml" in ct and "xhtml" in ct


def looks_like_html(text: str) -> bool:
    head = text[:2000].lower()
    return "<html" in head or "<!doctype html" in head
