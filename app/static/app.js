// Formu API'ye gönderir, sonucu ve sunucuda üretilmiş SVG grafikleri gösterir.

const form = document.getElementById("entry-form");
const errorBox = document.getElementById("form-error");
const resultBox = document.getElementById("result");

function showError(message) {
  errorBox.textContent = message;
  errorBox.hidden = false;
}

function clearError() {
  errorBox.hidden = true;
  errorBox.textContent = "";
}

function renderResult(data) {
  const r = data.result;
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
  resultBox.hidden = false;
  resultBox.scrollIntoView({ behavior: "smooth", block: "start" });
}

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