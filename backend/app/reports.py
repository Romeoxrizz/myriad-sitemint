"""Report builders: JSON, CSV, professional HTML and a dependency-free PDF writer."""
from __future__ import annotations

import csv
import html
import io
import textwrap
from datetime import datetime, timezone
from typing import Any

APP_NAME = "MYRIAD SITEMINT"
APP_TAGLINE = "Every website has a story. Find what's broken. Fix what matters."

CATEGORY_LABELS = {
    "seo": "SEO",
    "performance": "Performance",
    "accessibility": "Accessibility",
    "security": "Security",
    "technical": "Technical",
}
SEVERITY_ORDER = ["critical", "high", "medium", "low", "informational"]
SEVERITY_COLORS = {
    "critical": (0.86, 0.15, 0.15),
    "high": (0.94, 0.35, 0.12),
    "medium": (0.90, 0.65, 0.13),
    "low": (0.23, 0.51, 0.96),
    "informational": (0.45, 0.55, 0.67),
}
SEVERITY_HEX = {
    "critical": "#dc2626",
    "high": "#ea580c",
    "medium": "#d97706",
    "low": "#2563eb",
    "informational": "#64748b",
}


def _grade(score: float | None) -> str:
    if score is None:
        return "—"
    if score >= 95:
        return "A+"
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


def _fmt_date(value: str | None) -> str:
    if not value:
        return "—"
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    except ValueError:
        return value


def build_json_report(scan: dict, issues: list[dict], pages: list[dict]) -> dict:
    return {
        "report": {
            "product": APP_NAME,
            "tagline": APP_TAGLINE,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "source": "Open-source rule-based analysis. Automated accessibility findings are potential issues; security findings are configuration checks, not a penetration test.",
        },
        "scan": scan,
        "issues": issues,
        "pages": pages,
    }


def build_csv_report(scan: dict, issues: list[dict]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "scan_id", "site_url", "category", "severity", "rule_id", "title", "page_url",
        "description", "why", "evidence", "recommendation", "impact", "fix_difficulty",
        "resolved", "note",
    ])
    for i in issues:
        writer.writerow([
            scan["id"], scan["url"], i["category"], i["severity"], i["rule_id"], i["title"],
            i["page_url"], i["description"], i["why"], i["evidence"], i["recommendation"],
            i["impact"], i["fix_difficulty"], "yes" if i["resolved"] else "no", i["note"],
        ])
    return buf.getvalue()


def build_html_report(scan: dict, issues: list[dict], pages: list[dict]) -> str:
    e = html.escape
    scores = scan.get("scores") or {}
    cats = scores.get("categories") or {}
    overall = scan.get("overall_score")
    sev_counts = scan.get("issue_counts") or {}
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    score_cards = []
    for cat in ("seo", "performance", "accessibility", "security", "technical"):
        c = cats.get(cat) or {}
        s = c.get("score", 0)
        score_cards.append(f"""
        <div class="score-card">
          <div class="score-label">{e(CATEGORY_LABELS[cat])}</div>
          <div class="score-value">{s}<span>/100</span></div>
          <div class="bar"><div class="bar-fill" style="width:{max(0, min(100, s))}%"></div></div>
          <div class="grade">Grade {e(str(c.get('grade', '—')))}</div>
        </div>""")

    sev_chips = "".join(
        f'<span class="chip" style="background:{SEVERITY_HEX[s]}">{sev_counts.get(s, 0)} {e(s)}</span>'
        for s in SEVERITY_ORDER
    )

    sections = []
    for cat in ("seo", "performance", "accessibility", "security", "technical"):
        cat_issues = [i for i in issues if i["category"] == cat]
        cat_issues.sort(key=lambda i: (SEVERITY_ORDER.index(i["severity"]) if i["severity"] in SEVERITY_ORDER else 9, i["title"]))
        rows = []
        for i in cat_issues:
            resolved_badge = '<span class="badge-resolved">Resolved</span>' if i.get("resolved") else ""
            ai_fix = f'<div class="block"><h5>Suggested fix (suggestion, not applied)</h5><pre>{e(i["ai_fix"])}</pre></div>' if i.get("ai_fix") else ""
            note = f'<div class="block"><h5>Reviewer note</h5><p>{e(i["note"])}</p></div>' if i.get("note") else ""
            rows.append(f"""
            <article class="issue" id="issue-{e(i['id'])}">
              <div class="issue-head">
                <span class="sev" style="background:{SEVERITY_HEX.get(i['severity'], '#64748b')}">{e(i['severity'].upper())}</span>
                <h4>{e(i['title'])} {resolved_badge}</h4>
              </div>
              <div class="meta">Affected URL: <code>{e(i['page_url'])}</code> · Rule: {e(i['rule_id'])} · Impact: {e(i['impact'])} · Fix difficulty: {e(i['fix_difficulty'])}</div>
              <p>{e(i['description'])}</p>
              <div class="block"><h5>Why it matters</h5><p>{e(i['why'])}</p></div>
              <div class="block"><h5>Evidence</h5><pre>{e(i['evidence'] or '(no extra evidence)')}</pre></div>
              <div class="block"><h5>Recommended fix</h5><p>{e(i['recommendation'])}</p></div>
              {ai_fix}{note}
            </article>""")
        if not rows:
            rows.append('<p class="empty">No issues found in this category.</p>')
        c = cats.get(cat) or {}
        sections.append(f"""
        <section class="category">
          <h3>{e(CATEGORY_LABELS[cat])} <span class="cat-score">{c.get('score', '—')}/100 · Grade {e(str(c.get('grade', '—')))}</span></h3>
          {''.join(rows)}
        </section>""")

    page_rows = "".join(
        f"<tr><td><code>{e(p['url'])}</code></td><td>{p['status_code'] if p['status_code'] is not None else '—'}</td>"
        f"<td>{e(p['title'] or '—')}</td><td>{p['size_bytes']} B</td><td>{p['response_time_ms'] or '—'} ms</td></tr>"
        for p in pages
    ) or '<tr><td colspan="5">No pages were crawled.</td></tr>'

    ai_summary = f'<section class="ai"><h2>AI repair plan (suggestion)</h2><pre>{e(scan["ai_summary"])}</pre></section>' if scan.get("ai_summary") else ""
    psi = scan.get("pagespeed")
    psi_html = ""
    if psi:
        metrics = "".join(
            f"<li>{e(str(m.get('name')))}: {e(str(m.get('value')))} — {e(str(m.get('rating')))}</li>" for m in psi.get("metrics", [])
        )
        psi_html = f'<section class="category"><h3>Measured Core Web Vitals (PageSpeed Insights)</h3><ul>{metrics}</ul></section>'

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Website Audit Report — {e(scan['url'])}</title>
<style>
  :root {{ --ink:#0b1220; --muted:#5b6b82; --line:#e2e8f0; --blue:#2563eb; --bg:#f6f8fb; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family: -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; color:var(--ink); background:var(--bg); line-height:1.55; }}
  .page {{ max-width: 980px; margin: 0 auto; padding: 0 28px 60px; }}
  header.cover {{ background: linear-gradient(135deg,#05070c 0%, #0b1730 60%, #0e2a66 100%); color:#fff; padding:44px 48px; border-radius:0 0 22px 22px; }}
  header.cover .brand {{ font-size:13px; letter-spacing:.28em; text-transform:uppercase; color:#7db4ff; font-weight:700; }}
  header.cover h1 {{ margin:14px 0 6px; font-size:34px; letter-spacing:-.02em; }}
  header.cover .url {{ font-size:15px; color:#cbd9f5; word-break:break-all; }}
  header.cover .meta-line {{ margin-top:18px; font-size:13px; color:#9fb6df; }}
  .hero-grid {{ display:grid; grid-template-columns: 220px 1fr; gap:28px; align-items:center; margin-top:28px; }}
  .big-score {{ background:rgba(255,255,255,.06); border:1px solid rgba(255,255,255,.14); border-radius:18px; padding:22px; text-align:center; }}
  .big-score .num {{ font-size:56px; font-weight:800; color:#fff; line-height:1; }}
  .big-score .num span {{ font-size:18px; color:#9fb6df; font-weight:500; }}
  .big-score .gr {{ margin-top:8px; color:#7db4ff; font-weight:700; letter-spacing:.08em; }}
  .chips {{ display:flex; flex-wrap:wrap; gap:8px; }}
  .chip {{ color:#fff; font-size:12px; font-weight:700; padding:6px 11px; border-radius:999px; letter-spacing:.04em; }}
  .scores {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap:14px; margin:28px 0 6px; }}
  .score-card {{ background:#fff; border:1px solid var(--line); border-radius:14px; padding:16px 18px; }}
  .score-label {{ font-size:12px; text-transform:uppercase; letter-spacing:.1em; color:var(--muted); font-weight:700; }}
  .score-value {{ font-size:28px; font-weight:800; margin-top:4px; }}
  .score-value span {{ font-size:13px; color:var(--muted); font-weight:500; }}
  .bar {{ height:6px; background:#e8eef7; border-radius:99px; margin:8px 0 6px; overflow:hidden; }}
  .bar-fill {{ height:100%; background:linear-gradient(90deg,#2563eb,#38bdf8); border-radius:99px; }}
  .grade {{ font-size:12px; color:var(--muted); }}
  h2 {{ font-size:22px; margin:38px 0 12px; letter-spacing:-.01em; }}
  h3 {{ font-size:18px; margin:26px 0 12px; }}
  .cat-score {{ font-size:13px; color:var(--muted); font-weight:500; margin-left:8px; }}
  .issue {{ background:#fff; border:1px solid var(--line); border-radius:14px; padding:18px 20px; margin:12px 0; }}
  .issue-head {{ display:flex; align-items:center; gap:10px; }}
  .issue h4 {{ margin:0; font-size:16px; }}
  .sev {{ color:#fff; font-size:11px; font-weight:800; padding:3px 8px; border-radius:6px; letter-spacing:.05em; }}
  .badge-resolved {{ font-size:11px; background:#dcfce7; color:#166534; padding:2px 7px; border-radius:99px; margin-left:6px; vertical-align:middle; }}
  .meta {{ font-size:12.5px; color:var(--muted); margin:8px 0 10px; word-break:break-all; }}
  .block {{ margin-top:10px; }}
  .block h5 {{ margin:0 0 4px; font-size:12px; text-transform:uppercase; letter-spacing:.09em; color:var(--muted); }}
  .block p {{ margin:0; }}
  pre {{ background:#0b1220; color:#dbe7ff; padding:12px 14px; border-radius:9px; overflow-x:auto; font-size:12.5px; white-space:pre-wrap; word-break:break-word; margin:0; }}
  code {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size:12.5px; }}
  table {{ width:100%; border-collapse:collapse; background:#fff; border:1px solid var(--line); border-radius:12px; overflow:hidden; font-size:13px; }}
  th, td {{ text-align:left; padding:9px 12px; border-bottom:1px solid var(--line); vertical-align:top; }}
  th {{ background:#eef3fa; font-size:12px; text-transform:uppercase; letter-spacing:.07em; color:var(--muted); }}
  .empty {{ color:var(--muted); }}
  .ai pre {{ margin-top:8px; }}
  footer {{ margin-top:44px; padding-top:18px; border-top:1px solid var(--line); font-size:12px; color:var(--muted); }}
  @media print {{ body {{ background:#fff; }} .page {{ padding:0; max-width:none; }} .issue, .score-card {{ break-inside:avoid; }} header.cover {{ border-radius:0; }} }}
  @media (max-width: 640px) {{ .hero-grid {{ grid-template-columns:1fr; }} header.cover {{ padding:28px 22px; }} }}
</style></head>
<body>
<header class="cover">
  <div class="brand">MYRIAD · SITEMINT</div>
  <h1>Website Audit Report</h1>
  <div class="url">{e(scan['url'])}</div>
  <div class="meta-line">Scan date: {e(_fmt_date(scan.get('finished_at') or scan.get('created_at')))} · Pages analyzed: {len(pages)} · Scan ID: {e(scan['id'])}</div>
  <div class="hero-grid">
    <div class="big-score"><div class="num">{overall if overall is not None else '—'}<span>/100</span></div><div class="gr">GRADE {e(_grade(overall))}</div></div>
    <div>
      <div class="chips">{sev_chips}</div>
      <p style="color:#cbd9f5;font-size:13px;margin-top:14px">Scores use the documented rule-based formula: every finding deducts points by severity from 100 per category, and the overall score is the weighted average. Resolved findings do not deduct points.</p>
    </div>
  </div>
</header>
<main class="page">
  <div class="scores">{''.join(score_cards)}</div>
  <section>
    <h2>Executive summary</h2>
    <p>This report covers {len(pages)} crawled page(s) on {e(scan['url'])} and lists {len(issues)} finding(s). {sev_counts.get('critical', 0)} critical and {sev_counts.get('high', 0)} high severity items need attention first.</p>
    {ai_summary}
  </section>
  <section>
    <h2>Findings</h2>
    {''.join(sections)}
  </section>
  {psi_html}
  <section>
    <h2>Pages analyzed</h2>
    <table><thead><tr><th>URL</th><th>Status</th><th>Title</th><th>Size</th><th>Response</th></tr></thead><tbody>{page_rows}</tbody></table>
  </section>
  <footer>
    Generated {generated} by {APP_NAME} (open source). Automated accessibility findings are potential issues that need manual review. Security findings describe public configuration only and are not a penetration test.
  </footer>
</main>
</body></html>"""


# ── Dependency-free PDF writer ────────────────────────────────────────────────

class _PDF:
    W = 595.28
    H = 841.89
    MARGIN = 42.0

    def __init__(self) -> None:
        self.pages: list[list[str]] = []
        self.ops: list[str] = []
        self.y = self.H - 64.0

    def new_page(self) -> None:
        if self.ops:
            self.pages.append(self.ops)
        self.ops = []
        self.y = self.H - 64.0
        self._header()

    def _header(self) -> None:
        self.rect(0, self.H - 34, self.W, 34, (0.04, 0.07, 0.13))
        self.text(self.MARGIN, self.H - 22, 8.5, "MYRIAD SITEMINT", font="F2", color=(1, 1, 1))
        self.text(self.W - self.MARGIN - 60, self.H - 22, 7.5, "Website Audit Report", color=(0.72, 0.82, 0.96))

    def rect(self, x: float, y: float, w: float, h: float, rgb: tuple[float, float, float]) -> None:
        self.ops.append(f"{rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} rg {x:.2f} {y:.2f} {w:.2f} {h:.2f} re f")

    def text(self, x: float, y: float, size: float, value: str, *, font: str = "F1", color: tuple[float, float, float] = (0.07, 0.1, 0.16)) -> None:
        safe = (value or "").replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        safe = "".join(ch if 32 <= ord(ch) < 127 else "?" for ch in safe)
        self.ops.append(
            f"BT {color[0]:.3f} {color[1]:.3f} {color[2]:.3f} rg /{font} {size:.1f} Tf 1 0 0 1 {x:.2f} {y:.2f} Tm ({safe}) Tj ET"
        )

    def wrap(self, value: str, size: float, width: float, *, bold: bool = False) -> list[str]:
        if not value:
            return [""]
        factor = 0.50 if bold else 0.475
        max_chars = max(10, int(width / (size * factor)))
        lines: list[str] = []
        for paragraph in str(value).split("\n"):
            if not paragraph:
                lines.append("")
                continue
            lines.extend(textwrap.wrap(paragraph, width=max_chars, break_long_words=True, replace_whitespace=False) or [""])
        return lines

    def draw_block(self, value: str, size: float = 9.2, *, bold: bool = False, indent: float = 0.0,
                   color: tuple[float, float, float] = (0.07, 0.1, 0.16), lead: float = 1.32) -> None:
        width = self.W - 2 * self.MARGIN - indent
        lines = self.wrap(value, size, width, bold=bold)
        for line in lines:
            needed = size * lead + 2
            if self.y - needed < 58:
                self.new_page()
            self.y -= needed
            self.text(self.MARGIN + indent, self.y, size, line, font="F2" if bold else "F1", color=color)

    def space(self, amount: float = 8.0) -> None:
        if self.y - amount < 60:
            self.new_page()
        else:
            self.y -= amount

    def finish(self) -> bytes:
        if self.ops:
            self.pages.append(self.ops)
            self.ops = []
        total = len(self.pages)
        page_objs: list[bytes] = []
        for idx, ops in enumerate(self.pages, start=1):
            footer = (
                f"BT 0.45 0.52 0.62 rg /F1 7.5 Tf 1 0 0 1 {self.MARGIN:.2f} 28 Tm "
                f"(Generated by MYRIAD SITEMINT - open source website intelligence) Tj ET\n"
                f"BT 0.45 0.52 0.62 rg /F1 7.5 Tf 1 0 0 1 {self.W - self.MARGIN - 40:.2f} 28 Tm (Page {idx} of {total}) Tj ET"
            )
            stream = "\n".join(ops + [footer]).encode("latin-1", errors="replace")
            page_objs.append(
                b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.2f %.2f] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents %d 0 R >>"
                % (self.W, self.H, 6 + len(page_objs) * 2)
            )
        out = io.BytesIO()
        out.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets: dict[int, int] = {}
        obj_num = 1

        def write_obj(num: int, body: bytes) -> None:
            offsets[num] = out.tell()
            out.write(b"%d 0 obj\n" % num)
            out.write(body)
            out.write(b"\nendobj\n")

        write_obj(1, b"<< /Type /Catalog /Pages 2 0 R >>")
        kids = " ".join(f"{3 + i} 0 R" for i in range(len(self.pages)))
        write_obj(2, f"<< /Type /Pages /Kids [{kids}] /Count {len(self.pages)} >>".encode())
        # Object numbers: pages start at 3, fonts come after pages, content streams after.
        n_pages = len(self.pages)
        f1_num = 3 + n_pages
        f2_num = f1_num + 1
        for i in range(n_pages):
            offsets[3 + i] = out.tell()
            out.write(b"%d 0 obj\n" % (3 + i))
            contents_num = f2_num + 1 + i
            out.write(
                b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.2f %.2f] /Resources << /Font << /F1 %d 0 R /F2 %d 0 R >> >> /Contents %d 0 R >>"
                % (self.W, self.H, f1_num, f2_num, contents_num)
            )
            out.write(b"\nendobj\n")
        write_obj(f1_num, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
        write_obj(f2_num, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")
        for i, ops in enumerate(self.pages):
            footer = (
                f"BT 0.45 0.52 0.62 rg /F1 7.5 Tf 1 0 0 1 {self.MARGIN:.2f} 28 Tm "
                f"(Generated by MYRIAD SITEMINT - open source website intelligence) Tj ET\n"
                f"BT 0.45 0.52 0.62 rg /F1 7.5 Tf 1 0 0 1 {self.W - self.MARGIN - 44:.2f} 28 Tm (Page {i + 1} of {total}) Tj ET"
            )
            stream = "\n".join(ops + [footer]).encode("latin-1", errors="replace")
            body = b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream"
            write_obj(f2_num + 1 + i, body)
        max_num = f2_num + n_pages
        xref_pos = out.tell()
        out.write(b"xref\n0 %d\n" % (max_num + 1))
        out.write(b"0000000000 65535 f \n")
        for num in range(1, max_num + 1):
            out.write(b"%010d 00000 n \n" % offsets.get(num, 0))
        out.write(
            b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (max_num + 1, xref_pos)
        )
        return out.getvalue()


def build_pdf_report(scan: dict, issues: list[dict], pages: list[dict]) -> bytes:
    pdf = _PDF()
    pdf.new_page()
    # Cover block.
    pdf.rect(pdf.MARGIN, pdf.y - 118, pdf.W - 2 * pdf.MARGIN, 118, (0.03, 0.06, 0.12))
    pdf.text(pdf.MARGIN + 18, pdf.y - 26, 8.5, "MYRIAD  /  SITEMINT", font="F2", color=(0.49, 0.71, 1.0))
    pdf.text(pdf.MARGIN + 18, pdf.y - 52, 22, "Website Audit Report", font="F2", color=(1, 1, 1))
    url_lines = pdf.wrap(scan["url"], 9.5, pdf.W - 2 * pdf.MARGIN - 36)
    pdf.text(pdf.MARGIN + 18, pdf.y - 72, 9.5, url_lines[0][:110], color=(0.8, 0.88, 1.0))
    pdf.text(pdf.MARGIN + 18, pdf.y - 90, 8, f"Scan date: {_fmt_date(scan.get('finished_at') or scan.get('created_at'))}   Pages: {len(pages)}   Scan ID: {scan['id']}",
             color=(0.62, 0.73, 0.92))
    overall = scan.get("overall_score")
    pdf.text(pdf.MARGIN + 18, pdf.y - 108, 9, f"Overall score: {overall if overall is not None else '-'} / 100   Grade: {_grade(overall)}",
             font="F2", color=(0.49, 0.71, 1.0))
    pdf.y -= 136

    # Category scores.
    pdf.draw_block("Category scores", 12, bold=True)
    pdf.space(2)
    cats = (scan.get("scores") or {}).get("categories") or {}
    for cat in ("seo", "performance", "accessibility", "security", "technical"):
        c = cats.get(cat) or {}
        score = float(c.get("score", 0) or 0)
        y = pdf.y - 18
        if y < 70:
            pdf.new_page()
            y = pdf.y - 18
        pdf.text(pdf.MARGIN, y, 9, f"{CATEGORY_LABELS[cat]}  (Grade {c.get('grade', '-')})")
        bar_x = pdf.MARGIN + 130
        bar_w = pdf.W - 2 * pdf.MARGIN - 180
        pdf.rect(bar_x, y - 1.5, bar_w, 7, (0.9, 0.93, 0.97))
        pdf.rect(bar_x, y - 1.5, bar_w * max(0.0, min(100.0, score)) / 100.0, 7, (0.15, 0.39, 0.92))
        pdf.text(pdf.MARGIN + 130 + bar_w + 10, y, 9, f"{score:.1f}/100", font="F2")
        pdf.y = y - 12

    pdf.space(8)
    sev = scan.get("issue_counts") or {}
    pdf.draw_block("Findings by severity: " + ", ".join(f"{s} {sev.get(s, 0)}" for s in SEVERITY_ORDER), 9)
    pdf.draw_block(
        "Scoring method: each category starts at 100 and loses points by severity (critical 25, high 12, medium 6, low 2). "
        "The overall score is the weighted average of the five categories. Resolved findings do not deduct points.", 8, color=(0.35, 0.42, 0.52))
    pdf.space(8)

    if scan.get("ai_summary"):
        pdf.draw_block("AI repair plan (suggestion, requires review)", 11, bold=True)
        pdf.draw_block(scan["ai_summary"], 9)
        pdf.space(8)

    # Issues.
    pdf.draw_block("Findings", 15, bold=True)
    pdf.space(2)
    if not issues:
        pdf.draw_block("No issues were found.", 9.5)
    ordered = sorted(issues, key=lambda i: (
        SEVERITY_ORDER.index(i["severity"]) if i["severity"] in SEVERITY_ORDER else 9,
        ("seo", "performance", "accessibility", "security", "technical").index(i["category"]) if i["category"] in CATEGORY_LABELS else 9,
        i["title"],
    ))
    for issue in ordered:
        if pdf.y < 130:
            pdf.new_page()
        sev_name = issue["severity"]
        pdf.rect(pdf.MARGIN, pdf.y - 13, 56, 14, SEVERITY_COLORS.get(sev_name, (0.4, 0.5, 0.6)))
        pdf.text(pdf.MARGIN + 4, pdf.y - 9.5, 7, sev_name.upper(), font="F2", color=(1, 1, 1))
        pdf.text(pdf.MARGIN + 64, pdf.y - 9.5, 10, issue["title"][:90], font="F2")
        pdf.y -= 18
        if issue.get("resolved"):
            pdf.draw_block("[Resolved] " + f"{CATEGORY_LABELS.get(issue['category'], issue['category'])} · {issue['rule_id']} · Impact: {issue['impact']} · Fix difficulty: {issue['fix_difficulty']}", 7.8, color=(0.3, 0.38, 0.48))
        else:
            pdf.draw_block(f"{CATEGORY_LABELS.get(issue['category'], issue['category'])} · {issue['rule_id']} · Impact: {issue['impact']} · Fix difficulty: {issue['fix_difficulty']}", 7.8, color=(0.3, 0.38, 0.48))
        pdf.draw_block(f"URL: {issue['page_url']}", 8.2, color=(0.2, 0.28, 0.4))
        pdf.draw_block(issue["description"], 9)
        if issue.get("evidence"):
            pdf.draw_block("Evidence: " + issue["evidence"][:1200], 8, indent=6, color=(0.22, 0.28, 0.38))
        pdf.draw_block("Why it matters: " + issue["why"], 8.6)
        pdf.draw_block("Fix: " + issue["recommendation"], 8.6)
        if issue.get("ai_fix"):
            pdf.draw_block("AI suggested fix (suggestion, not applied): " + issue["ai_fix"][:1200], 8, indent=6)
        if issue.get("note"):
            pdf.draw_block("Note: " + issue["note"][:600], 8, indent=6)
        pdf.space(4)
        pdf.rect(pdf.MARGIN, pdf.y, pdf.W - 2 * pdf.MARGIN, 0.5, (0.86, 0.9, 0.94))
        pdf.space(8)

    pdf.space(6)
    pdf.draw_block("Pages analyzed", 12, bold=True)
    pdf.space(2)
    for p in pages[:80]:
        status = p["status_code"] if p["status_code"] is not None else "ERR"
        pdf.draw_block(f"[{status}] {p['url']}  ({p['size_bytes']} bytes, {p['response_time_ms'] or 0} ms)", 7.8)
    pdf.space(6)
    pdf.draw_block(
        "Automated accessibility findings are potential issues that need manual review. Security findings describe public configuration only and are not a penetration test.",
        7.8, color=(0.42, 0.48, 0.58))
    return pdf.finish()
