"""Optional PageSpeed Insights integration for measured Core Web Vitals."""
from __future__ import annotations

import httpx

PSI_ENDPOINT = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"

METRIC_LABELS = {
    "LARGEST_CONTENTFUL_PAINT_MS": "LCP",
    "FIRST_INPUT_DELAY_MS": "FID",
    "CUMULATIVE_LAYOUT_SHIFT_SCORE": "CLS",
    "INTERACTION_TO_NEXT_PAINT": "INP",
    "EXPERIMENTAL_TIME_TO_FIRST_BYTE": "TTFB",
    "TOTAL_BLOCKING_TIME": "TBT",
    "SPEED_INDEX": "Speed Index",
}


def _rating(score: float | None) -> str:
    if score is None:
        return "unknown"
    if score >= 0.9:
        return "good"
    if score >= 0.5:
        return "average"
    return "poor"


async def fetch_pagespeed(url: str, api_key: str, *, strategy: str = "mobile", timeout: float = 45.0) -> dict | None:
    """Call PageSpeed Insights. Returns None when the API fails or is unavailable."""
    params = [
        ("url", url),
        ("key", api_key),
        ("strategy", strategy),
        ("category", "performance"),
        ("category", "accessibility"),
        ("category", "best-practices"),
        ("category", "seo"),
    ]
    try:
        async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
            resp = await client.get(PSI_ENDPOINT, params=params)
        if resp.status_code != 200:
            return None
        data = resp.json()
    except (httpx.HTTPError, ValueError):
        return None

    lh = data.get("lighthouseResult") or {}
    audits = lh.get("audits") or {}
    metrics = []
    for audit_id, audit in audits.items():
        details = (audit or {}).get("details") or {}
        if details.get("type") != "opportunity" and (audit or {}).get("score") is None:
            continue
        if not (audit or {}).get("numericValue") and not (audit or {}).get("displayValue"):
            continue
        name = (audit or {}).get("title") or audit_id
        if details.get("type") == "opportunity":
            continue
        metrics.append({
            "name": name,
            "value": (audit or {}).get("displayValue") or str((audit or {}).get("numericValue")),
            "rating": _rating((audit or {}).get("score")),
        })
    categories = {}
    for key, cat in (lh.get("categories") or {}).items():
        categories[key] = round(float(cat.get("score") or 0) * 100, 1)
    # Field data (real user metrics) when available.
    field = {}
    le = data.get("loadingExperience") or {}
    for metric_id, metric in (le.get("metrics") or {}).items():
        field[METRIC_LABELS.get(metric_id, metric_id)] = {
            "category": (metric or {}).get("category"),
            "percentile": (metric or {}).get("percentile"),
        }
    return {
        "strategy": strategy,
        "source": "PageSpeed Insights API v5",
        "categories": categories,
        "metrics": metrics[:12],
        "field_metrics": field,
    }
