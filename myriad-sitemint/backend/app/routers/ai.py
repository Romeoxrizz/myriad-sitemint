"""Optional AI assistant endpoints. Keys sent by the browser are used for one request and never stored."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import ai
from ..config import get_settings
from ..db import Issue, Scan, get_db
from ..schemas import AIConfigIn, AIExplainIn, AISummaryIn, AITestIn
from ..serializers import issue_dict, scan_dict

router = APIRouter(prefix="/api/ai", tags=["ai"])


def _config(cfg: AIConfigIn | None) -> ai.AIConfig:
    if cfg is None:
        return ai.resolve_config(get_settings())
    return ai.resolve_config(
        get_settings(), api_base=cfg.api_base, api_key=cfg.api_key, model=cfg.model,
        temperature=cfg.temperature, max_tokens=cfg.max_tokens,
    )


@router.get("/status")
def ai_status() -> dict:
    s = get_settings()
    return {
        "enabled": bool(s.ai_api_key),
        "model": s.ai_model,
        "api_base": s.ai_api_base,
        "note": "AI is optional. Configure it with environment variables or in the browser Settings page (stored only in your browser).",
    }


@router.post("/test")
async def ai_test(payload: AITestIn) -> dict:
    cfg = _config(payload.config)
    try:
        reply = await ai.chat(cfg, "You are a connection test. Reply with the single word OK.", "ping", timeout=20.0)
    except ai.AIError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, "model": cfg.model, "reply": reply[:80]}


@router.post("/explain")
async def ai_explain(payload: AIExplainIn, db: Session = Depends(get_db)) -> dict:
    issue = db.get(Issue, payload.issue_id)
    if issue is None:
        raise HTTPException(status_code=404, detail="Issue not found.")
    cfg = _config(payload.config)
    try:
        text = await ai.explain_issue(cfg, issue_dict(issue))
    except ai.AIError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    issue.ai_explanation = text
    db.commit()
    return {"issue_id": issue.id, "ai_explanation": text, "model": cfg.model, "note": "AI suggestion. Review before you use it."}


@router.post("/fix")
async def ai_fix(payload: AIExplainIn, db: Session = Depends(get_db)) -> dict:
    issue = db.get(Issue, payload.issue_id)
    if issue is None:
        raise HTTPException(status_code=404, detail="Issue not found.")
    cfg = _config(payload.config)
    try:
        text = await ai.fix_issue(cfg, issue_dict(issue))
    except ai.AIError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    issue.ai_fix = text
    db.commit()
    return {"issue_id": issue.id, "ai_fix": text, "model": cfg.model, "note": "AI suggestion. It was not applied to any website."}


@router.post("/summary/{scan_id}")
async def ai_summary(scan_id: str, payload: AISummaryIn, db: Session = Depends(get_db)) -> dict:
    scan = db.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail="Scan not found.")
    issues = list(db.scalars(select(Issue).where(Issue.scan_id == scan.id)).all())
    cfg = _config(payload.config)
    try:
        text = await ai.summarize_scan(cfg, scan_dict(scan, issues), [issue_dict(i) for i in issues])
    except ai.AIError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    scan.ai_summary = text
    db.commit()
    return {"scan_id": scan.id, "ai_summary": text, "model": cfg.model, "note": "AI suggestion. Review before you use it."}
