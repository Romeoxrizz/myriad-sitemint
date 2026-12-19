"""ORM to plain-dict serializers used by the API and report builders."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import Issue, Page, Scan

CATEGORIES = ("seo", "performance", "accessibility", "security", "technical")
SEVERITIES = ("critical", "high", "medium", "low", "informational")


def _iso(dt) -> str | None:
    return dt.isoformat() if dt else None


def issue_dict(issue: Issue) -> dict:
    return {
        "id": issue.id,
        "scan_id": issue.scan_id,
        "rule_id": issue.rule_id,
        "category": issue.category,
        "severity": issue.severity,
        "title": issue.title,
        "description": issue.description,
        "why": issue.why,
        "evidence": issue.evidence,
        "recommendation": issue.recommendation,
        "technical_explanation": issue.technical_explanation,
        "impact": issue.impact,
        "fix_difficulty": issue.fix_difficulty,
        "page_url": issue.page_url,
        "resolved": issue.resolved,
        "note": issue.note,
        "ai_explanation": issue.ai_explanation,
        "ai_fix": issue.ai_fix,
        "created_at": _iso(issue.created_at),
    }


def page_dict(page: Page) -> dict:
    return {
        "id": page.id,
        "url": page.url,
        "final_url": page.final_url,
        "depth": page.depth,
        "status_code": page.status_code,
        "content_type": page.content_type,
        "response_time_ms": page.response_time_ms,
        "size_bytes": page.size_bytes,
        "title": page.title,
        "meta_description": page.meta_description,
        "canonical": page.canonical,
        "h1": page.h1,
        "words": page.words,
        "fetch_error": page.fetch_error,
    }


def counts(issues: list[Issue]) -> tuple[dict[str, int], dict[str, int]]:
    sev = {s: 0 for s in SEVERITIES}
    cat = {c: 0 for c in CATEGORIES}
    for issue in issues:
        if issue.severity in sev:
            sev[issue.severity] += 1
        if issue.category in cat:
            cat[issue.category] += 1
    return sev, cat


def scan_dict(scan: Scan, issues: list[Issue] | None = None, *, db: Session | None = None) -> dict:
    if issues is None and db is not None:
        issues = list(db.scalars(select(Issue).where(Issue.scan_id == scan.id)).all())
    sev, cat = counts(issues or [])
    return {
        "id": scan.id,
        "url": scan.url,
        "depth": scan.depth,
        "max_pages": scan.max_pages,
        "status": scan.status,
        "created_at": _iso(scan.created_at),
        "started_at": _iso(scan.started_at),
        "finished_at": _iso(scan.finished_at),
        "pages_crawled": scan.pages_crawled,
        "pages_found": scan.pages_found,
        "progress_message": scan.progress_message,
        "overall_score": scan.overall_score,
        "scores": scan.scores,
        "weights": scan.weights,
        "error": scan.error,
        "ai_summary": scan.ai_summary,
        "pagespeed": scan.pagespeed,
        "issue_counts": sev,
        "category_counts": cat,
    }
