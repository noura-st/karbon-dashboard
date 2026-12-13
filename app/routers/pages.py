"""HTML sayfalarını döndüren router (arayüz katmanı)."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.templating import Jinja2Templates

from app import db
from app.config import APP_TITLE, STATIC_DIR, TEMPLATES_DIR
from app.services import charts, footprint
from app.services.calculations import get_factors

router = APIRouter()
templates = Jinja2Templates(directory=TEMPLATES_DIR)


@router.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Ana sayfa: tüketim formu ve sayfanın kendi karbon ölçümü."""
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "title": APP_TITLE,
            "categories": list(get_factors().values()),
            "footprint": footprint.report(),
        },
    )


@router.get("/gecmis", response_class=HTMLResponse)
async def history(request: Request):
    """Geçmiş kayıtlar ve zaman içindeki trend."""
    entries = db.list_entries()
    trend = charts.trend(entries) if len(entries) >= 2 else ""
    return templates.TemplateResponse(
        request,
        "history.html",
        {"title": "Geçmiş", "entries": entries, "trend": trend},
    )


@router.get("/sw.js", include_in_schema=False)
def service_worker() -> FileResponse:
    """Service worker'ı kök adresten sunar.

    `/static/` altından sunulsaydı tarayıcı yalnızca o dizini yönetmesine izin
    verirdi; `Service-Worker-Allowed: /` başlığı ile tüm siteyi kapsar.
    """
    return FileResponse(
        STATIC_DIR / "sw.js",
        media_type="application/javascript",
        headers={"Service-Worker-Allowed": "/"},
    )