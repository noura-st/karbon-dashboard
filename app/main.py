"""Uygulamanın giriş noktası.

Çalıştırma: python -m uvicorn app.main:app --reload
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.openapi.docs import get_swagger_ui_html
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


# docs_url=None: FastAPI'nin kendi /docs sayfasını kapatıyoruz;
# aşağıdaki api_docs fonksiyonu aynı içeriği kendi tasarımımızla sunuyor.
app = FastAPI(title=APP_TITLE, lifespan=lifespan, docs_url=None)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATES_DIR)

app.include_router(pages.router)
app.include_router(api.router, prefix="/api")


# Swagger arayüzünün varsayılan renkleri uygulama paletiyle çelişir.
# Aşağıdaki stiller onu kahve/krem tema ile uyumlu hâle getirir.
SWAGGER_CSS = """
<style>
.swagger-ui { background: #f4ece3; font-family: inherit; }
.swagger-ui .topbar { background: #fffaf5; border-bottom: 1px solid #e8d9cc; }
.swagger-ui .info .title { color: #3a2418; }
.swagger-ui .scheme-container {
    background: #fffaf5; box-shadow: none; border: 1px solid #e8d9cc;
    border-radius: 5px;
}
.swagger-ui .opblock { border-radius: 5px; border-color: #e0cdb9; }
.swagger-ui .opblock .opblock-summary { border-bottom: 1px solid #e8d9cc; }
.swagger-ui .opblock.opblock-get { background: #fffaf5; border-color: #e0cdb9; }
.swagger-ui .opblock.opblock-post { background: #f2d9d2; border-color: #e0cdb9; }
.swagger-ui .opblock .opblock-summary-method {
    background: #7b4b2a !important; color: #fffaf5 !important; border-radius: 4px;
}
.swagger-ui .opblock.opblock-post .opblock-summary-method { background: #5f3a1e !important; }
.swagger-ui .opblock-summary-path, .swagger-ui .opblock-summary-description { color: #3a2418; }
.swagger-ui .tab li, .swagger-ui .opblock-tag { color: #3a2418; }
.swagger-ui .btn { border-radius: 4px; border-color: #7b4b2a; color: #7b4b2a; }
.swagger-ui .btn.execute { background-color: #7b4b2a; color: #fffaf5; }
.swagger-ui input, .swagger-ui select, .swagger-ui textarea {
    border-radius: 4px; border-color: #e0cdb9; background: #fffaf5;
}
.swagger-ui .model-box { background: #fffaf5; border-color: #e0cdb9; border-radius: 5px; }
.swagger-ui section.models { border-color: #e0cdb9; }
</style>"""


@app.exception_handler(ValueError)
async def _value_error_handler(request: Request, exc: ValueError) -> HTMLResponse:
    """İş kuralı hatalarını anlaşılır bir sayfaya çevirir."""
    return templates.TemplateResponse(
        request,
        "error.html",
        {"message": str(exc), "status": 400},
        status_code=400,
    )


@app.get("/docs", include_in_schema=False)
async def api_docs() -> HTMLResponse:
    """Swagger arayüzünü kendi navigasyonumuz ve tasarımımızla sunar.

    FastAPI varsayılan /docs sayfası çıplak gelir: üstte menü yoktur ve
    renkleri uygulama paletiyle çelişir. Burada aynı içeriği alıp kendi
    başlığımızı ve tema stillerimizi ekliyoruz.
    """
    resp = get_swagger_ui_html(
        openapi_url="/openapi.json",
        title=f"{APP_TITLE} · API",
    )
    html = resp.body.decode()
    nav = (
        '<div class="layout">'
        '<aside class="sidebar">'
        '<div class="mark">K</div>'
        "<h1>Karbon Ayak İzi</h1>"
        "<nav>"
        '<a href="/">Yeni kayıt</a>'
        '<a href="/gecmis">Geçmiş</a>'
        '<a href="/docs">API</a>'
        "</nav>"
        '<p class="foot">Tahmin + kaynak + aralık<br>Açıklanabilir karbon hesabı</p>'
        "</aside>"
        '<main class="content" style="max-width:1100px">'
    )
    nav_close = "</main></div>"
    html = html.replace("<body>", "<body>" + nav)
    html = html.replace("</body>", nav_close + "</body>")
    html = html.replace(
        "</head>",
        '<link rel="stylesheet" href="/static/style.css?v=2">' + SWAGGER_CSS + "</head>",
    )
    return HTMLResponse(html)


@app.get("/health", include_in_schema=False)
async def _root_health() -> dict:
    """Kök seviye sağlık kontrolü (izleme araçları /health bekler)."""
    return {"status": "ok"}
