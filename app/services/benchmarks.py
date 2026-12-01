"""Referans değerler.

Katsayılardan ayrı tutuluyor çünkü farklı sorulara cevap veriyorlar:
factors.json "bu tüketim kaç kg karbon" der, benchmarks.json "bu sayı çok mu" der.
"""

from __future__ import annotations

import json
from functools import lru_cache

from app.config import BENCHMARKS_PATH


@lru_cache(maxsize=1)
def load_benchmarks() -> list[dict]:
    """Referans listesini okur (bir kez)."""
    with BENCHMARKS_PATH.open(encoding="utf-8") as fh:
        return json.load(fh)["items"]