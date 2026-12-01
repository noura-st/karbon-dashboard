"""Grafik üretiminin birim testleri.

Grafikler SVG metni olduğu için test edilebiliyor: dilim sayısı, kaçış
(escaping), boş veri davranışı ve yay uzunluklarının toplamı kontrol edilir.
"""

import math
import re

from app.services import charts

ROWS = [
    {"id": "flight", "label": "Uçak", "co2e": 120.0},
    {"id": "electricity", "label": "Elektrik", "co2e": 110.75},
    {"id": "car", "label": "Otomobil", "co2e": 68.0},
]

BENCHMARKS = [
    {"label": "Türkiye ortalaması", "value_monthly": 441.7},
    {"label": "1.5 °C hedefi", "value_monthly": 166.7},
]


def test_donut_dilim_sayisi_dogru():
    svg = charts.donut(ROWS)
    assert svg.startswith("<svg")
    assert svg.endswith("</svg>")
    # 1 arka plan halkasi + 3 dilim
    assert svg.count("<circle") == len(ROWS) + 1


def test_donut_yay_uzunluklari_cevreyi_asmaz():
    svg = charts.donut(ROWS, size=210, thickness=28)
    radius = (210 - 28) / 2
    circumference = 2 * math.pi * radius
    lengths = [float(m.group(1)) for m in re.finditer(r'stroke-dasharray="([\d.]+) ', svg)]
    assert len(lengths) == len(ROWS)
    assert sum(lengths) <= circumference + 0.5


def test_donut_bos_veride_mesaj_doner():
    svg = charts.donut([])
    assert "veri yok" in svg


def test_donut_etiketleri_kacar():
    svg = charts.donut([{"id": "x", "label": "A & B <test>", "co2e": 10}])
    assert "A &amp; B &lt;test&gt;" in svg


def test_bars_cubuk_sayisi():
    svg = charts.bars(ROWS)
    assert svg.count("<rect") == len(ROWS) * 2  # arka plan + dolu çubuk


def test_bars_bos_veride_mesaj_doner():
    assert "veri yok" in charts.bars([])


def test_comparison_sen_ve_referanslari_icerir():
    svg = charts.comparison(347.1, BENCHMARKS)
    assert "Sen" in svg
    assert "Türkiye" in svg
    assert "1.5" in svg


def test_trend_tek_kayitta_calisir():
    svg = charts.trend([{"id": 1, "total": 217.9}])
    assert svg.startswith("<svg")
    assert "217.9" in svg


def test_trend_bos_veride_mesaj_doner():
    assert "kayıt yok" in charts.trend([])


def test_trend_nokta_sayisi_kayit_sayisina_esit():
    entries = [{"id": i, "total": 100 + i} for i in range(1, 6)]
    svg = charts.trend(entries)
    assert svg.count("<circle") == 5