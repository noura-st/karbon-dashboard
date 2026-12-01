"""SQLite veritabanı katmanı.

Tek yaptığı: tabloları oluşturmak ve kayıt okumak/yazmak.
Ne HTML ne karbon hesabı bilir — o yüzden bağımsız test edilebilir.
"""

from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime, timezone

from app.config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at  TEXT    NOT NULL,
    label       TEXT    NOT NULL DEFAULT '',
    inputs_json TEXT    NOT NULL,
    total       REAL    NOT NULL,
    total_low   REAL    NOT NULL,
    total_high  REAL    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_entries_created ON entries(created_at DESC);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    """Bağlantı açar; satırları sözlük gibi okumak için row_factory ayarlanır."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Tabloları oluşturur. Zaten varsa dokunmaz (idempotent)."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect()) as conn:
        conn.executescript(SCHEMA)
        conn.commit()


def save_entry(inputs_json: str, total: float, low: float, high: float, label: str = "") -> int:
    """Hesaplanmış bir kaydı veritabanına yazar, oluşan id'yi döndürür."""
    with closing(connect()) as conn:
        cur = conn.execute(
            "INSERT INTO entries (created_at, label, inputs_json, total, total_low, total_high)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (_now(), label, inputs_json, total, low, high),
        )
        conn.commit()
        return int(cur.lastrowid)


def list_entries(limit: int = 50) -> list[dict]:
    """En yeni kayıtları döndürür."""
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT * FROM entries ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(row) for row in rows]


def get_entry(entry_id: int) -> dict | None:
    """Tek kaydı getirir; yoksa None döndürür (404 için kullanılacak)."""
    with closing(connect()) as conn:
        row = conn.execute("SELECT * FROM entries WHERE id = ?", (entry_id,)).fetchone()
    return dict(row) if row else None


def count_entries() -> int:
    with closing(connect()) as conn:
        return int(conn.execute("SELECT COUNT(*) FROM entries").fetchone()[0])