"""Kayıt iş akışı: doğrula → hesapla → kaydet.

Router'lar buradan çağırır. Böylece HTTP katmanı ince kalır ve
bu akış ayrıca test edilebilir.
"""

from __future__ import annotations

import json

from app import db
from app.services.calculations import calculate


def create_entry(inputs: dict[str, float]) -> dict:
    """Girdileri hesaplar ve kaydeder; hem sonucu hem kayıt id'sini döndürür.

    ValueError yükselirse çağıran katman bunu kullanıcıya göstermelidir.
    """
    result = calculate(inputs)
    entry_id = db.save_entry(
        inputs_json=json.dumps(inputs, ensure_ascii=False),
        total=result["total"],
        low=result["total_low"],
        high=result["total_high"],
    )
    return {"entry_id": entry_id, "result": result}