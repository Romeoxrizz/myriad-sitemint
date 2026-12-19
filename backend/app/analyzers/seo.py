"""SEO analysis rules (page level and site level)."""
from __future__ import annotations

import json
from collections import defaultdict
from urllib.parse import urlsplit

from ..models import ParsedPage, SiteContext
from ..parser import canonical_key, normalize_url
from ..rules import Finding, finding


def _short_list(items: list[str], limit: int = 5) -> str:
    shown = items[:limit]
    more = f" (+{len(items) - limit} more)" if len(items) > limit else ""
    return "\n".join(shown) + more


def analyze(page: ParsedPage, ctx: SiteContext) -> list[Finding]:
    out: list[Finding] = []
    if not page.ok or page.soup is None or not page.is_html:
        return out
    url = page.final_url

    title = page.title or ""
    if not title:
        out.append(finding("seo-title-missing", url, "<title> element not found in <head>.",
                           ai_fix=f"<title>{_suggest_title(page)}</title>"))
    elif len(title) < 30:
        out.append(finding("seo-title-short", url, f"Title ({len(title)} chars): {title!r}"))
    elif len(title) > 60:
        out.append(finding("seo-title-long", url, f"Title ({len(title)} chars): {title!r}"))

    desc = (page.meta_description or "").strip()
    if not desc:
        out.append(finding("seo-description-missing", url, "No meta description found."))
    elif len(desc) < 70 or len(desc) > 160:
        out.append(finding("seo-description-length", url, f"Description ({len(desc)} chars): {desc[:220]!r}"))

    if len(page.h1_all) == 0:
        out.append(finding("seo-h1-missing", url, "No non-empty <h1> heading found."))
    elif len(page.h1_all) > 1:
        out.append(finding("seo-h1-multiple", url, f"{len(page.h1_all)} H1 headings: " + " | ".join(page.h1_all[:5]),
                           ai_fix="<h1>" + (page.h1_all[0] if page.h1_all else "Page title") + "</h1>"))

    # Heading order gaps.
    prev = None
    gaps: list[str] = []
    for level, text in page.headings:
        if prev is not None and level > prev + 1:
            gaps.append(f"H{prev} -> H{level} ({text[:60]})")
        prev = level
    if gaps:
        out.append(finding("seo-heading-order", url, _short_list(gaps)))

    # Canonical.
    canon = page.canonical_all
    if len(canon) == 0:
        out.append(finding("seo-canonical-missing", url, "No canonical <link> found in <head>.",
                           ai_fix=f'<link rel="canonical" href="{url}">'))
    elif len(canon) > 1:
        out.append(finding("seo-canonical-multiple", url, _short_list(canon)))
    else:
        same = canonical_key(canon[0]) == canonical_key(url)
        if not same:
            out.append(finding("seo-canonical-mismatch", url, f"Page: {url}\nCanonical: {canon[0]}"))

    if "noindex" in page.robots_meta or "none" in page.robots_meta.split(","):
        out.append(finding("seo-noindex", url, f"robots meta: {page.robots_meta!r}"))

    # Social metadata.
    missing_og = [tag for tag in ("og:title", "og:description", "og:image") if not page.og_tags.get(tag)]
    if missing_og:
        out.append(finding("seo-og-missing", url, "Missing Open Graph tags: " + ", ".join(missing_og),
                           ai_fix=_og_snippet(page, url, missing_og)))
    missing_tw = [tag for tag in ("twitter:card", "twitter:title", "twitter:description")
                  if not page.twitter_tags.get(tag)]
    if missing_tw:
        out.append(finding("seo-twitter-missing", url, "Missing Twitter tags: " + ", ".join(missing_tw)))

    # Structured data.
    if not page.json_ld:
        out.append(finding("seo-structured-data-missing", url, "No application/ld+json script found."))
    else:
        for block in page.json_ld:
            raw = (block or "").strip()
            if not raw:
                continue
            try:
                json.loads(raw)
            except (json.JSONDecodeError, TypeError) as exc:
                out.append(finding("seo-structured-data-invalid", url,
                                   f"JSON-LD parse error: {exc.msg if hasattr(exc, 'msg') else exc}: {raw[:200]}"))

    # URL readability.
    parts = urlsplit(url)
    reasons = []
    if any(c.isupper() for c in parts.path):
        reasons.append("uppercase characters in path")
    if "_" in parts.path:
        reasons.append("underscores in path")
    if len(url) > 100:
        reasons.append(f"URL length {len(url)} > 100")
    if parts.query and len(parts.query.split("&")) > 3:
        reasons.append(f"{len(parts.query.split('&'))} query parameters")
    if reasons:
        out.append(finding("seo-url-unreadable", url, "; ".join(reasons) + f"\nURL: {url}"))

    # Internal links.
    if not any(link.is_internal for link in page.links):
        out.append(finding("seo-internal-links-none", url, f"No same-site links found among {len(page.links)} links."))

    # Thin content.
    if page.status == 200 and page.words < 100:
        out.append(finding("seo-thin-content", url, f"Visible word count: {page.words}"))

    return out


def site_analyze(ctx: SiteContext) -> list[Finding]:
    out: list[Finding] = []
    pages = [p for p in ctx.pages if p.ok and p.is_html and p.soup is not None]
    start = ctx.start_url

    # Duplicate titles / descriptions.
    titles: dict[str, list[str]] = defaultdict(list)
    descs: dict[str, list[str]] = defaultdict(list)
    for page in pages:
        if page.title:
            titles[page.title.strip().lower()].append(page.final_url)
        if page.meta_description and page.meta_description.strip():
            descs[page.meta_description.strip().lower()].append(page.final_url)
    for title, urls in titles.items():
        if len(urls) > 1:
            out.append(finding("seo-title-duplicate", urls[0],
                               f"Title {title!r} used on {len(urls)} pages:\n" + _short_list(urls)))
    for desc, urls in descs.items():
        if len(urls) > 1:
            out.append(finding("seo-description-duplicate", urls[0],
                               f"Same description used on {len(urls)} pages:\n" + _short_list(urls)))

    # robots.txt and sitemap.
    if ctx.robots_status is None or ctx.robots_status >= 400:
        out.append(finding("seo-robots-missing", start,
                           f"GET /robots.txt returned {ctx.robots_status if ctx.robots_status is not None else 'no response'}."))
    if ctx.robots_blocks_all:
        out.append(finding("seo-robots-blocks-site", start, "robots.txt contains 'User-agent: *' and 'Disallow: /'."))
    if not ctx.sitemap_found:
        out.append(finding("seo-sitemap-missing", start, "No reachable XML sitemap at /sitemap.xml or in robots.txt."))

    # Canonical targets that fail.
    for page in pages:
        for canonical in page.canonical_all:
            check = ctx.canonical_checks.get(canonical)
            if check and (check.error or (check.status is not None and check.status >= 400)):
                out.append(finding("seo-canonical-broken", page.final_url,
                                   f"Canonical {canonical} -> {check.error or f'HTTP {check.status}'}"))

    # Orphan pages (no incoming internal links from crawled pages).
    incoming: dict[str, set[str]] = defaultdict(set)
    for page in pages:
        for link in page.links:
            if link.is_internal and link.absolute:
                target = canonical_key(link.absolute)
                incoming[target].add(canonical_key(page.final_url))
    start_key = canonical_key(start)
    root_key = canonical_key(urlsplit(start).scheme + "://" + (urlsplit(start).netloc or "") + "/")
    for page in pages:
        key = canonical_key(page.final_url)
        sources = incoming.get(key, set())
        if not sources and key not in (start_key, root_key):
            out.append(finding("seo-orphan-page", page.final_url, "No incoming internal links found from crawled pages."))

    return out


def _suggest_title(page: ParsedPage) -> str:
    if page.h1:
        return page.h1[:60]
    parts = urlsplit(page.final_url)
    name = parts.path.strip("/").replace("/", " ").replace("-", " ").replace("_", " ").title()
    return (name or (parts.hostname or "Home"))[:60]


def _og_snippet(page: ParsedPage, url: str, missing: list[str]) -> str:
    title = (page.title or _suggest_title(page)).replace('"', "&quot;")
    desc = (page.meta_description or "Add a short description of this page.").replace('"', "&quot;")
    lines = []
    for tag in missing:
        if tag == "og:title":
            lines.append(f'<meta property="og:title" content="{title}">')
        elif tag == "og:description":
            lines.append(f'<meta property="og:description" content="{desc}">')
        elif tag == "og:image":
            lines.append(f'<meta property="og:image" content="https://{urlsplit(url).netloc}/og-image.png">')
    lines.append(f'<meta property="og:url" content="{url}">')
    return "\n".join(lines)
