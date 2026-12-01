"""Kural tabanlı analizin testleri: senaryo, hedef farkı, öneriler."""

import pytest

from app.services import insights
from app.services.calculations import calculate

BASE = {"electricity": 250, "natural_gas": 15, "car": 400, "flight": 800, "meat_meal": 6}

BENCH = [
    {"id": "tr", "label": "Türkiye", "value_monthly": 441.7},
    {"id": "target15", "label": "1.5 °C", "value_monthly": 166.7},
]


def test_hedef_farki_uzerinde():
    gap = insights.target_gap(350, 166.7)
    assert gap["gap"] == pytest.approx(183.3, abs=0.01)
    assert gap["reached"] is False


def test_hedef_altindaysa_reached_true():
    gap = insights.target_gap(100, 166.7)
    assert gap["reached"] is True
    assert gap["gap"] < 0


def test_senaryo_araba_yerine_toplan_16_kg_azaltir():
    out = insights.simulate(BASE, {"car_to_bus": 200})
    assert out["delta"] == pytest.approx(-16.0, abs=0.05)
    assert out["after"]["total"] < out["before"]["total"]


def test_senaryo_degisiklik_yoksa_fark_sifir():
    out = insights.simulate(BASE, {})
    assert out["delta"] == pytest.approx(0.0, abs=0.001)


def test_senaryo_mevcut_km_den_fazla_kaydirilamaz():
    out = insights.simulate({"car": 100}, {"car_to_bus": 5000})
    assert out["applied"]["car_to_bus"] == pytest.approx(100)
    assert out["after"]["total"] > 0


def test_senaryo_elektrik_yuzde_tasarrufu():
    out = insights.simulate({"electricity": 250}, {"electricity_pct": 20})
    assert out["delta"] == pytest.approx(-22.15, abs=0.05)


def test_senaryo_et_azaltmasi_12_kg():
    out = insights.simulate(BASE, {"meat_cut": 4})
    assert out["delta"] == pytest.approx(-12.0, abs=0.05)


def test_senaryo_her_sey_sifirlanirsa_toplam_sifir():
    out = insights.simulate({"flight": 100}, {"flight_cut": 100})
    assert out["after"]["total"] == 0


def test_hedef_sifirsa_bolme_hatasi_olmaz():
    assert insights.target_gap(10, 0)["reached"] is True


def test_her_onerinin_basligi_ve_detayi_var():
    res = calculate({"car": 600, "meat_meal": 10, "electricity": 400, "flight": 900})
    items = insights.build_insights(res, BENCH)
    assert items
    for item in items:
        assert item["title"]
        assert item["detail"]
        assert item["tone"] in {"info", "good", "warn"}


def test_oneriler_bos_veride_bos_liste():
    assert insights.build_insights({"total": 0, "breakdown": []}) == []


def test_en_buyuk_kalem_onerisi():
    res = calculate({"meat_meal": 54, "natural_gas": 45, "electricity": 55})
    items = insights.build_insights(res, BENCH)
    assert any("Et ağırlıklı öğün" in i["title"] for i in items)


def test_oneri_tasarrufu_hesapla_uyusuyor():
    res = calculate(BASE)
    items = [i for i in insights.build_insights(res, BENCH) if i.get("change")]
    assert items
    for item in items:
        out = insights.simulate(BASE, item["change"])
        assert out["delta"] < 0, item["title"]