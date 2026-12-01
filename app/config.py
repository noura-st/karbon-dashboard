"""Proje genelindeki sabitler.

Yollar tek yerde tanımlı: dosyaları taşırsak sadece burayı düzeltiriz.
"""

from __future__ import annotations

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
BENCHMARKS_PATH = DATA_DIR / "benchmarks.json"
TEMPLATES_DIR = BASE_DIR / "app" / "templates"
STATIC_DIR = BASE_DIR / "app" / "static"

FACTORS_PATH = DATA_DIR / "factors.json"
DB_PATH = BASE_DIR / "karbon.db"

APP_TITLE = "Karbon Ayak İzi Farkındalık Dashboard'u"