"""End-to-end API tests with a mocked crawl."""
from __future__ import annotations

import time

import pytest

from app import scanner
from app.fetcher import FetchResult
from app.models import SiteContext
from app.parser import parse_html

HTML = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Test page title that is long enough</title>
<link rel="canonical" href="https://93.184.216.34/"><link rel="icon" href="/favicon.ico"></head>
<body><main><h1>Hello</h1><img src="/x.png"><a href="/">Home</a><a href="/gone">Gone</a></main></body></html>"""


def fake_ctx(url: str) -> SiteContext:
    res = FetchResult(url=url, final_url=url, status=200, headers={"content-type": "text/html; charset=utf-8", "server": "test/1.0"},
                      text=HTML, elapsed_ms=150.0, size_bytes=len(HTML), content=HTML.encode(), redirect_chain=[url],
                      content_type="text/html; charset=utf-8")
    page = parse_html(res, start_url=url, depth=0)
    page.favicon_ok = True
    page.link_checks = []
    ctx = SiteContext(start_url=url, site_host="93.184.216.34", depth_limit=1, max_pages=5)
    ctx.pages = [page]
    ctx.robots_status = 404
    ctx.sitemap_found = False
    ctx.https_available = True
    ctx.http_redirects_to_https = True
    return ctx


@pytest.fixture()
def fake_crawl(monkeypatch):
    calls = []

    async def _crawl(url, *, max_depth, max_pages, settings, on_progress=None, cancel_event=None):
        calls.append({"url": url, "depth": max_depth, "max_pages": max_pages})
        return fake_ctx(url)

    monkeypatch.setattr(scanner, "crawl", _crawl)
    return calls


def wait_done(client, scan_id: str, timeout: float = 5.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        data = client.get(f"/api/scans/{scan_id}").json()
        if data["status"] in ("completed", "failed", "cancelled"):
            return data
        time.sleep(0.03)
    raise AssertionError("scan did not finish in time")


def test_ssrf_url_is_rejected(client):
    for url in ["http://127.0.0.1/", "http://localhost/", "http://169.254.169.254/", "file:///etc/passwd"]:
        r = client.post("/api/scans", json={"url": url})
        assert r.status_code == 400, r.text
        assert "cannot be scanned" in r.json()["detail"]


def test_meta_and_rules(client):
    meta = client.get("/api/meta").json()
    assert meta["name"] == "MYRIAD SITEMINT"
    assert meta["rule_count"] >= 60
    assert meta["scoring"]["repeat_factor"] == 0.35
    rules = client.get("/api/rules").json()
    assert len(rules) == meta["rule_count"]
    assert any(r["id"] == "sec-hsts-missing" for r in rules)


def test_full_scan_flow(client, fake_crawl):
    created = client.post("/api/scans", json={"url": "https://93.184.216.34/", "depth": 1, "max_pages": 5})
    assert created.status_code == 201, created.text
    scan_id = created.json()["id"]
    assert fake_crawl and fake_crawl[0]["url"] == "https://93.184.216.34/"

    scan = wait_done(client, scan_id)
    assert scan["status"] == "completed", scan
    assert scan["overall_score"] is not None and 0 <= scan["overall_score"] <= 100
    assert scan["scores"]["overall"]["weights"]
    assert sum(scan["issue_counts"].values()) > 0
    assert scan["pages_crawled"] == 1

    # Issues appear, sorted by severity, filterable by category.
    issues = client.get(f"/api/scans/{scan_id}/issues").json()
    assert len(issues) > 0
    sev_rank = {"critical": 0, "high": 1, "medium": 2, "low": 3, "informational": 4}
    assert [sev_rank[i["severity"]] for i in issues] == sorted(sev_rank[i["severity"]] for i in issues)
    a11y = client.get(f"/api/scans/{scan_id}/issues", params={"category": "accessibility"}).json()
    assert all(i["category"] == "accessibility" for i in a11y)
    assert any(i["rule_id"] == "a11y-img-alt-missing" for i in a11y)
    assert all(i["evidence"] for i in issues if i["rule_id"] != "seo-canonical-missing")

    # Detail + update resolved/note recomputes the score.
    issue = next(i for i in issues if i["severity"] == "high" and not i["resolved"])
    before = scan["overall_score"]
    updated = client.patch(f"/api/scans/{scan_id}/issues/{issue['id']}", json={"resolved": True, "note": "Handled in template"})
    assert updated.status_code == 200
    assert updated.json()["resolved"] is True and updated.json()["note"] == "Handled in template"
    after = client.get(f"/api/scans/{scan_id}").json()["overall_score"]
    assert after >= before
    detail = client.get(f"/api/scans/{scan_id}/issues/{issue['id']}").json()
    assert detail["id"] == issue["id"]

    # Pages.
    pages = client.get(f"/api/scans/{scan_id}/pages").json()
    assert len(pages) == 1 and pages[0]["status_code"] == 200

    # Reports.
    pdf = client.get(f"/api/scans/{scan_id}/report/pdf")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF-1.4")
    assert pdf.headers["content-type"].startswith("application/pdf")
    html_report = client.get(f"/api/scans/{scan_id}/report/html")
    assert html_report.status_code == 200 and "Website Audit Report" in html_report.text
    csv_report = client.get(f"/api/scans/{scan_id}/report/csv")
    assert csv_report.status_code == 200 and csv_report.text.startswith("scan_id,site_url,category")
    json_report = client.get(f"/api/scans/{scan_id}/report/json").json()
    assert json_report["scan"]["id"] == scan_id and len(json_report["issues"]) == len(issues)
    assert client.get(f"/api/scans/{scan_id}/report/xml").status_code == 404

    # History.
    history = client.get("/api/scans").json()
    assert any(s["id"] == scan_id for s in history)

    # Rerun and compare.
    rerun = client.post(f"/api/scans/{scan_id}/rerun")
    assert rerun.status_code == 201
    new_id = rerun.json()["id"]
    wait_done(client, new_id)
    comparison = client.get(f"/api/scans/{scan_id}/compare", params={"to": new_id}).json()
    assert comparison["base"]["id"] == scan_id and comparison["compare"]["id"] == new_id
    assert comparison["deltas"]["overall"] == round(
        comparison["compare"]["overall_score"] - comparison["base"]["overall_score"], 1
    )
    assert "new_issues" in comparison and "fixed_issues" in comparison

    # Delete.
    assert client.delete(f"/api/scans/{new_id}").status_code == 204
    assert client.get(f"/api/scans/{new_id}").status_code == 404


def test_ai_endpoints_without_key(client, fake_crawl):
    status = client.get("/api/ai/status").json()
    assert status["enabled"] is False
    created = client.post("/api/scans", json={"url": "https://93.184.216.34/"})
    scan_id = created.json()["id"]
    wait_done(client, scan_id)
    issue = client.get(f"/api/scans/{scan_id}/issues").json()[0]
    r = client.post("/api/ai/explain", json={"issue_id": issue["id"]})
    assert r.status_code == 400 and "AI is not configured" in r.json()["detail"]
    r = client.post("/api/ai/fix", json={"issue_id": issue["id"]})
    assert r.status_code == 400
    r = client.post(f"/api/ai/summary/{scan_id}", json={})
    assert r.status_code == 400


def test_issue_update_validation(client, fake_crawl):
    created = client.post("/api/scans", json={"url": "https://93.184.216.34/"})
    scan_id = created.json()["id"]
    wait_done(client, scan_id)
    assert client.get(f"/api/scans/{scan_id}/issues/nope").status_code == 404
    assert client.get(f"/api/scans/{scan_id}/issues", params={"category": "nope"}).status_code == 400
    assert client.get("/api/scans/doesnotexist").status_code == 404
    assert client.patch(f"/api/scans/{scan_id}/issues/nope", json={"resolved": True}).status_code == 404


def test_scan_failure_is_reported(client, monkeypatch):
    async def boom(url, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(scanner, "crawl", boom)
    created = client.post("/api/scans", json={"url": "https://93.184.216.34/"})
    scan_id = created.json()["id"]
    data = wait_done(client, scan_id)
    assert data["status"] == "failed"
    assert "Scan failed" in data["error"]
