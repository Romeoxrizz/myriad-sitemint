"""MYRIAD SITEMINT API application."""
from __future__ import annotations

import logging
import os
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import get_settings
from .db import init_db
from .routers import ai as ai_router
from .routers import meta as meta_router
from .routers import reports as reports_router
from .routers import scans as scans_router
from .scanner import recover_stale_scans

logger = logging.getLogger("sitemint")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

RATE_WINDOWS: dict[str, deque[float]] = defaultdict(deque)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    recover_stale_scans()
    yield


app = FastAPI(
    title="MYRIAD SITEMINT API",
    description="Open-source website intelligence, auditing and repair platform.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@app.middleware("http")
async def security_and_rate_limit(request: Request, call_next):
    cfg = get_settings()
    path = request.url.path

    if request.method != "OPTIONS" and path.startswith("/api/") and cfg.rate_limit_per_minute > 0:
        ip = _client_ip(request)
        now = time.monotonic()
        is_scan_create = request.method == "POST" and path.rstrip("/") == "/api/scans"
        limit = cfg.scan_rate_limit_per_minute if is_scan_create else cfg.rate_limit_per_minute
        key = f"{ip}:scan" if is_scan_create else f"{ip}:all"
        window = RATE_WINDOWS[key]
        while window and now - window[0] > 60.0:
            window.popleft()
        if len(window) >= limit:
            retry = max(1, int(61 - (now - window[0])))
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please wait and try again."},
                headers={"Retry-After": str(retry)},
            )
        window.append(now)

    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if path.startswith("/api/") and "/report/" not in path:
        response.headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
        response.headers.setdefault("Cache-Control", "no-store")
    return response


@app.exception_handler(Exception)
async def unhandled_exception(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error."})


app.include_router(meta_router.router)
app.include_router(scans_router.router)
app.include_router(reports_router.router)
app.include_router(ai_router.router)


# Optional single-container deployment: serve the built frontend (SPA) when it exists.
_DEFAULT_STATIC = Path(__file__).resolve().parents[2] / "frontend" / "dist"
STATIC_DIR = Path(os.environ.get("SITEMINT_STATIC_DIR", str(_DEFAULT_STATIC))).resolve()
INDEX_FILE = STATIC_DIR / "index.html"

if STATIC_DIR.is_dir() and (STATIC_DIR / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=STATIC_DIR / "assets"), name="assets")


@app.get("/")
def root():
    if INDEX_FILE.is_file():
        return FileResponse(INDEX_FILE)
    return {"name": "MYRIAD SITEMINT", "status": "ok", "version": "1.0.0", "docs": "/api/docs"}


@app.get("/{full_path:path}", include_in_schema=False)
def spa_fallback(full_path: str):
    if full_path.startswith("api/") or not INDEX_FILE.is_file():
        raise HTTPException(status_code=404, detail="Not found.")
    candidate = (STATIC_DIR / full_path).resolve()
    if full_path and candidate.is_file() and str(candidate).startswith(str(STATIC_DIR)):
        return FileResponse(candidate)
    return FileResponse(INDEX_FILE)
