"""Report builder tests."""
from __future__ import annotations

from app.reports import build_csv_report, build_html_report, build_json_report, build_pdf_report

SCAN = {
    "id": "abc123def4567890",
    "url": "https://example.com/",
    "status": "completed",
    "created_at": "2026-12-19T10:00:00+00:00",
    "finished_at": "2026-12-19T10:00:05+00:00",
    "overall_score": 76.5,
    "issue_counts": {"critical": 0, "high": 2, "medium": 3, "low": 1, "informational": 0},
    "scores": {
        "overall": {"score": 76.5, "grade": "B", "weights": {"seo": 0.25, "performance": 0.2, "accessibility": 0.2, "security": 0.2, "technical": 0.15}},
        "categories": {
            "seo": {"score": 70.0, "grade": "C"},
            "performance": {"score": 80.0, "grade": "B"},
            "accessibility": {"score": 75.0, "grade": "B"},
            "security": {"score": 82.0, "grade": "B"},
            "technical": {"score": 76.0, "grade": "B"},
        },
    },
    "ai_summary": None,
    "pagespeed": None,
}

ISSUES = [
    {
        "id": "i1", "scan_id": "abc123def4567890", "rule_id": "seo-title-missing", "category": "seo",
        "severity": "high", "title": "Page title is missing", "description": "No title.",
        "why": "Search engines need a title.", "evidence": "<title> not found <script>alert(1)</script>",
        "recommendation": "Add a title.", "technical_explanation": "No <title>.", "impact": "High",
        "fix_difficulty": "Easy", "page_url": "https://example.com/", "resolved": False, "note": "",
        "ai_explanation": None, "ai_fix": "<title>Fix</title>", "created_at": "2026-12-19T10:00:03+00:00",
    },
    {
        "id": "i2", "scan_id": "abc123def4567890", "rule_id": "a11y-img-alt-missing", "category": "accessibility",
        "severity": "medium", "title": "Image has no alt text", "description": "Alt missing.",
        "why": "Screen readers need alt.", "evidence": "/img.png", "recommendation": "Add alt text.",
        "technical_explanation": "<img> without alt.", "impact": "Medium", "fix_difficulty": "Easy",
        "page_url": "https://example.com/", "resolved": True, "note": "Fixed by hand",
        "ai_explanation": None, "ai_fix": None, "created_at": "2026-12-19T10:00:03+00:00",
    },
]

PAGES = [
    {"id": 1, "url": "https://example.com/", "final_url": "https://example.com/", "depth": 0,
     "status_code": 200, "content_type": "text/html", "response_time_ms": 150.0, "size_bytes": 1234,
     "title": "Example", "meta_description": None, "canonical": None, "h1": "Hello", "words": 120, "fetch_error": None},
]


def test_json_report():
    data = build_json_report(SCAN, ISSUES, PAGES)
    assert data["report"]["product"] == "MYRIAD SITEMINT"
    assert data["scan"]["id"] == SCAN["id"]
    assert len(data["issues"]) == 2 and len(data["pages"]) == 1


def test_csv_report():
    csv_text = build_csv_report(SCAN, ISSUES)
    lines = csv_text.strip().splitlines()
    assert lines[0].startswith("scan_id,site_url,category,severity")
    assert len(lines) == 3
    assert "seo-title-missing" in csv_text


def test_html_report_escapes_content():
    html = build_html_report(SCAN, ISSUES, PAGES)
    assert "Website Audit Report" in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "<script>alert(1)</script>" not in html
    assert "Resolved" in html
    assert "Fixed by hand" in html
    assert "Example" in html


def test_pdf_report_is_valid_document():
    pdf = build_pdf_report(SCAN, ISSUES, PAGES)
    assert pdf.startswith(b"%PDF-1.4")
    assert pdf.rstrip().endswith(b"%%EOF")
    assert b"/Type /Catalog" in pdf
    assert b"/BaseFont /Helvetica" in pdf
    assert b"Website Audit Report" in pdf
    assert pdf.count(b"/Type /Page ") >= 1
    assert b"startxref" in pdf
