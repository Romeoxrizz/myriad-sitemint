"""Report download endpoints (JSON, CSV, HTML, PDF)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import Issue, Page, Scan, get_db
from ..reports import build_csv_report, build_html_report, build_json_report, build_pdf_report
from ..serializers import issue_dict, page_dict, scan_dict

router = APIRouter(prefix="/api/scans", tags=["reports"])


def _load(db: Session, scan_id: str) -> tuple[dict, list[dict], list[dict]]:
    scan = db.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail="Scan not found.")
    issues = list(db.scalars(select(Issue).where(Issue.scan_id == scan.id)).all())
    pages = list(db.scalars(select(Page).where(Page.scan_id == scan.id).order_by(Page.id)).all())
    order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "informational": 4}
    issues.sort(key=lambda i: (order.get(i.severity, 9), i.category, i.title))
    return scan_dict(scan, issues), [issue_dict(i) for i in issues], [page_dict(p) for p in pages]


@router.get("/{scan_id}/report/{fmt}")
def get_report(scan_id: str, fmt: str, db: Session = Depends(get_db)) -> Response:
    scan, issues, pages = _load(db, scan_id)
    fmt = fmt.lower()
    base = f"sitemint-report-{scan_id[:8]}"
    if fmt == "json":
        return Response(
            content=__import__("json").dumps(build_json_report(scan, issues, pages), indent=2, default=str),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{base}.json"'},
        )
    if fmt == "csv":
        return Response(
            content=build_csv_report(scan, issues),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{base}.csv"'},
        )
    if fmt == "html":
        return Response(
            content=build_html_report(scan, issues, pages),
            media_type="text/html; charset=utf-8",
            headers={"Content-Disposition": f'inline; filename="{base}.html"'},
        )
    if fmt == "pdf":
        return Response(
            content=build_pdf_report(scan, issues, pages),
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{base}.pdf"'},
        )
    raise HTTPException(status_code=404, detail="Unknown report format. Use json, csv, html or pdf.")
