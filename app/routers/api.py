"""JSON API uçları.

/api/docs adresinde FastAPI'nin otomatik dokümantasyonu görünür.
"""

from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app import db
from app.services.calculations import get_factors
from app.services.entries import create_entry

router = APIRouter()


class EntryInput(BaseModel):
    """API'den gelen tüketim verisi.

    Alanlar kategorilerle aynı: electricity, natural_gas, car, bus, flight, meat_meal.
    Negatif değer ikinci savunma hattında da reddedilir (calculations.py birincisi).
    """

    electricity: float = Field(0, ge=0, le=5000, description="kWh / ay")
    natural_gas: float = Field(0, ge=0, le=500, description="m³ / ay")
    car: float = Field(0, ge=0, le=10000, description="km / ay")
    bus: float = Field(0, ge=0, le=5000, description="km / ay")
    flight: float = Field(0, ge=0, le=2000, description="km / ay")
    meat_meal: float = Field(0, ge=0, le=200, description="öğün / ay")


@router.post("/entries")
async def create(payload: EntryInput):
    """Yeni tüketim kaydı oluşturur; karbon tahminini döndürür."""
    data = {k: v for k, v in payload.model_dump().items() if v > 0}
    if not data:
        raise HTTPException(status_code=422, detail="En az bir tüketim değeri girilmelidir.")
    try:
        return create_entry(data)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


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


@router.get("/factors")
async def factors():
    """Kullanılan katsayılar ve kaynakları — açıklanabilirlik için."""
    return {"categories": list(get_factors().values())}


@router.get("/health")
async def health():
    return {"status": "ok", "entries": db.count_entries()}