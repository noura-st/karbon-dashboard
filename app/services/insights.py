"""Kural tabanlı analiz: öneriler, hedef farkı ve "ne olsaydı" senaryosu.

Yapay zekâ yok: aynı girdi her zaman aynı cümleyi üretir. Bu sayede sunumda
"bu öneriyi nereden çıkardınız?" sorusuna kesin cevap verilebilir.
"""

from __future__ import annotations

from app.services.calculations import calculate, get_factors

TOP_SHARE = 30.0


def find_benchmark(benchmarks: list[dict] | None, item_id: str) -> dict | None:
    """Referans listesinden id ile tek kayıt seçer."""
    if not benchmarks:
        return None
    return next((b for b in benchmarks if b.get("id") == item_id), None)


def target_gap(total: float, target_monthly: float) -> dict:
    """Hedefin ne kadar üstünde/altında olduğumuzu hesaplar."""
    if target_monthly <= 0:
        return {"target": 0.0, "gap": 0.0, "percent_over": 0.0, "reached": True}
    gap = total - target_monthly
    return {
        "target": round(target_monthly, 2),
        "gap": round(gap, 2),
        "percent_over": round(gap / target_monthly * 100, 1),
        "reached": gap <= 0,
    }


def simulate(inputs: dict[str, float], changes: dict[str, float]) -> dict:
    """'Şöyle yapsam ne olurdu?' sorusunu hesaplar. Veritabanına yazmaz.

    changes anahtarları:
      car_to_bus       arabadan toplu taşımaya aktarılan km/ay
      meat_cut         azaltılan et öğünü/ay
      electricity_pct  elektrikte yüzde tasarruf
      flight_cut       azaltılan uçuş km/ay
    """
    before = calculate(inputs)
    after_inputs = {k: float(v) for k, v in inputs.items() if v}

    moved = min(float(changes.get("car_to_bus") or 0), after_inputs.get("car", 0.0))
    moved = max(moved, 0.0)
    if moved > 0:
        after_inputs["car"] = after_inputs.get("car", 0.0) - moved
        after_inputs["bus"] = after_inputs.get("bus", 0.0) + moved

    cut_meals = min(float(changes.get("meat_cut") or 0), after_inputs.get("meat_meal", 0.0))
    cut_meals = max(cut_meals, 0.0)
    if cut_meals > 0:
        after_inputs["meat_meal"] = after_inputs.get("meat_meal", 0.0) - cut_meals

    applied_pct = 0.0
    if "electricity" in after_inputs:
        pct = min(max(float(changes.get("electricity_pct") or 0), 0.0), 100.0)
        if pct > 0:
            after_inputs["electricity"] = after_inputs["electricity"] * (1 - pct / 100)
            applied_pct = pct

    cut_flight = min(float(changes.get("flight_cut") or 0), after_inputs.get("flight", 0.0))
    cut_flight = max(cut_flight, 0.0)
    if cut_flight > 0:
        after_inputs["flight"] = after_inputs.get("flight", 0.0) - cut_flight

    after = calculate({k: v for k, v in after_inputs.items() if v > 0})
    delta = after["total"] - before["total"]
    return {
        "before": before,
        "after": after,
        "delta": round(delta, 2),
        "delta_percent": round(delta / before["total"] * 100, 1) if before["total"] else 0.0,
        "applied": {
            "car_to_bus": round(moved, 2),
            "meat_cut": round(cut_meals, 2),
            "electricity_pct": round(applied_pct, 2),
            "flight_cut": round(cut_flight, 2),
        },
    }


def _row(rows: list[dict], cid: str) -> dict | None:
    return next((r for r in rows if r["id"] == cid), None)


def build_insights(
    result: dict,
    benchmarks: list[dict] | None = None,
    limit: int = 5,
) -> list[dict]:
    """Sonuçtan kural tabanlı öneriler üretir.

    Her öneri: {"tone": "info|good|warn", "title", "detail", "saving"?, "change"?}
    "change" varsa arayüz "senaryoda dene" düğmesi gösterir.
    """
    rows = result.get("breakdown") or []
    if not rows:
        return []

    factors = get_factors()
    total = float(result["total"])
    out: list[dict] = []

    target = find_benchmark(benchmarks, "target15")
    if target:
        gap = target_gap(total, float(target["value_monthly"]))
        if gap["reached"]:
            out.append(
                {
                    "tone": "good",
                    "title": "1.5 °C hedefinin altındasın",
                    "detail": (
                        f"Aylık {total:.0f} kg CO₂e, hedefin ({gap['target']:.0f} kg/ay) altında. "
                        f"{abs(gap['gap']):.0f} kg payın var."
                    ),
                }
            )
        else:
            out.append(
                {
                    "tone": "warn",
                    "title": "1.5 °C hedefine uzaksın",
                    "detail": (
                        f"Hedefe ulaşmak için aylık {gap['gap']:.0f} kg "
                        f"(≈%{gap['percent_over']:.0f}) azaltman gerekiyor."
                    ),
                }
            )

    top = rows[0]
    if float(top["share"]) >= TOP_SHARE:
        out.append(
            {
                "tone": "warn",
                "title": f"En büyük kalem: {top['label']}",
                "detail": (
                    f"Aylık toplamın %{float(top['share']):.1f}'i buradan geliyor "
                    f"({float(top['co2e']):.0f} kg). Buraya odaklanmak en çok fark yaratır."
                ),
            }
        )

    tr = find_benchmark(benchmarks, "tr")
    if tr:
        base = float(tr["value_monthly"])
        diff = (total - base) / base * 100
        out.append(
            {
                "tone": "info" if diff > 0 else "good",
                "title": "Türkiye ortalamasıyla karşılaştırma",
                "detail": (
                    f"Aylık {total:.0f} kg, ortalamanın ({base:.0f} kg/ay) "
                    + (f"%{diff:.0f} üzerinde." if diff > 0 else f"%{abs(diff):.0f} altında.")
                ),
            }
        )

    car = _row(rows, "car")
    if car and float(car["quantity"]) >= 100:
        shift = round(min(float(car["quantity"]) * 0.25, 200.0))
        saving = shift * (factors["car"]["factor"] - factors["bus"]["factor"])
        out.append(
            {
                "tone": "good",
                "title": "Araba yerine toplu taşıma",
                "detail": (
                    f"Ayda {shift:.0f} km'yi arabadan toplu taşımaya aktarırsan "
                    f"≈ {saving:.0f} kg CO₂e/ay azalır."
                ),
                "saving": round(saving, 2),
                "change": {"car_to_bus": shift},
            }
        )

    meal = _row(rows, "meat_meal")
    if meal and float(meal["quantity"]) >= 4:
        cut = round(min(4.0, float(meal["quantity"]) * 0.5))
        saving = cut * factors["meat_meal"]["factor"]
        out.append(
            {
                "tone": "good",
                "title": "Et öğününü azaltma",
                "detail": (
                    f"Ayda {cut:.0f} et öğününü bitkisel öğünle değiştirirsen "
                    f"≈ {saving:.0f} kg CO₂e/ay azalır."
                ),
                "saving": round(saving, 2),
                "change": {"meat_cut": cut},
            }
        )

    elec = _row(rows, "electricity")
    if elec and float(elec["quantity"]) >= 300:
        saving = 50 * factors["electricity"]["factor"]
        pct = 50 / float(elec["quantity"]) * 100
        out.append(
            {
                "tone": "info",
                "title": "Elektrikte küçük tasarruf",
                "detail": (
                    f"Aylık 50 kWh tasarruf ≈ {saving:.0f} kg CO₂e/ay azaltır. "
                    "Klima sıcaklığını 1 °C yükseltmek bunun bir kısmını karşılar."
                ),
                "saving": round(saving, 2),
                "change": {"electricity_pct": round(pct, 1)},
            }
        )

    gas = _row(rows, "natural_gas")
    if gas and float(gas["quantity"]) >= 30:
        saving = 10 * factors["natural_gas"]["factor"]
        out.append(
            {
                "tone": "info",
                "title": "Isınmada verim",
                "detail": (
                    f"Aylık 10 m³ doğal gaz tasarrufu ≈ {saving:.0f} kg CO₂e/ay azaltır. "
                    "Pencere yalıtımı ve 1 °C düşük oda sıcaklığı bunu sağlayabilir."
                ),
                "saving": round(saving, 2),
            }
        )

    flight = _row(rows, "flight")
    if flight and float(flight["quantity"]) >= 500:
        saving = 500 * factors["flight"]["factor"]
        out.append(
            {
                "tone": "info",
                "title": "Uçuş tek seferde büyük sıçrama",
                "detail": (
                    f"500 km uçuş ≈ {saving:.0f} kg CO₂e. Uçuşları yıllık plana yaymak "
                    "toplamı belirgin biçimde düşürür."
                ),
                "saving": round(saving, 2),
                "change": {"flight_cut": 500},
            }
        )

    return out[:limit]