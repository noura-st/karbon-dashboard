"""Sayfa karbon bütçesi testleri.

Amaç: arayüze bir kütüphane (Chart.js vb.) eklenirse test kırmızı olsun.
Sürdürülebilir yazılım iddiasını test ile koruma altına alıyoruz.
"""

from app.services import footprint


def test_karbon_katsayisi_makul():
    # 1 MB ~ 0.36 mg CO2e mertebesinde olmalı
    grams = footprint.bytes_to_grams(1_000_000)
    assert 0.1 < grams < 1.0


def test_sifir_byte_sifir_karbon():
    assert footprint.bytes_to_grams(0) == 0.0


def test_statik_dosyalar_listelenir():
    assets = footprint.static_assets()
    assert "style.css" in assets
    assert "app.js" in assets


def test_butce_asilmamis():
    result = footprint.report()
    assert result["within_budget"], (
        f"Statik dosyalar {result['total_kb']} KB; bütçe {result['budget_kb']} KB. "
        "Grafik kütüphanesi gibi ağır bir bağımlılık eklenmiş olabilir."
    )


def test_rapor_alanlari_tutarli():
    result = footprint.report()
    assert result["total_bytes"] == sum(result["assets"].values())
    assert result["grams_co2e"] == round(footprint.bytes_to_grams(result["total_bytes"]), 5)