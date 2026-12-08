# Karbon Ayak İzi Farkındalık Dashboard'u

Kaynak tüketiminden **açıklanabilir** karbon tahmini üreten bir web uygulaması.
Her sonuç, hangi katsayının hangi kaynaktan geldiğini ve belirsizlik aralığını
birlikte gösterir; tahmin "kara kutu" değildir.

![tests](https://github.com/noura-st/karbon-dashboard/actions/workflows/tests.yml/badge.svg)

> Bu depo yalnızca **uygulama kaynak kodunu** içerir. Proje raporu ve sunum
> dosyaları ders teslimi kapsamında ayrıca iletilmiştir.

## Ne yapar

| Özellik | Açıklama |
|---|---|
| Tüketim kaydı | 6 kategori (elektrik, doğalgaz, otomobil, toplu taşıma, uçuş, et öğünü) |
| Açıklanabilir tahmin | Her kalem için `miktar × katsayı = kg CO₂e` formülü ekranda |
| Belirsizlik aralığı | Katsayıların min/max değerlerinden türetilmiş alt–üst sınır |
| Referans karşılaştırma | Türkiye ortalaması, dünya ortalaması, 1.5 °C hedefi |
| Senaryo ("ne olsaydı") | Değişiklikleri kaydetmeden dener, farkı kg ve % olarak gösterir |
| Kural tabanlı öneriler | Her öneri bir formülden üretilir, yapay zekâ tahmini değil |
| Geçmiş + trend | SQLite'ta saklanan kayıtlar, zaman içindeki değişim grafiği |
| CSV dışa aktarma | Excel uyumlu (`;` ayraçlı) indirme |
| Sayfanın kendi izi | Statik dosyaların karbon karşılığı, sayfa altında canlı |

## Hızlı başlangıç

```bash
git clone https://github.com/noura-st/karbon-dashboard.git
cd karbon-dashboard
python -m venv .venv
# Windows: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Tarayıcıda `http://127.0.0.1:8000`.

> `uvicorn ...` yerine `python -m uvicorn ...` kullanın: Windows'ta Smart App
> Control imzasız `uvicorn.exe`'yi engelleyebiliyor.

## Testler

```bash
python -m pytest -q
python -m app.services.footprint
```

**61 test** — hesap doğruluğu, belirsizlik aralığı, SVG dilim sayısı, senaryo
matematiği, kural üretimi, gerçek HTTP akışı (404/422 hata yolları), CSV çıktısı
ve statik dosya karbon bütçesi. Entegrasyon testleri geçici veritabanı kullanır,
gerçek veriye dokunmaz.

## Mimari

```
app/
  main.py              FastAPI kurulumu, /static, hata işleyici
  config.py            Yollar ve başlık
  db.py                SQLite: entries tablosu, CRUD
  routers/pages.py     HTML sayfaları
  routers/api.py       JSON uçları
  services/
    calculations.py    Saf hesap motoru (HTTP bilmez)
    insights.py        Senaryo + hedef farkı + öneri kuralları
    charts.py          SVG üretimi (sunucu tarafı)
    footprint.py       Sayfanın kendi karbon ölçümü
    entries.py         Kayıt akışı: doğrula → hesapla → yaz
  templates/           Jinja2: index, history, error
  static/              style.css, app.js (kütüphane yok)
data/
  factors.json         Emisyon katsayıları + kaynak + belirsizlik
  benchmarks.json      Referans değerler + kaynak
tests/                 pytest
```

Bağımlılık yönü tek yönlüdür: `router → service → db`. Servis katmanı
veritabanını, veritabanı katmanı HTML'i bilmez; bu yüzden hesap motoru ve
grafik üretici sunucu açmadan test edilebiliyor.

## Açıklanabilirlik

Karbon hesapları tek bir doğru sayı vermez: aynı 300 kWh elektrik, kaynağa göre
100–165 kg arasında bir yere düşer. Bu yüzden üç şey birlikte gösterilir:

1. **Formül** — sayılarla: `300 kWh × 0.443 = 132.9 kg`
2. **Kaynak ve yıl** — her katsayının künyesi `data/factors.json` içinde
3. **Aralık** — katsayıların min/max değerlerinden türetilen alt–üst sınır

Katsayılar kodun içinde değil, veride. IEA yeni değer yayımladığında kod
değişmez; kaynaksız kayıt test tarafından reddedilir.

## Sürdürülebilir yazılım

- Harici grafik kütüphanesi yok; grafikler sunucuda saf SVG (Chart.js ~200 KB
  yerine toplam ~15 KB statik varlık).
- CDN, web font, analytics, harici istek yok.
- Ölçüm: SWD modeli (`1 GB ≈ 0.81 kWh`) × şebeke katsayısı (`0.443 kg CO₂e/kWh`)
  → **bir ziyaret ≈ 5.59 mg CO₂e**.
- `tests/test_footprint.py` bütçeyi (150 KB) korur; ağır bir bağımlılık
  eklenirse CI kırmızı olur.

## Sınırlılıklar

- Katsayılar yıllık ortalamalardır; saatlik/marjinal şebeke katsayısı değil.
- Referans değerler fosil yakıt kaynaklı CO₂'dir; uygulama tüketim temelli CO₂e
  üretir. Karşılaştırma büyüklük mertebesi içindir.
- Uçuşlarda radyatif zorlama etkisi (RFI) hesaba katılmaz.
- Kimlik doğrulama yoktur; tek kullanıcılı yerel kullanım için tasarlanmıştır.

## Kaynaklar

- IEA, Emissions Factors 2023 — elektrik şebekesi
- UK DESNZ/DEFRA, conversion factors 2024 — yakıt/ulaşım
- Poore & Nemecek (2018), *Science* — gıda (DOI: 10.1126/science.aaq0216)
- IPCC AR6 WG3 (2022) — 1.5 °C hedefi
- Global Carbon Budget 2023 / Our World in Data — kişi başı salım
- Sustainable Web Design Model v4 — sayfa enerji tahmini