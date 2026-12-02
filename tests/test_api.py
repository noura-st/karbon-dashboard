"""API entegrasyon testleri.

Birim testleri fonksiyonları doğrular; bu testler gerçek HTTP akışını
(router + doğrulama + veritabanı) birlikte doğrular.

Her test geçici bir veritabanı kullanır; karbon.db'ye dokunulmaz.
"""

import pytest
from fastapi.testclient import TestClient

from app import db
from app.main import app

SAMPLE = {
    "electricity": 250,
    "natural_gas": 15,
    "car": 400,
    "flight": 800,
    "meat_meal": 6,
}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    with TestClient(app) as test_client:
        yield test_client


def test_health_ucu(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_ana_sayfa_acilir(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "Karbon Ayak" in r.text
    assert 'id="r-donut"' in r.text


def test_gecmis_bos_veritabaninda_calisir(client):
    r = client.get("/gecmis")
    assert r.status_code == 200
    assert "Henüz kayıt yok" in r.text


def test_api_dokumantasyonu_acilir(client):
    """Swagger UI /docs adresinde; şema /openapi.json'da."""
    r = client.get("/docs")
    assert r.status_code == 200
    assert "swagger" in r.text.lower()

    schema = client.get("/openapi.json").json()
    assert "/api/entries" in schema["paths"]
    assert "/api/scenario" in schema["paths"]


def test_menudeki_api_baglantisi_calisan_adrese_gider(client):
    """Menüdeki API bağlantısı kırık bir adrese (eski /api/docs) gitmemeli."""
    for page in ("/", "/gecmis"):
        html = client.get(page).text
        assert 'href="/docs"' in html
        assert "/api/docs" not in html


def test_kayit_olusturulur_ve_toplam_dogru(client):
    r = client.post("/api/entries", json=SAMPLE)
    assert r.status_code == 200
    data = r.json()
    assert data["entry_id"] == 1
    assert data["result"]["total"] == pytest.approx(347.05, abs=0.01)
    assert data["result"]["total_low"] < data["result"]["total"] < data["result"]["total_high"]


def test_kayit_yanitinda_oneriler_hedef_ve_grafikler_var(client):
    data = client.post("/api/entries", json=SAMPLE).json()
    assert data["insights"]
    assert data["target"]["reached"] is False
    assert set(data["charts"]) == {"donut", "bars", "comparison"}


def test_kayit_listelenir_ve_detay_alinir(client):
    entry_id = client.post("/api/entries", json=SAMPLE).json()["entry_id"]
    listing = client.get("/api/entries").json()["entries"]
    assert len(listing) == 1
    detail = client.get(f"/api/entries/{entry_id}").json()
    assert detail["total"] == pytest.approx(347.05, abs=0.01)


def test_olmayan_kayit_404_doner(client):
    r = client.get("/api/entries/9999")
    assert r.status_code == 404
    assert r.json()["detail"] == "Kayıt bulunamadı."


def test_bos_govde_422_doner(client):
    r = client.post("/api/entries", json={})
    assert r.status_code == 422
    assert "En az bir" in r.json()["detail"]


def test_negatif_deger_422_doner(client):
    r = client.post("/api/entries", json={"electricity": -5})
    assert r.status_code == 422


def test_gercekci_olmayan_deger_422_doner(client):
    # Pydantic üst sınırı (le=5000) servis katmanından önce yakalar.
    r = client.post("/api/entries", json={"electricity": 999999})
    assert r.status_code == 422


def test_servis_katmani_ust_siniri_detayli_aciklar():
    # API üst sınırını aşmayan ama servis sınırını aşan değeri Pydantic
    # engellediği için servis mesajı doğrudan doğrulanıyor.
    from app.services.calculations import calculate

    with pytest.raises(ValueError, match="gerçekçi"):
        calculate({"electricity": 6000})


def test_metin_degeri_422_doner(client):
    r = client.post("/api/entries", json={"car": "çok"})
    assert r.status_code == 422


def test_katsayilar_kaynaklariyla_doner(client):
    r = client.get("/api/factors")
    assert r.status_code == 200
    categories = r.json()["categories"]
    assert len(categories) == 6
    assert all(c["source"] and c["source_year"] for c in categories)


def test_referans_degerler_doner(client):
    items = client.get("/api/benchmarks").json()["items"]
    assert {i["id"] for i in items} == {"tr", "world", "target15"}


def test_senaryo_kayit_olmadan_hesaplar(client):
    r = client.post("/api/scenario", json={"inputs": SAMPLE, "changes": {"car_to_bus": 200}})
    assert r.status_code == 200
    data = r.json()
    assert data["delta"] == pytest.approx(-16.0, abs=0.05)
    assert "before_after" in data["charts"]
    assert client.get("/api/entries").json()["entries"] == []


def test_senaryo_bos_girdi_422_doner(client):
    r = client.post("/api/scenario", json={"inputs": {}, "changes": {}})
    assert r.status_code == 422


def test_senaryo_degisiklik_yoksa_fark_sifir(client):
    r = client.post("/api/scenario", json={"inputs": SAMPLE, "changes": {}})
    assert r.status_code == 200
    assert r.json()["delta"] == pytest.approx(0.0, abs=0.001)


def test_csv_disa_aktarma(client):
    client.post("/api/entries", json=SAMPLE)
    r = client.get("/api/export.csv")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/csv")
    lines = r.text.strip().splitlines()
    assert lines[0] == "id;tarih;toplam;total_low;total_high;girdi"
    assert len(lines) == 2


def test_csv_bos_veritabaninda_sadece_baslik(client):
    r = client.get("/api/export.csv")
    assert r.status_code == 200
    assert len(r.text.strip().splitlines()) == 1


def test_footprint_ucu(client):
    data = client.get("/api/footprint").json()
    assert data["total_kb"] > 0
    assert data["within_budget"] is True