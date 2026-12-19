"""Scan lifecycle, issues, pages and comparison endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import Issue, Page, Scan, get_db, utcnow
from ..scanner import cancel_scan, is_active, start_scan_task
from ..schemas import IssueOut, IssueUpdate, PageOut, ScanCreate, ScanOut
from ..scoring import compute_scores, normalize_weights
from ..security import UnsafeURLError, validate_public_url
from ..serializers import CATEGORIES, issue_dict, page_dict, scan_dict

router = APIRouter(prefix="/api/scans", tags=["scans"])


def _scan_or_404(db: Session, scan_id: str) -> Scan:
    scan = db.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail="Scan not found.")
    return scan


def _recompute(db: Session, scan: Scan) -> None:
    issues = list(db.scalars(select(Issue).where(Issue.scan_id == scan.id)).all())
    scores = compute_scores(issues, scan.weights)
    scan.scores = scores
    scan.overall_score = scores["overall"]["score"]


@router.post("", response_model=ScanOut, status_code=201)
async def create_scan(payload: ScanCreate, db: Session = Depends(get_db)) -> dict:
    settings = get_settings()
    try:
        target = await validate_public_url(payload.url, allow_http=True)
    except UnsafeURLError as exc:
        raise HTTPException(status_code=400, detail=f"This URL cannot be scanned: {exc}") from exc

    depth = max(0, min(payload.depth, settings.max_depth_cap))
    max_pages = max(1, min(payload.max_pages, settings.max_pages_cap))
    weights = normalize_weights(payload.weights) if payload.weights else settings.default_weights()

    scan = Scan(
        url=target.url,
        depth=depth,
        max_pages=max_pages,
        status="queued",
        weights=weights,
        progress_message="Queued",
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)
    start_scan_task(scan.id)
    return scan_dict(scan, [])


@router.get("", response_model=list[ScanOut])
def list_scans(
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[dict]:
    scans = list(db.scalars(select(Scan).order_by(Scan.created_at.desc()).limit(limit).offset(offset)).all())
    out = []
    for scan in scans:
        issues = list(db.scalars(select(Issue).where(Issue.scan_id == scan.id)).all())
        out.append(scan_dict(scan, issues))
    return out


@router.get("/{scan_id}", response_model=ScanOut)
def get_scan(scan_id: str, db: Session = Depends(get_db)) -> dict:
    scan = _scan_or_404(db, scan_id)
    issues = list(db.scalars(select(Issue).where(Issue.scan_id == scan.id)).all())
    data = scan_dict(scan, issues)
    data["notes"] = []  # Scan notes are stored in error/notes only when relevant.
    return data


@router.delete("/{scan_id}", status_code=204)
async def delete_scan(scan_id: str, db: Session = Depends(get_db)) -> None:
    scan = _scan_or_404(db, scan_id)
    if is_active(scan_id):
        await cancel_scan(scan_id)
    db.delete(scan)
    db.commit()


@router.post("/{scan_id}/cancel", response_model=ScanOut)
async def cancel(scan_id: str, db: Session = Depends(get_db)) -> dict:
    scan = _scan_or_404(db, scan_id)
    if scan.status not in ("queued", "running"):
        return scan_dict(scan, list(db.scalars(select(Issue).where(Issue.scan_id == scan.id)).all()))
    cancelled = await cancel_scan(scan_id)
    db.refresh(scan)
    if not cancelled and scan.status in ("queued", "running"):
        scan.status = "cancelled"
        scan.progress_message = "Scan cancelled."
        scan.finished_at = utcnow()
        db.commit()
    return scan_dict(scan, list(db.scalars(select(Issue).where(Issue.scan_id == scan.id)).all()))


@router.post("/{scan_id}/rerun", response_model=ScanOut, status_code=201)
async def rerun(scan_id: str, db: Session = Depends(get_db)) -> dict:
    old = _scan_or_404(db, scan_id)
    new = Scan(
        url=old.url,
        depth=old.depth,
        max_pages=old.max_pages,
        status="queued",
        weights=old.weights,
        progress_message="Queued",
    )
    db.add(new)
    db.commit()
    db.refresh(new)
    start_scan_task(new.id)
    return scan_dict(new, [])


@router.get("/{scan_id}/issues", response_model=list[IssueOut])
def list_issues(
    scan_id: str,
    category: str | None = Query(default=None),
    severity: str | None = Query(default=None),
    resolved: bool | None = Query(default=None),
    q: str | None = Query(default=None),
    limit: int = Query(default=500, ge=1, le=2000),
    db: Session = Depends(get_db),
) -> list[dict]:
    _scan_or_404(db, scan_id)
    if category and category not in CATEGORIES:
        raise HTTPException(status_code=400, detail="Unknown category.")
    stmt = select(Issue).where(Issue.scan_id == scan_id)
    if category:
        stmt = stmt.where(Issue.category == category)
    if severity:
        stmt = stmt.where(Issue.severity == severity)
    if resolved is not None:
        stmt = stmt.where(Issue.resolved == resolved)
    order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "informational": 4}
    issues = list(db.scalars(stmt.limit(limit)).all())
    if q:
        needle = q.lower()
        issues = [i for i in issues if needle in i.title.lower() or needle in i.rule_id.lower() or needle in i.page_url.lower()]
    issues.sort(key=lambda i: (order.get(i.severity, 9), i.category, i.title))
    return [issue_dict(i) for i in issues]


@router.get("/{scan_id}/issues/{issue_id}", response_model=IssueOut)
def get_issue(scan_id: str, issue_id: str, db: Session = Depends(get_db)) -> dict:
    issue = db.get(Issue, issue_id)
    if issue is None or issue.scan_id != scan_id:
        raise HTTPException(status_code=404, detail="Issue not found.")
    return issue_dict(issue)


@router.patch("/{scan_id}/issues/{issue_id}", response_model=IssueOut)
def update_issue(scan_id: str, issue_id: str, payload: IssueUpdate, db: Session = Depends(get_db)) -> dict:
    scan = _scan_or_404(db, scan_id)
    issue = db.get(Issue, issue_id)
    if issue is None or issue.scan_id != scan_id:
        raise HTTPException(status_code=404, detail="Issue not found.")
    if payload.resolved is not None:
        issue.resolved = payload.resolved
    if payload.note is not None:
        issue.note = payload.note
    db.commit()
    db.refresh(issue)
    _recompute(db, scan)
    db.commit()
    return issue_dict(issue)


@router.get("/{scan_id}/pages", response_model=list[PageOut])
def list_pages(scan_id: str, db: Session = Depends(get_db)) -> list[dict]:
    _scan_or_404(db, scan_id)
    pages = list(db.scalars(select(Page).where(Page.scan_id == scan_id).order_by(Page.id)).all())
    return [page_dict(p) for p in pages]


@router.get("/{scan_id}/compare")
def compare_scans(scan_id: str, to: str = Query(..., description="Other scan id to compare against"), db: Session = Depends(get_db)) -> dict:
    base = _scan_or_404(db, scan_id)
    other = _scan_or_404(db, to)
    base_issues = list(db.scalars(select(Issue).where(Issue.scan_id == base.id)).all())
    other_issues = list(db.scalars(select(Issue).where(Issue.scan_id == other.id)).all())

    def key(issue: Issue) -> tuple[str, str]:
        return (issue.rule_id, issue.page_url)

    base_map = {key(i): i for i in base_issues}
    other_map = {key(i): i for i in other_issues}
    new_issues = [issue_dict(i) for k, i in other_map.items() if k not in base_map]
    fixed_issues = [issue_dict(i) for k, i in base_map.items() if k not in other_map and not i.resolved]
    base_scores = (base.scores or {}).get("categories") or {}
    other_scores = (other.scores or {}).get("categories") or {}
    deltas = {
        "overall": round((other.overall_score or 0) - (base.overall_score or 0), 1),
        "categories": {
            c: round(float((other_scores.get(c) or {}).get("score", 0)) - float((base_scores.get(c) or {}).get("score", 0)), 1)
            for c in CATEGORIES
        },
    }
    return {
        "base": scan_dict(base, base_issues),
        "compare": scan_dict(other, other_issues),
        "deltas": deltas,
        "new_issues": sorted(new_issues, key=lambda i: i["severity"]),
        "fixed_issues": sorted(fixed_issues, key=lambda i: i["severity"]),
        "still_open": len([k for k in other_map if k in base_map]),
        "resolved_in_base": len([i for i in base_issues if i.resolved]),
    }
