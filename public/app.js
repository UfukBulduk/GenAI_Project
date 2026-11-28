const map = L.map("map", {
  center: [39.2, 35],
  zoom: 6,
  minZoom: 2,
  maxZoom: 12,
  zoomControl: true,
  preferCanvas: true,
}).setView([39.2, 35], 6);

L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: "&copy; OpenStreetMap katılımcıları",
  subdomains: "abc",
  maxZoom: 20,
}).addTo(map);

const markerLayer = L.layerGroup().addTo(map);
let earthquakes = [];
let currentView = "turkey";
let minMagnitude = 0;

const listElement = document.querySelector("#quakeList");
const countElement = document.querySelector("#eventCount");
const feedTitle = document.querySelector("#feedTitle");
const mapRegion = document.querySelector("#mapRegion");
const mapSubline = document.querySelector("#mapSubline");
const updatedAt = document.querySelector("#updatedAt");
const errorBanner = document.querySelector("#errorBanner");
const alertOpenButton = document.querySelector("#alertOpenButton");
const alertDialog = document.querySelector("#alertDialog");
const alertForm = document.querySelector("#alertForm");
const alertStatus = document.querySelector("#alertStatus");

function showAlertStatus(settings, saved = false) {
  if (!settings.smtpConfigured) {
    alertStatus.textContent = saved
      ? "Ayarlar kaydedildi. E-posta gönderimi için sunucuda SMTP yapılandırması gerekli."
      : "Sunucuda SMTP yapılandırması yok. Ayarlarınızı kaydedebilirsiniz; e-posta gönderimi SMTP ayarı gerektirir.";
    alertStatus.classList.add("warning");
    return;
  }

  alertStatus.classList.remove("warning");
  alertStatus.textContent = settings.enabled
    ? `Uyarılar açık · ${settings.recipient} · M${settings.minimumMagnitude}+`
    : "E-posta uyarıları kapalı.";
}

async function loadAlertSettings() {
  try {
    const response = await fetch("/api/alerts/status");
    if (!response.ok) throw new Error("Bildirim ayarları alınamadı.");
    const settings = await response.json();
    if (!settings.alertsAvailable) {
      alertOpenButton.hidden = true;
      return;
    }

    alertOpenButton.hidden = false;
    document.querySelector("#alertEmail").value = settings.recipient;
    document.querySelector("#alertEnabled").checked = settings.enabled;
    document.querySelector("#alertMinimumMagnitude").value = String(settings.minimumMagnitude);
    showAlertStatus(settings);
  } catch (error) {
    alertStatus.textContent = error.message;
    alertStatus.classList.add("warning");
  }
}

async function saveAlertSettings(event) {
  event.preventDefault();
  const submitButton = alertForm.querySelector('[type="submit"]');
  submitButton.disabled = true;
  alertStatus.textContent = "Ayarlar kaydediliyor…";

  try {
    const response = await fetch("/api/alerts/settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        recipient: document.querySelector("#alertEmail").value,
        enabled: document.querySelector("#alertEnabled").checked,
        minimumMagnitude: Number(document.querySelector("#alertMinimumMagnitude").value),
      }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Ayarlar kaydedilemedi.");
    showAlertStatus(result, true);
  } catch (error) {
    alertStatus.textContent = error.message;
    alertStatus.classList.add("warning");
  } finally {
    submitButton.disabled = false;
  }
}

function severity(mag) {
  if (mag >= 5) return "high";
  if (mag >= 4) return "medium";
  return "low";
}

function severityColor(mag) {
  if (mag >= 5) return "#ee3d3d";
  if (mag >= 4) return "#ff7a18";
  return "#ffc928";
}

function markerSize(mag) {
  return Math.max(14, Math.min(34, 9 + mag * 3));
}

function relativeTime(timestamp) {
  if (!timestamp) return "Zaman yok";
  const seconds = Math.max(0, Math.floor((Date.now() - timestamp) / 1000));
  if (seconds < 60) return `${seconds} sn önce`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)} dk önce`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)} sa önce`;
  return `${Math.floor(seconds / 86400)} gün önce`;
}

function absoluteTime(timestamp) {
  if (!timestamp) return "--";
  return new Intl.DateTimeFormat("tr-TR", {
    timeZone: "Europe/Istanbul",
    hour: "2-digit",
    minute: "2-digit",
  }).format(timestamp);
}

function getFilteredData() {
  let data = earthquakes.filter((item) => item.mag >= minMagnitude);
  if (currentView === "turkey") data = data.filter((item) => item.country === "TR");
  return data.sort((a, b) => b.time - a.time);
}

function renderMarkers() {
  markerLayer.clearLayers();
  const data = getFilteredData();

  data.forEach((item) => {
    const size = markerSize(item.mag);
    const icon = L.divIcon({
      className: "quake-marker",
      html: `<div class="quake-marker-inner ${severity(item.mag)}" style="--size:${size}px;--color:${severityColor(item.mag)}"><b class="marker-core">${item.mag.toFixed(1)}</b></div>`,
      iconSize: [size * 2.6, size * 2.6],
      iconAnchor: [size * 1.3, size * 1.3],
    });

    const marker = L.marker([item.lat, item.lon], { icon })
      .bindTooltip(
        `<b>M${item.mag.toFixed(1)}</b> · ${escapeHtml(item.place)}<br><small>${absoluteTime(item.time)} · Derinlik ${Math.round(item.depth)} km</small>`,
        { direction: "top", offset: [0, -10], opacity: 1 }
      )
      .on("click", () => selectEvent(item.id));
    markerLayer.addLayer(marker);
  });
}

function renderList() {
  const data = getFilteredData();
  countElement.textContent = data.length;

  if (!data.length) {
    listElement.innerHTML = `<div class="loading-state">Bu filtrede deprem bulunamadı</div>`;
    return;
  }

  listElement.innerHTML = data.map((item) => `
    <article class="quake-item" data-id="${item.id}">
      <div class="magnitude" style="background:${severityColor(item.mag)}">${item.mag.toFixed(1)}</div>
      <div class="quake-main">
        <strong>${escapeHtml(item.place)}</strong>
        <span>${Math.round(item.depth)} km derinlik · ${item.source}</span>
      </div>
      <time class="quake-time">${absoluteTime(item.time)}<br>${relativeTime(item.time)}</time>
    </article>
  `).join("");

  listElement.querySelectorAll(".quake-item").forEach((row) => {
    row.addEventListener("click", () => selectEvent(row.dataset.id));
  });
}

function selectEvent(id) {
  const item = earthquakes.find((row) => row.id === id);
  if (!item) return;
  listElement.querySelectorAll(".quake-item").forEach((row) =>
    row.classList.toggle("selected", row.dataset.id === id)
  );
  map.flyTo([item.lat, item.lon], currentView === "turkey" ? 8 : 5, { duration: 0.8 });
}

function escapeHtml(value) {
  const div = document.createElement("div");
  div.textContent = value;
  return div.innerHTML;
}

async function loadEarthquakes() {
  const refreshButton = document.querySelector("#refreshButton");
  refreshButton.style.transform = "rotate(180deg)";
  refreshButton.style.transition = "transform .35s";

  try {
    const response = await fetch("/api/earthquakes");
    if (!response.ok) throw new Error("Canlı veri sunucusuna ulaşılamadı");
    const payload = await response.json();
    earthquakes = payload.data || [];
    updatedAt.textContent = new Intl.DateTimeFormat("tr-TR", {
      timeZone: "Europe/Istanbul",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    }).format(new Date(payload.updatedAt));
    document.querySelector("#kandilliState").classList.toggle("online", payload.sources.kandilli);
    document.querySelector("#usgsState").classList.toggle("online", payload.sources.usgs);
    errorBanner.hidden = true;
    renderMarkers();
    renderList();
  } catch (error) {
    errorBanner.textContent = error.message;
    errorBanner.hidden = false;
  } finally {
    setTimeout(() => { refreshButton.style.transform = "rotate(0deg)"; }, 350);
  }
}

document.querySelectorAll(".view-switch button").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".view-switch button").forEach((item) => item.classList.remove("active"));
    button.classList.add("active");
    currentView = button.dataset.view;
    feedTitle.textContent = currentView === "turkey" ? "Türkiye" : "Dünya";
    mapRegion.textContent = currentView === "turkey" ? "TÜRKİYE" : "DÜNYA";
    mapSubline.textContent = currentView === "turkey" ? "ANLIK DEPREMLER" : "SON 24 SAAT";
    if (currentView === "turkey") map.flyTo([39.2, 35], 6, { duration: 0.8 });
    else map.flyTo([25, 15], 2, { duration: 0.8 });
    renderMarkers();
    renderList();
  });
});

document.querySelectorAll(".filter").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".filter").forEach((item) => item.classList.remove("active"));
    button.classList.add("active");
    minMagnitude = Number(button.dataset.min);
    renderMarkers();
    renderList();
  });
});

document.querySelector("#refreshButton").addEventListener("click", loadEarthquakes);
alertOpenButton.addEventListener("click", () => alertDialog.showModal());
document.querySelector("#closeAlertDialog").addEventListener("click", () => alertDialog.close());
document.querySelector("#cancelAlertSettings").addEventListener("click", () => alertDialog.close());
alertForm.addEventListener("submit", saveAlertSettings);

loadEarthquakes();
loadAlertSettings();
setInterval(loadEarthquakes, 60000);

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch((error) => {
    console.warn("Çevrimdışı uygulama desteği başlatılamadı:", error);
  });
}
