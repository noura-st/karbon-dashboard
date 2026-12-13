// Formu API'ye gönderir, sonucu ve sunucuda üretilmiş SVG grafikleri gösterir.

const form = document.getElementById("entry-form");
const errorBox = document.getElementById("form-error");
const resultBox = document.getElementById("result");
const insightsBox = document.getElementById("insights");
const insightsList = document.getElementById("insights-list");
const scenarioBox = document.getElementById("scenario");
const scError = document.getElementById("sc-error");
const scResult = document.getElementById("sc-result");

// Senaryo, en son kaydedilen girdilere göre çalışır.
let lastInputs = null;

function showError(message) {
  errorBox.textContent = message;
  errorBox.hidden = false;
}

function clearError() {
  errorBox.hidden = true;
  errorBox.textContent = "";
}

function renderTarget(target) {
  const box = document.getElementById("r-target");
  if (!target) {
    box.innerHTML = "";
    return;
  }
  const cls = target.reached ? "target-ok" : "target-far";
  const text = target.reached
    ? `1.5 °C hedefinin altındasın. Hedef ${target.target.toFixed(0)} kg/ay, ${Math.abs(target.gap).toFixed(0)} kg payın var.`
    : `1.5 °C hedefine ${target.gap.toFixed(0)} kg uzaksın. Hedefe ulaşmak için %${target.percent_over.toFixed(0)} azaltman gerekiyor.`;
  box.innerHTML = `<p class="target ${cls}">${text}</p>`;
}

function renderInsights(items) {
  insightsList.innerHTML = "";
  if (!items || items.length === 0) {
    insightsBox.hidden = true;
    return;
  }
  for (const item of items) {
    const li = document.createElement("li");
    li.className = `insight tone-${item.tone}`;

    const title = document.createElement("strong");
    title.textContent = item.title;
    const detail = document.createElement("p");
    detail.textContent = item.detail;
    li.append(title, detail);

    if (item.change) {
      const tryButton = document.createElement("button");
      tryButton.type = "button";
      tryButton.className = "ghost small";
      tryButton.textContent = "Senaryoda dene";
      tryButton.addEventListener("click", () => {
        applyChangeToScenario(item.change);
        runScenario();
        scenarioBox.scrollIntoView({ behavior: "smooth", block: "start" });
      });
      li.append(tryButton);
    }
    insightsList.append(li);
  }
  insightsBox.hidden = false;
}

function renderResult(data) {
  const r = data.result;
  lastInputs = data.inputs || null;

  document.getElementById("r-total").textContent = r.total.toFixed(1);
  document.getElementById("r-range").textContent =
    `Belirsizlik aralığı: ${r.total_low.toFixed(1)} – ${r.total_high.toFixed(1)} kg CO₂e / ay · Yıllık ≈ ${r.annual.toFixed(0)} kg`;

  // Grafikler sunucuda üretilmiş SVG metni olarak geliyor.
  document.getElementById("r-donut").innerHTML = data.charts.donut;
  document.getElementById("r-bars").innerHTML = data.charts.bars;
  document.getElementById("r-comparison").innerHTML = data.charts.comparison;

  const list = document.getElementById("r-breakdown");
  list.innerHTML = "";
  for (const row of r.breakdown) {
    const li = document.createElement("li");
    const left = document.createElement("span");
    left.innerHTML = `<strong>${row.label}</strong><br><span class="why">${row.explanation}</span>`;
    const right = document.createElement("span");
    right.textContent = `${row.share.toFixed(1)}%`;
    li.append(left, right);
    list.append(li);
  }

  renderTarget(data.target);
  renderInsights(data.insights);
  setupScenario(data.inputs || {});

  resultBox.hidden = false;
  resultBox.scrollIntoView({ behavior: "smooth", block: "start" });
}

// --- Senaryo ---

const scCar = document.getElementById("sc-car");
const scMeat = document.getElementById("sc-meat");
const scElec = document.getElementById("sc-elec");
const scFlight = document.getElementById("sc-flight");

function labelSlider(input, labelId, suffix) {
  const label = document.getElementById(labelId);
  const sync = () => {
    label.textContent = `${input.value}${suffix}`;
  };
  input.addEventListener("input", sync);
  sync();
}

labelSlider(scCar, "lbl-car", " km/ay");
labelSlider(scMeat, "lbl-meat", " öğün/ay");
labelSlider(scElec, "lbl-elec", "%");
labelSlider(scFlight, "lbl-flight", " km/ay");

function setupScenario(inputs) {
  const car = Math.floor(Number(inputs.car || 0));
  const flight = Math.floor(Number(inputs.flight || 0));

  scCar.max = String(Math.max(car, 0));
  scCar.value = "0";
  scCar.disabled = car === 0;

  scFlight.max = String(Math.max(flight, 0));
  scFlight.value = "0";
  scFlight.disabled = flight === 0;

  const meals = Math.floor(Number(inputs.meat_meal || 0));
  scMeat.max = String(Math.max(meals, 1));
  scMeat.value = "0";

  const hasElectricity = Number(inputs.electricity || 0) > 0;
  scElec.value = "0";
  scElec.disabled = !hasElectricity;

  labelSlider(scCar, "lbl-car", " km/ay");
  labelSlider(scMeat, "lbl-meat", " öğün/ay");
  labelSlider(scElec, "lbl-elec", "%");
  labelSlider(scFlight, "lbl-flight", " km/ay");

  scResult.hidden = true;
  scError.hidden = true;
  scenarioBox.hidden = false;
}

function applyChangeToScenario(change) {
  if (change.car_to_bus !== undefined) {
    const value = Math.min(Number(change.car_to_bus), Number(scCar.max));
    scCar.value = String(value);
    scCar.dispatchEvent(new Event("input"));
  }
  if (change.meat_cut !== undefined) {
    const value = Math.min(Number(change.meat_cut), Number(scMeat.max));
    scMeat.value = String(value);
    scMeat.dispatchEvent(new Event("input"));
  }
  if (change.electricity_pct !== undefined) {
    scElec.value = String(Math.min(Number(change.electricity_pct), Number(scElec.max)));
    scElec.dispatchEvent(new Event("input"));
  }
  if (change.flight_cut !== undefined) {
    const value = Math.min(Number(change.flight_cut), Number(scFlight.max));
    scFlight.value = String(value);
    scFlight.dispatchEvent(new Event("input"));
  }
}

function readChanges() {
  const changes = {};
  if (Number(scCar.value) > 0) changes.car_to_bus = Number(scCar.value);
  if (Number(scMeat.value) > 0) changes.meat_cut = Number(scMeat.value);
  if (Number(scElec.value) > 0) changes.electricity_pct = Number(scElec.value);
  if (Number(scFlight.value) > 0) changes.flight_cut = Number(scFlight.value);
  return changes;
}

async function runScenario() {
  if (!lastInputs) return;
  scError.hidden = true;

  const changes = readChanges();
  if (Object.keys(changes).length === 0) {
    scError.textContent = "En az bir değişiklik seçin.";
    scError.hidden = false;
    return;
  }

  const button = document.getElementById("sc-run");
  button.disabled = true;
  button.textContent = "Hesaplanıyor…";

  try {
    const response = await fetch("/api/scenario", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ inputs: lastInputs, changes }),
    });

    if (!response.ok) {
      const problem = await response.json().catch(() => ({}));
      scError.textContent =
        typeof problem.detail === "string" ? problem.detail : "Senaryo hesaplanamadı.";
      scError.hidden = false;
      return;
    }

    const data = await response.json();
    const delta = data.delta;
    const sign = delta > 0 ? "+" : "";
    const absolute = Math.abs(delta).toFixed(1);
    const verb = delta < 0 ? "azalıyor" : delta > 0 ? "artıyor" : "değişmiyor";

    document.getElementById("sc-delta").innerHTML =
      `<strong>${data.after.total.toFixed(1)}</strong> kg CO₂e/ay ` +
      `<span class="delta ${delta < 0 ? "down" : "up"}">(${sign}${absolute} kg, %${Math.abs(data.delta_percent).toFixed(1)})</span> — ` +
      `önceki ${data.before.total.toFixed(1)} kg, ${verb}.`;

    document.getElementById("sc-chart").innerHTML = data.charts.before_after;
    document.getElementById("sc-donut").innerHTML = data.charts.donut;
    scResult.hidden = false;
  } catch (err) {
    scError.textContent = "Sunucuya ulaşılamadı. Tekrar deneyin.";
    scError.hidden = false;
  } finally {
    button.disabled = false;
    button.textContent = "Senaryoyu hesapla";
  }
}

document.getElementById("sc-run").addEventListener("click", runScenario);

document.getElementById("sc-reset").addEventListener("click", () => {
  setupScenario(lastInputs || {});
});

// --- Form ---

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearError();

  const payload = {};
  const formData = new FormData(form);
  for (const [key, value] of formData.entries()) {
    const num = Number(value);
    if (value !== "" && Number.isFinite(num) && num > 0) {
      payload[key] = num;
    }
  }

  if (Object.keys(payload).length === 0) {
    showError("En az bir tüketim değeri giriniz.");
    return;
  }

  const button = form.querySelector('button[type="submit"]');
  button.disabled = true;
  button.textContent = "Hesaplanıyor…";

  try {
    const response = await fetch("/api/entries", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      const problem = await response.json().catch(() => ({}));
      const detail = problem.detail;
      showError(typeof detail === "string" ? detail : "İstek reddedildi. Değerleri kontrol edin.");
      return;
    }

    renderResult(await response.json());
  } catch (err) {
    showError("Sunucuya ulaşılamadı. Bağlantıyı kontrol edip tekrar deneyin.");
  } finally {
    button.disabled = false;
    button.textContent = "Hesapla ve kaydet";
  }
});

// --- PWA: service worker kaydı ---
// Çevrimdışı açılış ve "ana ekrana ekle" için. Desteklenmiyorsa sessizce geçer.
if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  });
}