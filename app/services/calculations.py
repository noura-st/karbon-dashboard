"""Karbon hesaplama motoru.

Bu modül HTTP, veritabanı veya HTML bilmez: yalnızca sayı alır, sayı döndürür.
Bu ayrım sayesinde testler sunucu açmadan milisaniyeler içinde koşar.
"""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path

from app.config import FACTORS_PATH


def load_factors(path: Path | None = None) -> list[dict]:
    """Katsayı dosyasını okur. Yol verilmezse proje varsayılanını kullanır."""
    path = path or FACTORS_PATH
    with path.open(encoding="utf-8") as fh:
        payload = json.load(fh)
    return payload["categories"]


@lru_cache(maxsize=1)
def get_factors() -> dict[str, dict]:
    """Katsayıları id ile indekslenmiş sözlük olarak döndürür (bir kez yüklenir)."""
    return {c["id"]: c for c in load_factors()}


def _number(category: dict, raw) -> float:
    """Tek bir değeri doğrular; geçersizse Türkçe mesajla ValueError fırlatır."""
    label = category["label"]
    try:
        value = float(raw)
    except (TypeError, ValueError):
        raise ValueError(f"{label} için sayısal bir değer giriniz.") from None
    if not math.isfinite(value):
        raise ValueError(f"{label} için geçerli bir sayı giriniz.")
    if value < 0:
        raise ValueError(f"{label} negatif olamaz ({value:g}).")
    if value > category["max_plausible"]:
        raise ValueError(
            f"{label} için girilen {value:g} {category['unit']} gerçekçi değil "
            f"(aylık üst sınır {category['max_plausible']:g})."
        )
    return value


def validate_inputs(inputs: dict[str, float]) -> dict[str, float]:
    """Girdi sözlüğünü temizler: bilinmeyen tür, sayı olmayan ve eksi değer reddedilir."""
    factors = get_factors()
    clean: dict[str, float] = {}
    for key, raw in inputs.items():
        if key not in factors:
            raise ValueError(f"Bilinmeyen tüketim türü: {key}")
        clean[key] = _number(factors[key], raw)
    return clean


def _g(value: float) -> str:
    """Sayıyı gereksiz sıfır olmadan yazar: 3.0 -> '3', 132.90 -> '132.9'."""
    return f"{value:g}"


def calculate(inputs: dict[str, float]) -> dict:
    """Tüketim değerlerinden aylık CO2e tahmini üretir.

    Döndürür: toplam, belirsizlik aralığı, kategori dağılımı, en büyük 3 kalem.
    """
    factors = get_factors()
    clean = validate_inputs(inputs)

    breakdown: list[dict] = []
    total = low = high = 0.0

    for cid, qty in clean.items():
        if qty == 0:
            continue
        cat = factors[cid]
        row_low = qty * cat["factor_min"]
        row_high = qty * cat["factor_max"]
        co2e = qty * cat["factor"]

        breakdown.append(
            {
                "id": cid,
                "label": cat["label"],
                "unit": cat["unit"],
                "quantity": qty,
                "factor": cat["factor"],
                "co2e": round(co2e, 2),
                "co2e_low": round(row_low, 2),
                "co2e_high": round(row_high, 2),
                "source": cat["source"],
                "source_year": cat["source_year"],
            }
        )
        total += co2e
        low += row_low
        high += row_high

    breakdown.sort(key=lambda row: row["co2e"], reverse=True)

    for row in breakdown:
        row["share"] = round(row["co2e"] / total * 100, 1) if total else 0.0
        row["explanation"] = (
            f"{_g(row['quantity'])} {row['unit']} × {_g(row['factor'])} kg CO₂e/{row['unit']}"
            f" = {_g(row['co2e'])} kg CO₂e"
        )

    return {
        "total": round(total, 2),
        "total_low": round(low, 2),
        "total_high": round(high, 2),
        "monthly": round(total, 2),
        "annual": round(total * 12, 2),
        "breakdown": breakdown,
        "top": breakdown[:3],
    }