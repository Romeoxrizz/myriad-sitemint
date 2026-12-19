"""Automated accessibility checks.

These are potential issues found by static analysis of the HTML. They do not
replace manual testing with a screen reader or keyboard.
"""
from __future__ import annotations

import re
from urllib.parse import urlsplit

from ..models import ParsedPage, SiteContext
from ..rules import Finding, finding

GENERIC_LINK_TEXT = {
    "click here", "here", "read more", "more", "learn more", "see more", "link", "this", "details",
}
SKIP_INPUT_TYPES = {"hidden", "submit", "button", "reset", "image"}
FOCUSABLE_SELECTOR = "a[href], button, input, select, textarea, [tabindex]"
HEX_COLOR_RE = re.compile(r"^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
RGB_COLOR_RE = re.compile(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*[\d.]+)?\s*\)$")


def _fmt(items: list[str], limit: int = 5) -> str:
    more = f"\n(+{len(items) - limit} more)" if len(items) > limit else ""
    return "\n".join(items[:limit]) + more


def _accessible_name(tag) -> str:
    for attr in ("aria-label", "aria-labelledby", "title"):
        val = tag.get(attr)
        if val and str(val).strip():
            if attr == "aria-labelledby":
                return str(val).strip()  # presence counts; broken refs checked separately
            return str(val).strip()
    text = tag.get_text(" ", strip=True)
    if text:
        return text
    # Text alternative from child images / svg title.
    img_alt = tag.find("img", alt=True)
    if img_alt and str(img_alt.get("alt")).strip():
        return str(img_alt.get("alt")).strip()
    svg = tag.find("svg")
    if svg is not None:
        title = svg.find("title")
        if title and title.get_text(strip=True):
            return title.get_text(strip=True)
        if svg.get("aria-label"):
            return str(svg.get("aria-label"))
    return ""


def _parse_color(value: str) -> tuple[int, int, int] | None:
    value = value.strip().lower()
    m = HEX_COLOR_RE.match(value)
    if m:
        h = m.group(1)
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    m = RGB_COLOR_RE.match(value)
    if m:
        return int(m.group(1)), int(m.group(2)), int(m.group(3))
    named = {"white": (255, 255, 255), "black": (0, 0, 0), "red": (255, 0, 0), "gray": (128, 128, 128), "grey": (128, 128, 128)}
    return named.get(value)


def _luminance(rgb: tuple[int, int, int]) -> float:
    def chan(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * chan(r) + 0.7152 * chan(g) + 0.0722 * chan(b)


def contrast_ratio(fg: tuple[int, int, int], bg: tuple[int, int, int]) -> float:
    l1, l2 = _luminance(fg), _luminance(bg)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def analyze(page: ParsedPage, ctx: SiteContext) -> list[Finding]:
    out: list[Finding] = []
    soup = page.soup
    if not page.ok or soup is None or not page.is_html:
        return out
    url = page.final_url

    # 1. Images without alt text.
    missing_alt = []
    for img in page.images:
        if img.decorative:
            continue
        if not img.has_alt or not (img.alt or "").strip():
            missing_alt.append(img.absolute or img.src or "(inline image)")
    if missing_alt:
        out.append(finding("a11y-img-alt-missing", url, _fmt(missing_alt)))

    # 2. Form controls without labels.
    label_for = {str(l.get("for")).strip() for l in soup.find_all("label", attrs={"for": True})}
    unlabeled = []
    for el in soup.find_all(["input", "select", "textarea"]):
        if el.name == "input" and (el.get("type") or "text").lower() in SKIP_INPUT_TYPES:
            continue
        if el.get("aria-label") or el.get("aria-labelledby") or el.get("title"):
            continue
        if el.find_parent("label") is not None:
            continue
        el_id = el.get("id")
        if el_id and str(el_id) in label_for:
            continue
        unlabeled.append(f"<{el.name}" + (f' type="{el.get("type")}"' if el.get("type") else "") +
                         (f' name="{el.get("name")}"' if el.get("name") else "") + ">")
    if unlabeled:
        out.append(finding("a11y-form-label-missing", url, _fmt(unlabeled)))

    # 3. Buttons without accessible names.
    unnamed_buttons = []
    for btn in soup.find_all("button"):
        if not _accessible_name(btn):
            unnamed_buttons.append(str(btn)[:160])
    for inp in soup.find_all("input", attrs={"type": "button"}) + soup.find_all("input", attrs={"type": "submit"}):
        if not (inp.get("value") or "").strip() and not _accessible_name(inp):
            unnamed_buttons.append(str(inp)[:160])
    if unnamed_buttons:
        out.append(finding("a11y-button-name-empty", url, _fmt(unnamed_buttons)))

    # 4. Links without names / with generic names.
    empty_links = []
    generic_links = []
    for a in soup.find_all("a", href=True):
        name = _accessible_name(a).strip()
        if not name:
            empty_links.append(f'<a href="{a.get("href")}">')
        elif name.lower() in GENERIC_LINK_TEXT:
            generic_links.append(f'"{name}" -> {a.get("href")}')
    if empty_links:
        out.append(finding("a11y-link-name-empty", url, _fmt(empty_links)))
    if generic_links:
        out.append(finding("a11y-link-name-generic", url, _fmt(generic_links)))

    # 5. Document language.
    if not page.html_lang:
        out.append(finding("a11y-html-lang-missing", url, "<html> has no lang attribute.",
                           ai_fix='<html lang="en">'))

    # 6. Heading order.
    prev = None
    gaps = []
    for level, text in page.headings:
        if prev is not None and level > prev + 1:
            gaps.append(f"H{prev} -> H{level} ({text[:50]})")
        prev = level
    if gaps:
        out.append(finding("a11y-heading-order", url, _fmt(gaps)))

    # 7. Landmarks.
    if soup.find("main") is None and soup.find(attrs={"role": "main"}) is None:
        out.append(finding("a11y-landmark-main-missing", url, "No <main> element or role='main' found."))

    # 8. Positive tabindex.
    positives = []
    for el in soup.find_all(attrs={"tabindex": True}):
        try:
            if int(str(el.get("tabindex")).strip()) > 0:
                positives.append(str(el)[:160])
        except ValueError:
            pass
    if positives:
        out.append(finding("a11y-tabindex-positive", url, _fmt(positives)))

    # 9. aria-hidden containing focusable elements.
    bad_hidden = []
    for el in soup.find_all(attrs={"aria-hidden": "true"}):
        if el.name in ("a", "button", "input", "select", "textarea"):
            bad_hidden.append(str(el)[:160])
        elif el.select_one("a[href], button, input, select, textarea, [tabindex]"):
            bad_hidden.append(str(el)[:160])
    if bad_hidden:
        out.append(finding("a11y-aria-hidden-focusable", url, _fmt(bad_hidden)))

    # 10. Broken ARIA id references.
    ids = {str(el.get("id")) for el in soup.find_all(id=True)}
    broken_refs = []
    for el in soup.find_all(attrs={"aria-labelledby": True}) + soup.find_all(attrs={"aria-describedby": True}):
        for attr in ("aria-labelledby", "aria-describedby"):
            val = el.get(attr)
            if not val:
                continue
            for ref in str(val).split():
                if ref not in ids:
                    broken_refs.append(f'{attr}="{val}" -> missing id "{ref}"')
    if broken_refs:
        out.append(finding("a11y-aria-reference-broken", url, _fmt(broken_refs)))

    # 11. Inline-style contrast (potential issue, computed from inline styles only).
    low_contrast = []
    for el in soup.find_all(style=True):
        style = str(el.get("style", ""))
        if "color" not in style:
            continue
        color_m = re.search(r"(?<![-a-z])color\s*:\s*([^;]+)", style)
        bg_m = re.search(r"background(?:-color)?\s*:\s*([^;]+)", style)
        if not color_m or not bg_m:
            continue
        fg = _parse_color(color_m.group(1))
        bg = _parse_color(bg_m.group(1))
        if not fg or not bg:
            continue
        ratio = contrast_ratio(fg, bg)
        if ratio < 4.5:
            text = el.get_text(" ", strip=True)[:50]
            low_contrast.append(f'ratio {ratio:.2f}:1 (fg {color_m.group(1).strip()} on bg {bg_m.group(1).strip()}) "{text}"')
    if low_contrast:
        out.append(finding("a11y-contrast-inline", url, _fmt(low_contrast)))

    # 12. iframes without title.
    untitled_iframes = [str(f)[:160] for f in soup.find_all("iframe") if not (f.get("title") or "").strip()]
    if untitled_iframes:
        out.append(finding("a11y-iframe-title-missing", url, _fmt(untitled_iframes)))

    # 13. Viewport zoom disabled.
    vp = page.viewport or ""
    if "user-scalable=no" in vp or re.search(r"maximum-scale\s*=\s*1(?:\.0)?(?![0-9])", vp):
        out.append(finding("a11y-viewport-zoom-disabled", url, f"viewport: {vp!r}"))

    # 14. Videos without caption tracks.
    uncaptioned = []
    for video in soup.find_all("video"):
        tracks = video.find_all("track")
        if not any((t.get("kind") or "captions").lower() in ("captions", "subtitles") for t in tracks):
            uncaptioned.append(str(video)[:160])
    if uncaptioned:
        out.append(finding("a11y-video-captions", url, _fmt(uncaptioned)))

    return out
