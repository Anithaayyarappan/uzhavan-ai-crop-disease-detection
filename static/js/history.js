// History / dashboard page: table + Chart.js charts from /api/history
let scans = [];
const charts = {};

async function loadHistory() {
  const res = await fetch("/api/history");
  scans = (await res.json()).scans;
  renderAll();
}

function renderAll() {
  const lang = getLang();
  const diseased = scans.filter((s) => !s.healthy);
  document.getElementById("statTotal").textContent = scans.length;
  document.getElementById("statHealthy").textContent = scans.length - diseased.length;
  document.getElementById("statDiseased").textContent = diseased.length;
  document.getElementById("statSevere").textContent = scans.filter((s) => s.level === "severe").length;

  // table
  const body = document.getElementById("historyBody");
  if (!scans.length) {
    body.innerHTML = `<tr><td colspan="7" class="text-center text-muted">${t("no_scans")}</td></tr>`;
  } else {
    const badge = { healthy: "bg-success", mild: "bg-info", moderate: "bg-warning text-dark", severe: "bg-danger" };
    body.innerHTML = scans
      .map(
        (s) => `
      <tr>
        <td><img src="/static/uploads/${s.image}" class="thumb rounded"></td>
        <td class="small">${s.created_at}</td>
        <td>${lang === "ta" ? s.crop_ta : s.crop_en}</td>
        <td class="fw-semibold">${lang === "ta" ? s.disease_ta : s.disease_en}</td>
        <td>${s.confidence}%</td>
        <td><span class="badge ${badge[s.level]}">${t("lvl_" + s.level)}</span> ${s.healthy ? "" : s.severity + "%"}</td>
        <td><a class="btn btn-sm btn-outline-success" href="/report/${s.id}?lang=${lang}" target="_blank">${t("view")}</a></td>
      </tr>`
      )
      .join("");
  }

  // chart 1: disease counts
  const counts = {};
  diseased.forEach((s) => {
    const name = `${lang === "ta" ? s.crop_ta : s.crop_en} – ${lang === "ta" ? s.disease_ta : s.disease_en}`;
    counts[name] = (counts[name] || 0) + 1;
  });
  const top = Object.entries(counts).sort((a, b) => b[1] - a[1]).slice(0, 8);
  drawChart("chartDiseases", {
    type: "bar",
    data: { labels: top.map((x) => x[0]), datasets: [{ data: top.map((x) => x[1]), backgroundColor: "#2e7d32", borderRadius: 4 }] },
    options: { indexAxis: "y", plugins: { legend: { display: false } }, scales: { x: { ticks: { precision: 0 } } } },
  });

  // chart 2: severity levels
  const levels = ["healthy", "mild", "moderate", "severe"];
  drawChart("chartLevels", {
    type: "doughnut",
    data: {
      labels: levels.map((l) => t("lvl_" + l)),
      datasets: [{ data: levels.map((l) => scans.filter((s) => s.level === l).length), backgroundColor: ["#2e7d32", "#0dcaf0", "#ffc107", "#dc3545"] }],
    },
    options: { plugins: { legend: { position: "bottom" } } },
  });

  // chart 3: severity trend (oldest -> newest)
  const trend = [...scans].reverse();
  drawChart("chartTrend", {
    type: "line",
    data: {
      labels: trend.map((s) => s.created_at.slice(5, 16)),
      datasets: [{ data: trend.map((s) => s.severity), borderColor: "#c62828", backgroundColor: "rgba(198,40,40,.15)", fill: true, tension: 0.3 }],
    },
    options: { plugins: { legend: { display: false } }, scales: { y: { min: 0, max: 100, ticks: { callback: (v) => v + "%" } }, x: { ticks: { display: false } } } },
  });
}

function drawChart(id, config) {
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart(document.getElementById(id), config);
}

document.getElementById("clearBtn").addEventListener("click", async () => {
  if (!confirm(t("clear_confirm"))) return;
  await fetch("/api/history", { method: "DELETE" });
  loadHistory();
});

window.onLangChange = renderAll;
loadHistory();
