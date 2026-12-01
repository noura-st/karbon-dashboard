"""Saf SVG grafik üretimi.

Grafikler sunucu tarafında üretiliyor çünkü SVG sonuçta bir metin:
- saf fonksiyonla üretilince birim testiyle doğrulanabiliyor,
- istemciye grafik kütüphanesi (Chart.js vb.) göndermek gerekmiyor,
- aynı fonksiyon hem HTML sayfasında hem API yanıtında kullanılabiliyor.
"""

from __future__ import annotations

import html
import math

PALETTE = ("#2f7d5b", "#5f9ea0", "#c9a227", "#8c6bb1", "#d97706", "#64748b")
ACCENT = "#2f7d5b"
GHOST = "#9aa8a1"
INK = "#14201a"
MUTED = "#5d6b63"
TRACK = "#e8ece9"


def _fmt(value: float) -> str:
    """12.0 -> '12', 132.90 -> '132.9'"""
    text = f"{value:.1f}"
    return text[:-2] if text.endswith(".0") else text


def _esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def _empty(width: int, height: int, message: str) -> str:
    return (
        f'<svg viewBox="0 0 {width} {height}" width="100%" height="{height}" '
        f'role="img" aria-label="{_esc(message)}">'
        f'<text x="{width / 2}" y="{height / 2}" text-anchor="middle" '
        f'font-size="12" fill="{MUTED}">{_esc(message)}</text>'
        "</svg>"
    )


def donut(rows: list[dict], size: int = 210, thickness: int = 28,
          center_label: str = "kg CO₂e/ay") -> str:
    """Kategori dağılımını halka grafiği olarak çizer."""
    total = sum(float(r["co2e"]) for r in rows) if rows else 0.0
    if total <= 0:
        return _empty(size, size, "Grafik için veri yok")

    radius = (size - thickness) / 2
    center = size / 2
    circumference = 2 * math.pi * radius
    offset = 0.0
    parts = [
        f'<circle cx="{center}" cy="{center}" r="{radius:.2f}" fill="none" '
        f'stroke="{TRACK}" stroke-width="{thickness}" />'
    ]

    for index, row in enumerate(rows):
        share = float(row["co2e"]) / total
        length = share * circumference
        color = PALETTE[index % len(PALETTE)]
        parts.append(
            f'<circle cx="{center}" cy="{center}" r="{radius:.2f}" fill="none" '
            f'stroke="{color}" stroke-width="{thickness}" '
            f'stroke-dasharray="{length:.2f} {circumference:.2f}" '
            f'stroke-dashoffset="{-offset:.2f}" '
            f'transform="rotate(-90 {center} {center})">'
            f"<title>{_esc(row['label'])}: {_fmt(float(row['co2e']))} kg "
            f"(%{share * 100:.1f})</title></circle>"
        )
        offset += length

    parts.append(
        f'<text x="{center}" y="{center - 2}" text-anchor="middle" font-size="24" '
        f'font-weight="700" fill="{INK}">{_fmt(total)}</text>'
        f'<text x="{center}" y="{center + 18}" text-anchor="middle" font-size="10" '
        f'fill="{MUTED}">{_esc(center_label)}</text>'
    )
    return (
        f'<svg viewBox="0 0 {size} {size}" width="100%" height="{size}" role="img" '
        f'aria-label="Kategori dağılımı">' + "".join(parts) + "</svg>"
    )


def _horizontal(items: list[tuple[str, float, str]], width: int, unit: str) -> str:
    """Yatay çubuk grafiği. items: (etiket, değer, renk)"""
    if not items:
        return _empty(width, 120, "Grafik için veri yok")

    row_height = 34
    label_width = 148
    value_width = 74
    height = row_height * len(items) + 6
    bar_max = width - label_width - value_width - 8
    peak = max(value for _, value, _ in items) or 1.0

    parts = []
    for index, (label, value, color) in enumerate(items):
        y = index * row_height + 6
        bar_w = max(2.0, value / peak * bar_max)
        parts.append(
            f'<text x="0" y="{y + 14}" font-size="12" fill="{INK}">{_esc(label)}</text>'
            f'<rect x="{label_width}" y="{y + 4}" width="{bar_max:.0f}" height="14" '
            f'rx="7" fill="{TRACK}" />'
            f'<rect x="{label_width}" y="{y + 4}" width="{bar_w:.2f}" height="14" '
            f'rx="7" fill="{color}" />'
            f'<text x="{width}" y="{y + 15}" text-anchor="end" font-size="12" '
            f'fill="{MUTED}">{_fmt(value)} {unit}</text>'
        )
    return (
        f'<svg viewBox="0 0 {width} {height}" width="100%" height="{height}" '
        f'role="img">' + "".join(parts) + "</svg>"
    )


def bars(rows: list[dict], width: int = 520) -> str:
    """Kategori tutarlarını yatay çubuklarla gösterir."""
    items = [
        (row["label"], float(row["co2e"]), PALETTE[i % len(PALETTE)])
        for i, row in enumerate(rows)
    ]
    return _horizontal(items, width, "kg")


def comparison(total: float, benchmarks: list[dict], width: int = 520) -> str:
    """Kullanıcının aylık toplamını referans değerlerle karşılaştırır."""
    items = [("Sen", float(total), ACCENT)]
    items += [(b["label"], float(b["value_monthly"]), GHOST) for b in benchmarks]
    return _horizontal(items, width, "kg/ay")


def trend(entries: list[dict], width: int = 620, height: int = 190) -> str:
    """Zaman içindeki aylık toplam. entries en yeniden eskiye gelir; son 12 kayıt."""
    points = list(reversed(entries))[-12:]
    if not points:
        return _empty(width, height, "Henüz kayıt yok")

    pad_l, pad_r, pad_t, pad_b = 46, 16, 16, 26
    values = [float(p["total"]) for p in points]
    low, high = min(values), max(values)
    if high == low:
        low = max(0.0, low - 1)
        high = low + 2

    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    step = plot_w / max(1, len(points) - 1)
    coords = [
        (pad_l + i * step, pad_t + plot_h - (v - low) / (high - low) * plot_h)
        for i, v in enumerate(values)
    ]

    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)
    area = (
        f"{pad_l:.1f},{pad_t + plot_h:.1f} "
        + line
        + f" {coords[-1][0]:.1f},{pad_t + plot_h:.1f}"
    )
    grid = "".join(
        f'<line x1="{pad_l}" x2="{width - pad_r}" '
        f'y1="{pad_t + plot_h - f * plot_h:.1f}" '
        f'y2="{pad_t + plot_h - f * plot_h:.1f}" stroke="{TRACK}" />'
        f'<text x="{pad_l - 8}" y="{pad_t + plot_h - f * plot_h + 4:.1f}" '
        f'text-anchor="end" font-size="10" fill="{MUTED}">'
        f"{_fmt(low + (high - low) * f)}</text>"
        for f in (0.0, 0.5, 1.0)
    )
    dots = "".join(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{ACCENT}">'
        f"<title>#{_esc(p['id'])}: {_fmt(float(p['total']))} kg</title></circle>"
        for (x, y), p in zip(coords, points)
    )
    return (
        f'<svg viewBox="0 0 {width} {height}" width="100%" height="{height}" '
        f'role="img" aria-label="Zaman içindeki aylık toplam">'
        + grid
        + f'<polygon points="{area}" fill="rgba(47,125,91,0.12)" />'
        + f'<polyline points="{line}" fill="none" stroke="{ACCENT}" stroke-width="2" '
        f'stroke-linejoin="round" />'
        + dots
        + "</svg>"
    )


def compare_before_after(before: float, after: float, width: int = 520) -> str:
    """Senaryo öncesi/sonrası toplamı iki çubukla gösterir."""
    items = [
        ("Şimdi", float(before), GHOST),
        ("Senaryo", float(after), ACCENT),
    ]
    return _horizontal(items, width, "kg/ay")