"""Pydantic request/response schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ScanCreate(BaseModel):
    url: str = Field(min_length=3, max_length=2048)
    depth: int = Field(default=2, ge=0, le=5)
    max_pages: int = Field(default=25, ge=1, le=200)
    weights: dict[str, float] | None = None


class ScanOut(BaseModel):
    id: str
    url: str
    depth: int
    max_pages: int
    status: str
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None
    pages_crawled: int = 0
    pages_found: int = 0
    progress_message: str = ""
    overall_score: float | None = None
    scores: dict[str, Any] | None = None
    weights: dict[str, float] | None = None
    error: str | None = None
    ai_summary: str | None = None
    pagespeed: dict[str, Any] | None = None
    issue_counts: dict[str, int] | None = None
    category_counts: dict[str, int] | None = None


class IssueOut(BaseModel):
    id: str
    scan_id: str
    rule_id: str
    category: str
    severity: str
    title: str
    description: str
    why: str
    evidence: str
    recommendation: str
    technical_explanation: str
    impact: str
    fix_difficulty: str
    page_url: str
    resolved: bool
    note: str
    ai_explanation: str | None = None
    ai_fix: str | None = None
    created_at: datetime


class IssueUpdate(BaseModel):
    resolved: bool | None = None
    note: str | None = Field(default=None, max_length=4000)


class PageOut(BaseModel):
    id: int
    url: str
    final_url: str
    depth: int
    status_code: int | None = None
    content_type: str = ""
    response_time_ms: float | None = None
    size_bytes: int = 0
    title: str | None = None
    meta_description: str | None = None
    canonical: str | None = None
    h1: str | None = None
    words: int = 0
    fetch_error: str | None = None


class AIConfigIn(BaseModel):
    api_base: str | None = Field(default=None, max_length=500)
    api_key: str | None = Field(default=None, max_length=500)
    model: str | None = Field(default=None, max_length=200)
    temperature: float | None = Field(default=None, ge=0, le=2)
    max_tokens: int | None = Field(default=None, ge=64, le=4000)


class AIExplainIn(BaseModel):
    issue_id: str
    config: AIConfigIn | None = None


class AISummaryIn(BaseModel):
    config: AIConfigIn | None = None


class AITestIn(BaseModel):
    config: AIConfigIn | None = None
