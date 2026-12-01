"""Uygulamanın giriş noktası.

Çalıştırma: python -m uvicorn app.main:app --reload
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import db
from app.config import APP_TITLE, STATIC_DIR, TEMPLATES_DIR
from app.routers import api, pages


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Sunucu açılırken tabloları hazırlar, kapanırken serbest bırakır."""
    db.init_db()
    yield


app = FastAPI(title=APP_TITLE, lifespan=lifespan)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATES_DIR)

app.include_router(pages.router)
app.include_router(api.router, prefix="/api")


@app.exception_handler(ValueError)
async def _value_error_handler(request: Request, exc: ValueError) -> HTMLResponse:
    """İş kuralı hatalarını anlaşılır bir sayfaya çevirir."""
    return templates.TemplateResponse(
        request,
        "error.html",
        {"message": str(exc), "status": 400},
        status_code=400,
    )


@app.get("/health", include_in_schema=False)
async def _root_health() -> dict:
    """Kök seviye sağlık kontrolü (izleme araçları /health bekler)."""
    return {"status": "ok"}