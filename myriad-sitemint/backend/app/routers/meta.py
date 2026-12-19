"""Health, metadata and rule catalogue endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Query

from ..config import get_settings
from ..rules import RULES
from ..scoring import CATEGORIES, REPEAT_FACTOR, SEVERITY_DEDUCTION
from ..serializers import SEVERITIES

router = APIRouter(prefix="/api", tags=["meta"])

VERSION = "1.0.0"


@router.get("/health")
def health() -> dict:
    return {"status": "ok", "app": "MYRIAD SITEMINT", "version": VERSION}


@router.get("/meta")
def meta() -> dict:
    s = get_settings()
    return {
        "name": "MYRIAD SITEMINT",
        "company": "MYRIAD",
        "version": VERSION,
        "tagline": "Every website has a story. Find what's broken. Fix what matters.",
        "categories": list(CATEGORIES),
        "severities": list(SEVERITIES),
        "rule_count": len(RULES),
        "default_weights": s.default_weights(),
        "limits": {
            "default_max_pages": s.default_max_pages,
            "max_pages_cap": s.max_pages_cap,
            "default_max_depth": s.default_max_depth,
            "max_depth_cap": s.max_depth_cap,
            "concurrency": s.concurrency,
            "crawl_delay_ms": s.crawl_delay_ms,
            "request_timeout_s": s.request_timeout_s,
            "max_response_bytes": s.max_response_bytes,
            "max_html_bytes": s.max_html_bytes,
            "max_external_link_checks": s.max_external_link_checks,
        },
        "scoring": {
            "method": "100 minus severity deductions per category, weighted average overall.",
            "severity_deduction": SEVERITY_DEDUCTION,
            "repeat_factor": REPEAT_FACTOR,
            "grades": {"A+": ">= 95", "A": ">= 90", "B": ">= 80", "C": ">= 70", "D": ">= 60", "F": "< 60"},
        },
        "features": {
            "ai_configured": bool(s.ai_api_key),
            "pagespeed_configured": bool(s.pagespeed_api_key),
            "ai_optional": True,
        },
    }


@router.get("/rules")
def rules(category: str | None = Query(default=None)) -> list[dict]:
    items = []
    for rule in RULES.values():
        if category and rule.category != category:
            continue
        items.append({
            "id": rule.id,
            "category": rule.category,
            "severity": rule.severity,
            "title": rule.title,
            "description": rule.description,
            "why": rule.why,
            "recommendation": rule.recommendation,
            "technical_explanation": rule.technical_explanation,
            "impact": rule.impact,
            "fix_difficulty": rule.fix_difficulty,
            "automated": rule.automated,
        })
    return items
