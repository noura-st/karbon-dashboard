"""JSON API uçları.

/docs adresinde FastAPI'nin otomatik dokümantasyonu görünür.
(OpenAPI şeması /openapi.json adresindedir.)
"""

from __future__ import annotations

import csv
import io

from fastapi import APIRouter, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from app import db
from app.services import charts, footprint, insights
from app.services.benchmarks import load_benchmarks
from app.services.calculations import get_factors
from app.services.entries import create_entry

router = APIRouter()


class EntryInput(BaseModel):
    """API'den gelen tüketim verisi.

    Negatif değer hem burada hem calculations.py içinde reddedilir:
    iki katmanlı doğrulama, servis katmanı tek başına kullanılsa da korur.
    """

    electricity: float = Field(0, ge=0, le=5000, description="kWh / ay")
    natural_gas: float = Field(0, ge=0, le=500, description="m³ / ay")
    car: float = Field(0, ge=0, le=10000, description="km / ay")
    bus: float = Field(0, ge=0, le=5000, description="km / ay")
    flight: float = Field(0, ge=0, le=2000, description="km / ay")
    meat_meal: float = Field(0, ge=0, le=200, description="öğün / ay")


class ScenarioInput(BaseModel):
    """Senaryo isteği: temel tüketim + değişiklikler. Kayıt oluşturmaz."""

    inputs: dict[str, float] = Field(default_factory=dict)
    changes: dict[str, float] = Field(default_factory=dict)


def _charts_payload(result: dict, benchmarks: list[dict]) -> dict:
    """Sonuçtan SVG grafik sözlüğü üretir."""
    return {
        "donut": charts.donut(result["breakdown"]),
        "bars": charts.bars(result["breakdown"]),
        "comparison": charts.comparison(result["total"], benchmarks),
    }


@router.post("/entries")
async def create(payload: EntryInput):
    """Yeni tüketim kaydı oluşturur; tahmin, öneriler ve grafikleri döndürür."""
    data = {k: v for k, v in payload.model_dump().items() if v > 0}
    if not data:
        raise HTTPException(status_code=422, detail="En az bir tüketim değeri girilmelidir.")

    try:
        out = create_entry(data)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    result = out["result"]
    benchmarks = load_benchmarks()
    target = insights.find_benchmark(benchmarks, "target15")

    out["inputs"] = data
    out["benchmark"] = benchmarks[0] if benchmarks else None
    out["target"] = (
        insights.target_gap(result["total"], float(target["value_monthly"])) if target else None
    )
    out["insights"] = insights.build_insights(result, benchmarks)
    out["charts"] = _charts_payload(result, benchmarks)
    return out


@router.post("/scenario")
async def scenario(payload: ScenarioInput):
    """'Şöyle yapsam ne olurdu?' — hesaplar ama kaydetmez."""
    data = {k: float(v) for k, v in payload.inputs.items() if float(v) > 0}
    if not data:
        raise HTTPException(
            status_code=422, detail="Senaryo için en az bir tüketim değeri gerekli."
        )

    try:
        out = insights.simulate(data, payload.changes)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    benchmarks = load_benchmarks()
    target = insights.find_benchmark(benchmarks, "target15")

    out["charts"] = _charts_payload(out["after"], benchmarks)
    out["charts"]["before_after"] = charts.compare_before_after(
        out["before"]["total"], out["after"]["total"]
    )
    out["target"] = (
        insights.target_gap(out["after"]["total"], float(target["value_monthly"]))
        if target
        else None
    )
    out["insights"] = insights.build_insights(out["after"], benchmarks)
    return out


@router.get("/entries")
async def list_entries(limit: int = 20):
    """Son kayıtları döndürür."""
    return {"entries": db.list_entries(limit)}


@router.get("/entries/{entry_id}")
async def get_entry(entry_id: int):
    """Tek kayıt; yoksa 404."""
    entry = db.get_entry(entry_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="Kayıt bulunamadı.")
    return entry


@router.get("/export.csv", response_class=PlainTextResponse)
async def export_csv(limit: int = 1000):
    """Kayıtları CSV olarak indirir (Excel uyumlu, noktalı virgül ayraçlı)."""
    rows = db.list_entries(limit)
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", lineterminator="\n")
    writer.writerow(["id", "tarih", "toplam", "total_low", "total_high", "girdi"])
    for row in rows:
        writer.writerow(
            [
                row["id"],
                row["created_at"],
                row["total"],
                row["total_low"],
                row["total_high"],
                row["inputs_json"],
            ]
        )
    return PlainTextResponse(
        buffer.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=karbon-kayitlari.csv"},
    )


@router.get("/factors")
async def factors():
    """Kullanılan katsayılar ve kaynakları — açıklanabilirlik için."""
    return {"categories": list(get_factors().values())}


@router.get("/benchmarks")
async def benchmarks():
    """Referans değerler ve kaynakları."""
    return {"items": load_benchmarks()}


@router.get("/footprint")
async def page_footprint():
    """Sayfanın kendi karbon ayak izi ölçümü (statik dosyalar)."""
    return footprint.report()


@router.get("/health")
async def health():
    return {"status": "ok", "entries": db.count_entries()}