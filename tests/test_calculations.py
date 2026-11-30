"""Hesap motorunun birim testleri.

Bu testler sunucu, veritabanı veya ağ gerektirmez: motorun kendisini doğrular.
"""

import pytest

from app.services import calculations as calc


MIXED = {
    "electricity": 300,
    "natural_gas": 20,
    "car": 500,
    "bus": 200,
    "flight": 1000,
    "meat_meal": 8,
}


def test_tum_degerler_sifirsa_toplam_sifir():
    result = calc.calculate({key: 0 for key in MIXED})
    assert result["total"] == 0
    assert result["breakdown"] == []
    assert result["annual"] == 0


def test_elektrik_hesabi_kesin():
    result = calc.calculate({"electricity": 300})
    assert result["total"] == pytest.approx(132.9)
    assert result["breakdown"][0]["co2e"] == pytest.approx(132.9)


def test_toplam_kalemlerin_toplamina_esit():
    result = calc.calculate(MIXED)
    kalemler = sum(row["co2e"] for row in result["breakdown"])
    assert result["total"] == pytest.approx(kalemler, abs=0.01)


def test_yuzdelikler_toplama_yakin_100():
    result = calc.calculate(MIXED)
    assert sum(row["share"] for row in result["breakdown"]) == pytest.approx(100, abs=0.5)


def test_alt_sinir_toplam_ust_sinir_arasinda():
    result = calc.calculate(MIXED)
    assert result["total_low"] <= result["total"] <= result["total_high"]


def test_kalemler_buyukten_kucuge_sirali():
    result = calc.calculate(MIXED)
    degerler = [row["co2e"] for row in result["breakdown"]]
    assert degerler == sorted(degerler, reverse=True)
    assert result["top"] == result["breakdown"][:3]


def test_negatif_deger_reddedilir():
    with pytest.raises(ValueError, match="negatif"):
        calc.calculate({"electricity": -5})


def test_bilinmeyen_tur_reddedilir():
    with pytest.raises(ValueError, match="Bilinmeyen"):
        calc.calculate({"uzay_araci": 3})


def test_gercekci_olmayan_deger_reddedilir():
    with pytest.raises(ValueError, match="gerçekçi"):
        calc.calculate({"electricity": 999_999})


def test_sayisal_olmayan_deger_reddedilir():
    with pytest.raises(ValueError, match="sayısal"):
        calc.calculate({"car": "çok"})


def test_her_katsayinin_kaynagi_ve_araligi_var():
    for cid, cat in calc.get_factors().items():
        assert cat["source"], cid
        assert cat["source_year"], cid
        assert cat["factor_min"] < cat["factor"] < cat["factor_max"], cid