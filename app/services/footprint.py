"""Sayfanın kendi karbon ayak izini ölçer.

Yöntem: Sustainable Web Design (SWD) modeli.
  1 GB veri transferi  ≈ 0.81 kWh enerji   (SWD v4, veri transferi bileşeni)
  Şebeke karbon yoğunluğu = 0.443 kg CO2e/kWh (data/factors.json, IEA 2023)

Bu iki sayı çarpılarak "byte -> gram CO2e" katsayısı elde edilir. Katsayı
küçük olduğu için ölçüm genelde miligram mertebesindedir; bu da tasarım
kararlarının (kütüphane kullanmamak gibi) etkisini görünür kılar.

Sınırlılık: SWD bir tahmin modelidir; ağ cihazları, sunucu donanımı ve
kullanıcı cihazının üretim enerjisi bu hesaba dahil değildir.
"""

from __future__ import annotations

from pathlib import Path

from app.config import STATIC_DIR

# SWD v4: veri transferi için 1 GB başına 0.81 kWh
KWH_PER_GB = 0.81
# data/factors.json: Türkiye şebeke ortalaması
GRID_KG_CO2E_PER_KWH = 0.443
# Kontrol edilen bütçe: bir sayfa görüntülemesinin varlıkları
BUDGET_BYTES = 150_000

# Bir sayfa görüntülemesinde indirilen dosyalar (HTML hariç, o sunucudan gelir)
PAGE_ASSETS = ("style.css", "app.js", "manifest.webmanifest")
# Yalnızca "ana ekrana ekle" kurulumunda bir kez indirilen dosyalar
INSTALL_ASSETS = ("icons/icon-192.png", "icons/icon-512.png")


def bytes_to_kwh(num_bytes: int) -> float:
    """Byte -> kWh (SWD veri transferi bileşeni)."""
    return num_bytes / 1e9 * KWH_PER_GB


def bytes_to_grams(num_bytes: int) -> float:
    """Byte -> gram CO2e."""
    return bytes_to_kwh(num_bytes) * GRID_KG_CO2E_PER_KWH * 1000


def static_assets(directory: Path | None = None) -> dict[str, int]:
    """Statik klasördeki her dosyanın boyutu (byte)."""
    root = directory or STATIC_DIR
    if not root.exists():
        return {}
    return {
        str(path.relative_to(root)).replace("\\", "/"): path.stat().st_size
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def report(directory: Path | None = None, budget: int = BUDGET_BYTES) -> dict:
    """Ölçüm özeti.

    İki ayrı maliyet ölçülür:
      - sayfa görüntülemesi: her ziyarette inen css/js/manifest
      - kurulum: yalnızca "ana ekrana ekle" denildiğinde bir kez inen ikonlar
    """
    assets = static_assets(directory)
    page = {k: v for k, v in assets.items() if k in PAGE_ASSETS}
    install = {k: v for k, v in assets.items() if k in INSTALL_ASSETS}
    total = sum(page.values())
    install_total = sum(install.values())
    return {
        "assets": page,
        "install_assets": install,
        "total_bytes": total,
        "total_kb": round(total / 1024, 1),
        "install_bytes": install_total,
        "install_kb": round(install_total / 1024, 1),
        "kwh": round(bytes_to_kwh(total), 9),
        "grams_co2e": round(bytes_to_grams(total), 5),
        "budget_bytes": budget,
        "budget_kb": round(budget / 1024, 1),
        "within_budget": total <= budget,
    }


def main() -> None:
    """`python -m app.services.footprint` ile ölçüm raporu."""
    result = report()
    print(f"{'Sayfa görüntülemesi':<28}{'KB':>10}")
    print("-" * 38)
    for name, size in result["assets"].items():
        print(f"{name:<28}{size / 1024:>10.1f}")
    print("-" * 38)
    print(f"{'TOPLAM':<28}{result['total_kb']:>10.1f}")
    print()
    print(f"Kurulum (bir kez)       : {result['install_kb']} KB "
          f"({', '.join(result['install_assets']) or '-'})")
    print(f"Enerji (veri transferi) : {result['kwh'] * 1000:.4f} Wh / ziyaret")
    print(f"Karbon                  : {result['grams_co2e'] * 1000:.2f} mg CO2e / ziyaret")
    print(f"Butce                   : {result['total_kb']} / {result['budget_kb']} KB "
          f"-> {'UYGUN' if result['within_budget'] else 'ASILDI'}")


if __name__ == "__main__":
    main()