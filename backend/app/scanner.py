"""Scan orchestration: crawl, analyze, score, persist. Runs as a background asyncio task."""
from __future__ import annotations

import asyncio
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from .analyzers import accessibility, performance, security, seo, technical
from .config import get_settings
from .crawler import crawl
from .db import Issue, Page, Scan, SessionLocal, new_id, utcnow
from .models import SiteContext
from .rules import Finding
from .scoring import compute_scores
from .security import UnsafeURLError

# Active background scans (single-process deployment).
_active: dict[str, asyncio.Task] = {}
_cancel_events: dict[str, asyncio.Event] = {}


def finding_to_dict(f: Finding) -> dict[str, Any]:
    return {
        "id": new_id(),
        "rule_id": f.rule_id,
        "category": f.category,
        "severity": f.severity,
        "title": f.title,
        "description": f.description,
        "why": f.why,
        "evidence": f.evidence,
        "recommendation": f.recommendation,
        "technical_explanation": f.technical_explanation,
        "impact": f.impact,
        "fix_difficulty": f.fix_difficulty,
        "page_url": f.page_url,
        "resolved": False,
        "note": "",
        "ai_fix": f.ai_fix,
    }


def analyze_context(ctx: SiteContext) -> list[Finding]:
    """Run all analyzers on a completed (or partial) SiteContext."""
    findings: list[Finding] = []
    for page in ctx.pages:
        for module in (seo, performance, accessibility, security, technical):
            try:
                findings.extend(module.analyze(page, ctx))
            except Exception as exc:  # A single broken page must not fail the scan.
                ctx.notes.append(f"Analyzer error on {page.url}: {type(exc).__name__}")
    for name, fn in (
        ("seo", seo.site_analyze),
        ("performance", performance.site_analyze),
        ("security", security.site_analyze),
    ):
        try:
            findings.extend(fn(ctx))
        except Exception as exc:
            ctx.notes.append(f"Site analyzer error ({name}): {type(exc).__name__}")
    # Normalize and deduplicate.
    unique: dict[tuple, Finding] = {}
    for f in findings:
        key = (f.rule_id, f.page_url, f.severity, f.evidence[:200])
        if key not in unique:
            unique[key] = f
    return list(unique.values())


def _persist_pages(db: Session, scan_id: str, ctx: SiteContext) -> None:
    for page in ctx.pages:
        db.add(Page(
            scan_id=scan_id,
            url=page.url,
            final_url=page.final_url or page.url,
            depth=page.depth,
            status_code=page.status,
            content_type=(page.content_type or "")[:120],
            response_time_ms=round(page.response_time_ms, 1) if page.response_time_ms else None,
            size_bytes=page.size_bytes or 0,
            title=(page.title or "")[:500] or None,
            meta_description=(page.meta_description or "")[:2000] or None,
            canonical=(page.canonical or "")[:2048] or None,
            h1=(page.h1 or "")[:500] or None,
            words=page.words or 0,
            is_internal=True,
            fetch_error=(page.error or "")[:1000] or None,
        ))
    db.commit()


def _persist_finding(db: Session, scan_id: str, f: Finding, existing: set[tuple]) -> Issue | None:
    key = (f.rule_id, f.page_url, f.severity, f.evidence[:200])
    if key in existing:
        return None
    existing.add(key)
    issue = Issue(
        id=new_id(),
        scan_id=scan_id,
        rule_id=f.rule_id,
        category=f.category,
        severity=f.severity,
        title=f.title,
        description=f.description,
        why=f.why,
        evidence=f.evidence[:6000],
        recommendation=f.recommendation,
        technical_explanation=f.technical_explanation,
        impact=f.impact,
        fix_difficulty=f.fix_difficulty,
        page_url=f.page_url[:2048],
        ai_fix=f.ai_fix,
    )
    db.add(issue)
    return issue


async def execute_scan(scan_id: str) -> None:
    settings = get_settings()
    cancel_event = _cancel_events[scan_id]

    with SessionLocal() as db:
        scan = db.get(Scan, scan_id)
        if scan is None:
            return
        scan.status = "running"
        scan.started_at = utcnow()
        scan.progress_message = "Starting scan"
        db.commit()
        url, depth, max_pages = scan.url, scan.depth, scan.max_pages
        weights = scan.weights or settings.default_weights()

    last_update = {"t": 0.0}

    async def on_progress(message: str, crawled: int, found: int) -> None:
        # Throttle DB writes lightly while keeping progress smooth.
        loop = asyncio.get_running_loop()
        now = loop.time()
        if now - last_update["t"] < 0.15:
            return
        last_update["t"] = now
        with SessionLocal() as db:
            s = db.get(Scan, scan_id)
            if s is not None:
                s.progress_message = message[:255]
                s.pages_crawled = crawled
                s.pages_found = min(found, max_pages) if found else 0
                db.commit()

    try:
        ctx = await crawl(
            url,
            max_depth=depth,
            max_pages=max_pages,
            settings=settings,
            on_progress=on_progress,
            cancel_event=cancel_event,
        )

        with SessionLocal() as db:
            scan = db.get(Scan, scan_id)
            if scan is None:
                return
            scan.pages_crawled = len([p for p in ctx.pages if p.status is not None or p.error])
            scan.pages_found = len(ctx.pages)
            scan.progress_message = "Saving pages"
            scan.pagespeed = ctx.pagespeed
            db.commit()
            _persist_pages(db, scan_id, ctx)

            existing: set[tuple] = set()
            all_findings: list[Finding] = []

            # Progressively analyze and save page findings so issues appear live.
            total_pages = max(1, len(ctx.pages))
            for idx, page in enumerate(ctx.pages, start=1):
                if cancel_event.is_set():
                    break
                page_findings: list[Finding] = []
                for module in (seo, performance, accessibility, security, technical):
                    try:
                        page_findings.extend(module.analyze(page, ctx))
                    except Exception as exc:
                        ctx.notes.append(f"Analyzer error on {page.url}: {type(exc).__name__}")
                for f in page_findings:
                    _persist_finding(db, scan_id, f, existing)
                all_findings.extend(page_findings)
                scan = db.get(Scan, scan_id)
                if scan is not None:
                    scan.progress_message = f"Analyzing page {idx} of {total_pages}"
                db.commit()
                await asyncio.sleep(0)

            # Site-level findings.
            site_findings: list[Finding] = []
            for name, fn in (("seo", seo.site_analyze), ("performance", performance.site_analyze),
                             ("security", security.site_analyze)):
                try:
                    site_findings.extend(fn(ctx))
                except Exception as exc:
                    ctx.notes.append(f"Site analyzer error ({name}): {type(exc).__name__}")
            for f in site_findings:
                _persist_finding(db, scan_id, f, existing)
            all_findings.extend(site_findings)
            db.commit()

            issue_dicts = [
                {"rule_id": f.rule_id, "category": f.category, "severity": f.severity, "resolved": False}
                for f in all_findings
            ]
            scores = compute_scores(issue_dicts, weights)
            scan = db.get(Scan, scan_id)
            if scan is None:
                return
            scan.scores = scores
            scan.overall_score = scores["overall"]["score"]
            scan.finished_at = utcnow()
            if cancel_event.is_set():
                scan.status = "cancelled"
                scan.progress_message = "Scan cancelled. Partial results are shown."
            else:
                scan.status = "completed"
                scan.progress_message = "Scan completed"
            if ctx.notes:
                scan.error = None
            db.commit()
    except asyncio.CancelledError:
        with SessionLocal() as db:
            scan = db.get(Scan, scan_id)
            if scan is not None and scan.status == "running":
                scan.status = "cancelled"
                scan.progress_message = "Scan cancelled."
                scan.finished_at = utcnow()
                db.commit()
    except UnsafeURLError as exc:
        _fail(scan_id, f"Blocked URL: {exc}")
    except Exception as exc:  # pragma: no cover - defensive
        _fail(scan_id, f"Scan failed: {type(exc).__name__}: {str(exc)[:300]}")
    finally:
        _active.pop(scan_id, None)
        _cancel_events.pop(scan_id, None)


def _fail(scan_id: str, message: str) -> None:
    with SessionLocal() as db:
        scan = db.get(Scan, scan_id)
        if scan is not None:
            scan.status = "failed"
            scan.error = message[:500]
            scan.progress_message = "Scan failed"
            scan.finished_at = utcnow()
            db.commit()


def start_scan_task(scan_id: str) -> None:
    _cancel_events[scan_id] = asyncio.Event()
    task = asyncio.create_task(execute_scan(scan_id), name=f"scan-{scan_id}")
    _active[scan_id] = task


async def cancel_scan(scan_id: str) -> bool:
    event = _cancel_events.get(scan_id)
    task = _active.get(scan_id)
    if event is None or task is None:
        return False
    event.set()
    task.cancel()
    return True


def is_active(scan_id: str) -> bool:
    task = _active.get(scan_id)
    return task is not None and not task.done()


def recover_stale_scans() -> None:
    """Mark scans left in running/queued state by a previous process as failed."""
    with SessionLocal() as db:
        rows = db.scalars(select(Scan).where(Scan.status.in_(["running", "queued"]))).all()
        for scan in rows:
            scan.status = "failed"
            scan.error = "The server restarted before this scan finished."
            scan.progress_message = "Scan interrupted"
            scan.finished_at = utcnow()
        if rows:
            db.commit()
