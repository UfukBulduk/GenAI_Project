const map = L.map("map", {
  center: [39.2, 35],
  zoom: 6,
  minZoom: 2,
  maxZoom: 12,
  zoomControl: true,
  preferCanvas: true,
}).setView([39.2, 35], 6);

const API_BASE_URL = (window.__EARTHQUAKE_API_BASE_URL__ || "").replace(/\/$/, "");
function apiUrl(path) {
  return `${API_BASE_URL}${path}`;
}

L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: "&copy; OpenStreetMap contributors",
  subdomains: "abc",
  maxZoom: 20,
}).addTo(map);

const markerLayer = L.layerGroup().addTo(map);
let earthquakes = [];
let currentView = "turkey";
let minMagnitude = 0;
function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  const isDark = theme === "dark";
  document.querySelector('meta[name="theme-color"]')?.setAttribute(
    "content",
    isDark ? "#11181d" : "#f8fafb"
  );
}

const LANGUAGE_STORAGE_KEY = "earthquake-language";
const translations = {
  tr: {
    live: "CANLI AKIŞ",
    mapView: "Harita görünümü",
    latest: "SON HAREKETLER",
    turkey: "Türkiye",
    world: "Dünya",
    turkeyRegion: "TÜRKİYE",
    worldRegion: "DÜNYA",
    liveEvents: "ANLIK DEPREMLER",
    last24: "SON 24 SAAT",
    magnitudeFilter: "Büyüklük filtresi",
    all: "Tümü",
    loading: "Canlı veriler yükleniyor",
    sources: "Kaynaklar",
    mapAria: "Deprem haritası",
    alertButton: "Bildirimi Aç",
    alertTitle: "BİLDİRİM AYARLARI",
    alertHeading: "Yakınımdaki depremler",
    alertIntro: "Konumunuza en fazla 50 km uzaklıkta olan seçilen büyüklükteki yeni depremleri bildirim olarak alın.",
    locationMissing: "Konum alınmadı",
    locationRequest: "Konum izni cihazınızda istenir.",
    locationSelected: "Konum seçildi",
    locate: "Konumu Al",
    threshold: "Bildirim büyüklük eşiği",
    radiusHint: "“+” işareti, seçilen büyüklükteki ve üzerindeki depremleri kapsar.",
    notifyToggle: "Yakın deprem bildirimlerini aç",
    notifyHint: "Uygulama açıkken deprem akışı dakikada bir kontrol edilir.",
    cancel: "Vazgeç",
    save: "Ayarları kaydet",
    account: "HESAP",
    accountCreate: "Hesap oluştur",
    accountIntro: "E-posta ve şifrenizle hesap oluşturun. Sonra doğrulama e-postasını onaylayın.",
    email: "E-posta adresi",
    password: "Şifre",
    login: "Giriş yap",
    verificationCode: "Doğrulama kodu",
    verificationTitle: "E-posta doğrulama",
    verificationIntro: "Mail adresinize gelen 6 haneli kodu girin.",
    verify: "Doğrula",
    verificationNote: "Hesabınıza gelen doğrulama mailindeki 6 haneli kodu yukarıdaki kutulara girip hesabınızı doğrulamazsanız hesabınız aktif olmaz.",
    accountAria: "Hesabım",
    refresh: "Verileri yenile",
    close: "Kapat",
    brandName: "Deprem Gözlem Merkezi",
    turkeyAria: "Türkiye deprem haritası",
    worldAria: "Dünya deprem haritası",
    filtersAria: "Büyüklük filtresi",
    alertButtonTitle: "Konum bildirimlerini ayarla",
    refreshTitle: "Verileri yenile",
    dialogNote: "Konum ve tercihler yalnızca bu cihazda saklanır. iPhone/iPad'de sürekli bildirim için uygulama ana ekrana eklenmeli ve bildirim izni verilmelidir.",
    locationDevice: "Cihaz konumum",
    radius: "yarıçap",
    noTime: "Zaman yok",
    depth: "derinlik",
    noQuakes: "Bu filtrede deprem bulunamadı",
    browserNoGeolocation: "Bu tarayıcı konum bilgisini desteklemiyor.",
    gettingLocation: "Konum alınıyor…",
    locationSaved: "Konum kaydedildi. Bildirimleri açabilirsiniz.",
    locationDenied: "Konum izni verilmedi.",
    locationUnavailable: "Konum bilgisi alınamadı.",
    locationTimeout: "Konum isteği zaman aşımına uğradı.",
    notificationDenied: "Bildirim izni verilmedi.",
    notificationsUnavailable: "Bu tarayıcı bildirimleri desteklemiyor.",
    deviceTokenPending: "Cihaz anahtarı henüz oluşturulmadı. Birkaç saniye sonra tekrar deneyin.",
    apnsPending: "Cihaz kaydedildi; sunucuda APNs anahtarı bekleniyor.",
    missingLocation: "Önce cihaz konumunu alın.",
    liveUnavailable: "Canlı veri sunucusuna ulaşılamadı",
    accountError: "Hesap işlemi tamamlanamadı.",
    accountIntroLogin: "E-posta adresinizi ve şifrenizi girerek hesabınıza giriş yapın.",
    verificationSentStatus: "Doğrulama kodu mail adresinize gönderildi.",
    loginSuccess: "Giriş başarılı.",
    processing: "İşlem gerçekleştiriliyor…",
    loggedInAs: "Girişli hesap",
    sources: "Kaynaklar",
    liveStatus: "Yakın deprem bildirimleri kapalı.",
    openAlerts: "Bildirimler açık",
    alertsOn: "Bildirimler açık",
    alertsOff: "Yakın deprem bildirimleri kapalı.",
  },
  en: {
    live: "LIVE FEED",
    mapView: "Map view",
    latest: "LATEST MOVEMENTS",
    turkey: "Turkey",
    world: "World",
    turkeyRegion: "TURKEY",
    worldRegion: "WORLD",
    liveEvents: "LIVE EARTHQUAKES",
    last24: "LAST 24 HOURS",
    magnitudeFilter: "Magnitude filter",
    all: "All",
    loading: "Loading live data",
    sources: "Sources",
    mapAria: "Earthquake map",
    alertButton: "Enable Alerts",
    alertTitle: "NOTIFICATION SETTINGS",
    alertHeading: "Earthquakes near you",
    alertIntro: "Receive alerts for earthquakes of your selected magnitude that occur within 50 km of your location.",
    locationMissing: "Location not set",
    locationRequest: "Location permission will be requested on your device.",
    locationSelected: "Location selected",
    locate: "Use Location",
    threshold: "Notification magnitude",
    radiusHint: "The “+” sign includes the selected magnitude and above.",
    notifyToggle: "Enable nearby earthquake alerts",
    notifyHint: "Earthquakes are checked every minute while the app is open.",
    cancel: "Cancel",
    save: "Save Settings",
    account: "ACCOUNT",
    accountCreate: "Create account",
    accountIntro: "Create an account with your email and password. Then verify your email.",
    email: "Email address",
    password: "Password",
    login: "Log in",
    verificationCode: "Verification code",
    verificationTitle: "Email verification",
    verificationIntro: "Enter the 6-digit code sent to your email.",
    verify: "Verify",
    verificationNote: "Enter the 6-digit code from the verification email in the boxes above. Your account will remain inactive until you verify it.",
    accountAria: "My account",
    refresh: "Refresh data",
    close: "Close",
    brandName: "Earthquake Observation Center",
    turkeyAria: "Earthquake map of Turkey",
    worldAria: "World earthquake map",
    filtersAria: "Magnitude filter",
    alertButtonTitle: "Configure location alerts",
    refreshTitle: "Refresh data",
    dialogNote: "Your location and preferences are stored only on this device. On iPhone/iPad, add the app to your Home Screen and allow notifications to receive alerts.",
    locationDevice: "My device location",
    radius: "radius",
    noTime: "Time unavailable",
    depth: "depth",
    noQuakes: "No earthquakes match this filter",
    browserNoGeolocation: "This browser does not support location.",
    gettingLocation: "Getting location…",
    locationSaved: "Location saved. You can enable alerts.",
    locationDenied: "Location permission was denied.",
    locationUnavailable: "Unable to get your location.",
    locationTimeout: "The location request timed out.",
    notificationDenied: "Notification permission was denied.",
    notificationsUnavailable: "This browser does not support notifications.",
    deviceTokenPending: "The device token is not ready yet. Please try again in a few seconds.",
    apnsPending: "Device registered; waiting for the APNs key on the server.",
    missingLocation: "Get your device location first.",
    liveUnavailable: "Could not reach the live data server",
    accountError: "The account request could not be completed.",
    accountIntroLogin: "Enter your email address and password to log in.",
    verificationSentStatus: "A verification code was sent to your email.",
    loginSuccess: "Login successful.",
    processing: "Processing…",
    loggedInAs: "Signed in as",
    sources: "Sources",
    liveStatus: "Nearby earthquake alerts are off.",
    openAlerts: "Alerts on",
    alertsOn: "Alerts on",
    alertsOff: "Nearby earthquake alerts are off.",
  },
};

const accountErrorTranslations = {
  "Geçerli bir e-posta adresi girin.": "Enter a valid email address.",
  "Şifre en az 8 karakter olmalıdır.": "Password must be at least 8 characters.",
  "Bu e-posta adresiyle zaten kayıtlı bir hesap var.": "An account with this email address already exists.",
  "Doğrulama bağlantısı geçersiz veya süresi dolmuş.": "The verification link is invalid or has expired.",
  "Doğrulama kodu 6 rakam olmalıdır.": "The verification code must contain 6 digits.",
  "Bu e-posta adresi için hesap bulunamadı.": "No account was found for this email address.",
  "Doğrulama kodunun süresi dolmuş.": "The verification code has expired.",
  "Doğrulama kodu hatalı.": "The verification code is incorrect.",
  "E-posta veya şifre hatalı.": "The email or password is incorrect.",
  "Hesabınızı doğrulamak için e-posta kutunuzu kontrol edin.": "Check your email to verify your account.",
  "E-posta ve şifre gerekli.": "Email and password are required.",
  "E-posta ve doğrulama kodu gerekli.": "Email and verification code are required.",
  "Oturum anahtarı gerekli.": "A session token is required.",
  "SMTP yapılandırması olmadığı için doğrulama e-postası gönderilemedi.": "The verification email could not be sent because SMTP is not configured.",
  "APNs sunucu anahtarı yapılandırılmamış.": "The APNs server key is not configured.",
};

function localizedAccountError(message) {
  return currentLanguage === "en" ? (accountErrorTranslations[message] || message) : message;
}

let currentLanguage = localStorage.getItem(LANGUAGE_STORAGE_KEY)
  || (navigator.language?.toLower?.().startsWith("tr") ? "tr" : "en");

function applyLanguage(language) {
  currentLanguage = language === "en" ? "en" : "tr";
  localStorage.setItem(LANGUAGE_STORAGE_KEY, currentLanguage);
  document.documentElement.lang = currentLanguage;
  document.querySelectorAll(".language-button").forEach((button) => {
    button.classList.toggle("active", button.dataset.language === currentLanguage);
  });
  document.title = currentLanguage === "tr" ? "Deprem Gözlem Merkezi" : "Earthquake Observation Center";
  const textMap = {
    ".live-status": "live",
    ".panel-heading .eyebrow": "latest",
    ".brand small": "brandName",
    ".source-footer > span": "sources",
    "#accountVerificationNote": "verificationNote",
    ".account-dialog .eyebrow": "account",
    "#alertDialog .eyebrow": "alertTitle",
    "#alertDialog h2": "alertHeading",
    "#alertDialog .dialog-intro": "alertIntro",
    ".magnitude-setting small": "radiusHint",
    ".toggle-row strong": "notifyToggle",
    ".toggle-row small": "notifyHint",
    "#cancelAlertSettings": "cancel",
    "#alertForm [type='submit']": "save",
    ".alert-dialog .dialog-note": "dialogNote",
  };
  Object.entries(textMap).forEach(([selector, key]) => {
    document.querySelectorAll(selector).forEach((element) => {
      element.textContent = translations[currentLanguage][key];
    });
  });
  document.querySelector(".alert-button-label").textContent = translations[currentLanguage].alertButton;
  document.querySelector("#accountOpenButton").setAttribute("aria-label", translations[currentLanguage].accountAria);
  document.querySelector("#accountOpenButton").title = translations[currentLanguage].accountAria;
  document.querySelector("#refreshButton").setAttribute("aria-label", translations[currentLanguage].refresh);
  document.querySelector("#refreshButton").title = translations[currentLanguage].refreshTitle;
  document.querySelector(".view-switch").setAttribute("aria-label", translations[currentLanguage].mapView);
  document.querySelector('[data-view="turkey"]').setAttribute("aria-label", translations[currentLanguage].turkeyAria);
  document.querySelector('[data-view="world"]').setAttribute("aria-label", translations[currentLanguage].worldAria);
  document.querySelector(".filters").setAttribute("aria-label", translations[currentLanguage].filtersAria);
  document.querySelector(".map-wrap").setAttribute("aria-label", translations[currentLanguage].mapAria);
  document.querySelector("#alertOpenButton").title = translations[currentLanguage].alertButtonTitle;
  document.querySelector("#alertOpenButton").setAttribute("aria-label", translations[currentLanguage].alertButtonTitle);
  document.querySelector("#closeAlertDialog").setAttribute("aria-label", translations[currentLanguage].close);
  document.querySelector("#closeAccountDialog").setAttribute("aria-label", translations[currentLanguage].close);
  document.querySelector(".language-switch").setAttribute("aria-label", currentLanguage === "tr" ? "Dil seçimi" : "Language selection");
  document.querySelector("#accountEmail").previousElementSibling.textContent = translations[currentLanguage].email;
  document.querySelector("#accountPassword").previousElementSibling.textContent = translations[currentLanguage].password;
  document.querySelector("#verificationFields .setting-label").textContent = translations[currentLanguage].verificationCode;
  document.querySelectorAll(".verification-code-box").forEach((box, index) => {
    box.setAttribute("aria-label", currentLanguage === "tr" ? `Kod ${index + 1}. rakam` : `Code digit ${index + 1}`);
  });
  document.querySelector("#locationLabel").textContent = alertSettings.latitude === null ? translations[currentLanguage].locationMissing : translations[currentLanguage].locationSelected;
  updateLocationLabel();
  document.querySelector("#locateButton").textContent = translations[currentLanguage].locate;
  document.querySelector('label[for="alertMinimumMagnitude"]').textContent = translations[currentLanguage].threshold;
  document.querySelectorAll(".filter").forEach((button) => {
    if (button.dataset.min === "0") button.textContent = translations[currentLanguage].all;
  });
  document.querySelector("#kandilliState").setAttribute("aria-label", "Kandilli");
  document.querySelector("#usgsState").setAttribute("aria-label", "USGS");
  document.querySelector("#alertStatus").textContent = alertSettings.enabled
    ? `${translations[currentLanguage].alertsOn} · M${alertSettings.minimumMagnitude}+ · 50 km`
    : translations[currentLanguage].alertsOff;
  document.querySelector("#mapRegion").textContent = currentView === "turkey" ? translations[currentLanguage].turkeyRegion : translations[currentLanguage].worldRegion;
  document.querySelector("#mapSubline").textContent = currentView === "turkey" ? translations[currentLanguage].liveEvents : translations[currentLanguage].last24;
  feedTitle.textContent = currentView === "turkey" ? translations[currentLanguage].turkey : translations[currentLanguage].world;
  document.querySelector("#accountModeButton").textContent = accountMode === "register" ? translations[currentLanguage].login : translations[currentLanguage].accountCreate;
  if (accountMode === "register") {
    document.querySelector("#accountTitle").textContent = translations[currentLanguage].accountCreate;
    document.querySelector("#accountIntro").textContent = translations[currentLanguage].accountIntro;
    document.querySelector("#accountSubmitButton").textContent = translations[currentLanguage].accountCreate;
  }
  setAccountMode(accountMode);
  renderMarkers();
  renderList();
}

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
const ALERT_STORAGE_KEY = "earthquake-nearby-alerts";
const NOTIFIED_STORAGE_KEY = "earthquake-notified-ids";
let alertSettings = loadAlertSettings();

function loadAlertSettings() {
  const defaults = { enabled: false, minimumMagnitude: 3, latitude: null, longitude: null, locationName: "" };
  try {
    return { ...defaults, ...JSON.parse(localStorage.getItem(ALERT_STORAGE_KEY) || "{}") };
  } catch {
    return defaults;
  }
}

function persistAlertSettings() {
  localStorage.setItem(ALERT_STORAGE_KEY, JSON.stringify(alertSettings));
}

function haversineDistanceKm(lat1, lon1, lat2, lon2) {
  const earthRadiusKm = 6371;
  const toRadians = (degrees) => degrees * Math.PI / 180;
  const latitudeDelta = toRadians(lat2 - lat1);
  const longitudeDelta = toRadians(lon2 - lon1);
  const a = Math.sin(latitudeDelta / 2) ** 2
    + Math.cos(toRadians(lat1)) * Math.cos(toRadians(lat2))
    * Math.sin(longitudeDelta / 2) ** 2;
  return earthRadiusKm * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

function showAlertStatus(message, warning = false) {
  alertStatus.textContent = message;
  alertStatus.classList.toggle("warning", warning);
}

function updateLocationLabel() {
  const locationLabel = document.querySelector("#locationLabel");
  const locationDetail = document.querySelector("#locationDetail");
  if (alertSettings.latitude !== null && alertSettings.longitude !== null) {
    locationLabel.textContent = alertSettings.locationName
      ? translations[currentLanguage].locationDevice
      : translations[currentLanguage].locationSelected;
    locationDetail.textContent = `${alertSettings.latitude.toFixed(4)}, ${alertSettings.longitude.toFixed(4)} · 50 km ${translations[currentLanguage].radius}`;
  } else {
    locationLabel.textContent = translations[currentLanguage].locationMissing;
    locationDetail.textContent = translations[currentLanguage].locationRequest;
  }
}

function requestLocation() {
  if (!navigator.geolocation) {
    showAlertStatus(translations[currentLanguage].browserNoGeolocation, true);
    return;
  }
  showAlertStatus(translations[currentLanguage].gettingLocation);
  navigator.geolocation.getCurrentPosition(
    (position) => {
      alertSettings.latitude = position.coords.latitude;
      alertSettings.longitude = position.coords.longitude;
      alertSettings.locationName = "Cihaz konumum";
      persistAlertSettings();
      updateLocationLabel();
      showAlertStatus(translations[currentLanguage].locationSaved);
    },
    (error) => {
      const messages = {
        1: translations[currentLanguage].locationDenied,
        2: translations[currentLanguage].locationUnavailable,
        3: translations[currentLanguage].locationTimeout,
      };
      showAlertStatus(messages[error.code] || translations[currentLanguage].locationMissing, true);
    },
    { enableHighAccuracy: true, timeout: 12000, maximumAge: 300000 }
  );
}

async function requestNotificationPermission() {
  const pushRegistration = window.Capacitor?.Plugins?.PushRegistration;
  if (pushRegistration) {
    const result = await pushRegistration.requestPermission();
    if (!result.granted) {
      showAlertStatus(translations[currentLanguage].notificationDenied, true);
      return false;
    }
    return true;
  }
  if (!("Notification" in window)) {
    showAlertStatus(translations[currentLanguage].notificationsUnavailable, true);
    return false;
  }
  const permission = Notification.permission === "granted"
    ? "granted"
    : await Notification.requestPermission();
  if (permission !== "granted") {
    showAlertStatus(translations[currentLanguage].notificationDenied, true);
    return false;
  }
  return true;
}

async function syncNativePushRegistration() {
  const pushRegistration = window.Capacitor?.Plugins?.PushRegistration;
  if (!pushRegistration) return;

  try {
    if (!alertSettings.enabled) {
      const tokenResult = await pushRegistration.getToken();
      if (tokenResult.token) {
        await fetch(apiUrl("/api/push/unregister"), {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ deviceToken: tokenResult.token }),
        });
      }
      return;
    }

    let tokenResult = await pushRegistration.getToken();
    for (let attempt = 0; !tokenResult.token && attempt < 8; attempt += 1) {
      await new Promise((resolve) => setTimeout(resolve, 500));
      tokenResult = await pushRegistration.getToken();
    }
    if (!tokenResult.token) {
      showAlertStatus(translations[currentLanguage].deviceTokenPending, true);
      return;
    }
    const response = await fetch(apiUrl("/api/push/register"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        deviceToken: tokenResult.token,
        latitude: alertSettings.latitude,
        longitude: alertSettings.longitude,
        minimumMagnitude: alertSettings.minimumMagnitude,
        enabled: true,
        language: currentLanguage,
      }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || translations[currentLanguage].accountError);
    if (!result.apnsConfigured) {
      showAlertStatus(translations[currentLanguage].apnsPending, true);
    }
  } catch (error) {
    showAlertStatus(localizedAccountError(error.message || translations[currentLanguage].accountError), true);
  }
}

async function saveAlertSettings(event) {
  event.preventDefault();
  const submitButton = alertForm.querySelector('[type="submit"]');
  submitButton.disabled = true;
  alertSettings.minimumMagnitude = Number(document.querySelector("#alertMinimumMagnitude").value);
  alertSettings.enabled = document.querySelector("#alertEnabled").checked;

  if (alertSettings.enabled) {
    if (alertSettings.latitude === null || alertSettings.longitude === null) {
      showAlertStatus(translations[currentLanguage].missingLocation, true);
      submitButton.disabled = false;
      return;
    }
    if (!(await requestNotificationPermission())) {
      alertSettings.enabled = false;
    }
  }
  persistAlertSettings();
  await syncNativePushRegistration();
  showAlertStatus(alertSettings.enabled
    ? `${translations[currentLanguage].alertsOn} · M${alertSettings.minimumMagnitude}+ · 50 km`
    : translations[currentLanguage].alertsOff);
  submitButton.disabled = false;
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
  if (!timestamp) return translations[currentLanguage].noTime;
  const seconds = Math.max(0, Math.floor((Date.now() - timestamp) / 1000));
  if (currentLanguage === "en") {
    if (seconds < 60) return `${seconds}s ago`;
    if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
    if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`;
    return `${Math.floor(seconds / 86400)}d ago`;
  }
  if (seconds < 60) return `${seconds} sn önce`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)} dk önce`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)} sa önce`;
  return `${Math.floor(seconds / 86400)} gün önce`;
}

function absoluteTime(timestamp) {
  if (!timestamp) return "--";
  return new Intl.DateTimeFormat(currentLanguage === "tr" ? "tr-TR" : "en-GB", {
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
        `<b>M${item.mag.toFixed(1)}</b> · ${escapeHtml(item.place)}<br><small>${absoluteTime(item.time)} · ${translations[currentLanguage].depth} ${Math.round(item.depth)} km</small>`,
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
    listElement.innerHTML = `<div class="loading-state">${translations[currentLanguage].noQuakes}</div>`;
    return;
  }

  listElement.innerHTML = data.map((item) => `
    <article class="quake-item" data-id="${item.id}">
      <div class="magnitude" style="background:${severityColor(item.mag)}">M${item.mag.toFixed(1)}</div>
      <div class="quake-main">
        <strong>${escapeHtml(item.place)}</strong>
        <span class="quake-details"><b class="quake-source">${escapeHtml(item.source)}</b> · ${Math.round(item.depth)} km ${translations[currentLanguage].depth} · ${item.lat.toFixed(2)}°, ${item.lon.toFixed(2)}°</span>
      </div>
      <time class="quake-time"><strong>${absoluteTime(item.time)}</strong><span>${relativeTime(item.time)}</span></time>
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

async function notifyNearbyEvents(items) {
  if (!alertSettings.enabled
    || alertSettings.latitude === null
    || alertSettings.longitude === null
    || !("Notification" in window)
    || Notification.permission !== "granted") return;

  let notifiedIds = [];
  try {
    notifiedIds = JSON.parse(localStorage.getItem(NOTIFIED_STORAGE_KEY) || "[]");
  } catch {
    notifiedIds = [];
  }
  const notified = new Set(notifiedIds);

  for (const item of items) {
    if (item.mag < alertSettings.minimumMagnitude || notified.has(item.id)) continue;
    const distance = haversineDistanceKm(
      alertSettings.latitude,
      alertSettings.longitude,
      item.lat,
      item.lon
    );
    if (distance > 50) continue;

    const options = {
      body: currentLanguage === "tr"
        ? `${item.place} · ${distance.toFixed(1)} km uzaklık · ${Math.round(item.depth)} km derinlik`
        : `${item.place} · ${distance.toFixed(1)} km away · ${Math.round(item.depth)} km deep`,
      icon: "/icon-192.png",
      badge: "/icon-192.png",
      tag: item.id,
    };
    if (navigator.serviceWorker?.controller) {
      const registration = await navigator.serviceWorker.ready;
      await registration.showNotification(
        currentLanguage === "tr" ? `Yeni deprem · M${item.mag.toFixed(1)}` : `New earthquake · M${item.mag.toFixed(1)}`,
        options
      );
    } else {
      new Notification(
        currentLanguage === "tr" ? `Yeni deprem · M${item.mag.toFixed(1)}` : `New earthquake · M${item.mag.toFixed(1)}`,
        options
      );
    }
    notified.add(item.id);
  }

  localStorage.setItem(NOTIFIED_STORAGE_KEY, JSON.stringify([...notified].slice(-500)));
}

async function loadEarthquakes() {
  const refreshButton = document.querySelector("#refreshButton");
  refreshButton.style.transform = "rotate(180deg)";
  refreshButton.style.transition = "transform .35s";

  try {
    const response = await fetch(apiUrl("/api/earthquakes"));
    if (!response.ok) throw new Error(translations[currentLanguage].liveUnavailable);
    const payload = await response.json();
    earthquakes = payload.data || [];
    updatedAt.textContent = new Intl.DateTimeFormat(currentLanguage === "tr" ? "tr-TR" : "en-GB", {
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
    notifyNearbyEvents(earthquakes);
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
    feedTitle.textContent = currentView === "turkey" ? translations[currentLanguage].turkey : translations[currentLanguage].world;
    mapRegion.textContent = currentView === "turkey" ? translations[currentLanguage].turkeyRegion : translations[currentLanguage].worldRegion;
    mapSubline.textContent = currentView === "turkey" ? translations[currentLanguage].liveEvents : translations[currentLanguage].last24;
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
document.querySelector("#locateButton").addEventListener("click", requestLocation);
alertForm.addEventListener("submit", saveAlertSettings);

function themeByLocalTime() {
  const hour = new Date().getHours();
  return hour >= 7 && hour < 19 ? "light" : "dark";
}

function applyScheduledTheme() {
  applyTheme(themeByLocalTime());
}

applyScheduledTheme();
setInterval(applyScheduledTheme, 60 * 1000);

const accountDialog = document.querySelector("#accountDialog");
const accountForm = document.querySelector("#accountForm");
const accountStatus = document.querySelector("#accountStatus");
const accountModeButton = document.querySelector("#accountModeButton");
const accountSubmitButton = document.querySelector("#accountSubmitButton");
const accountTitle = document.querySelector("#accountTitle");
const accountIntro = document.querySelector("#accountIntro");
const accountPassword = document.querySelector("#accountPassword");
let accountMode = "register";
let pendingVerificationEmail = "";

function setAccountMode(mode) {
  accountMode = mode;
  const emailInput = document.querySelector("#accountEmail");
  const passwordInput = document.querySelector("#accountPassword");
  const emailLabel = emailInput.previousElementSibling;
  const passwordLabel = passwordInput.previousElementSibling;
  const verificationFields = document.querySelector("#verificationFields");
  const closeButton = document.querySelector("#closeAccountDialog");
  if (closeButton) closeButton.hidden = mode === "register" || mode === "verify";

  if (mode === "verify") {
    accountTitle.textContent = translations[currentLanguage].verificationTitle;
    accountIntro.textContent = translations[currentLanguage].verificationIntro;
    emailInput.hidden = true;
    passwordInput.hidden = true;
    if (emailLabel) emailLabel.hidden = true;
    if (passwordLabel) passwordLabel.hidden = true;
    verificationFields.hidden = false;
    accountModeButton.hidden = true;
    accountSubmitButton.textContent = translations[currentLanguage].verify;
    const verificationBoxes = document.querySelectorAll(".verification-code-box");
    verificationBoxes.forEach((box) => { box.value = ""; });
    verificationBoxes[0]?.focus();
    accountStatus.textContent = translations[currentLanguage].verificationSentStatus;
    accountStatus.classList.remove("warning");
    return;
  }

  emailInput.hidden = false;
  passwordInput.hidden = false;
  if (emailLabel) emailLabel.hidden = false;
  if (passwordLabel) passwordLabel.hidden = false;
  verificationFields.hidden = true;
  accountModeButton.hidden = false;

  if (mode === "login") {
    accountTitle.textContent = translations[currentLanguage].login;
    accountIntro.textContent = translations[currentLanguage].accountIntroLogin;
    accountModeButton.textContent = translations[currentLanguage].accountCreate;
    accountSubmitButton.textContent = translations[currentLanguage].login;
    accountPassword.autocomplete = "current-password";
  } else {
    accountTitle.textContent = translations[currentLanguage].accountCreate;
    accountIntro.textContent = translations[currentLanguage].accountIntro;
    accountModeButton.textContent = translations[currentLanguage].login;
    accountSubmitButton.textContent = translations[currentLanguage].accountCreate;
    accountPassword.autocomplete = "new-password";
  }
  accountStatus.textContent = "";
  accountStatus.classList.remove("warning");
}

function showAccountToast(message) {
  const existingToast = document.querySelector("#accountToast");
  if (existingToast) existingToast.remove();

  const toast = document.createElement("div");
  toast.id = "accountToast";
  toast.className = "account-toast";
  toast.setAttribute("role", "status");
  toast.innerHTML = `<span aria-hidden="true">✓</span><p>${escapeHtml(message)}</p>`;
  document.body.appendChild(toast);

  requestAnimationFrame(() => toast.classList.add("visible"));
  window.setTimeout(() => {
    toast.classList.remove("visible");
    window.setTimeout(() => toast.remove(), 250);
  }, 4800);
}

async function submitAccount(event) {
  event.preventDefault();
  const submitButton = accountSubmitButton;
  submitButton.disabled = true;
  accountStatus.textContent = translations[currentLanguage].processing;
  accountStatus.classList.remove("warning");

  try {
    const endpoint = accountMode === "register"
      ? "/api/account/register"
      : accountMode === "verify"
        ? "/api/account/verify-code"
        : "/api/account/login";
    const body = accountMode === "verify"
      ? {
          email: pendingVerificationEmail,
          code: [...document.querySelectorAll(".verification-code-box")]
            .map((box) => box.value)
            .join(""),
        }
      : {
          email: document.querySelector("#accountEmail").value,
          password: accountPassword.value,
          language: currentLanguage,
        };
    const response = await fetch(apiUrl(endpoint), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || translations[currentLanguage].accountError);

    if (accountMode === "register") {
      pendingVerificationEmail = result.email;
      accountStatus.classList.toggle("warning", !result.emailSent);
      accountStatus.textContent = currentLanguage === "tr"
        ? (result.emailSent
          ? "Doğrulama e-postası gönderildi. Maildeki 6 haneli kodu girin."
          : "Hesap oluşturuldu, ancak SMTP yapılandırması olmadığı için doğrulama e-postası gönderilemedi.")
        : (result.emailSent
          ? "Verification email sent. Enter the 6-digit code."
          : "Account created, but the verification email could not be sent because SMTP is not configured.");
      showAccountToast(currentLanguage === "tr"
        ? (result.emailSent
          ? "Hesap oluşturuldu. E-posta kutunuza gelen 6 haneli kodu girin."
          : "Hesap oluşturuldu. Doğrulama e-postası henüz gönderilemedi.")
        : (result.emailSent
          ? "Account created. Enter the 6-digit code from your email."
          : "Account created. The verification email could not be sent yet."));
      setAccountMode("verify");
      if (!result.emailSent) {
        accountStatus.classList.add("warning");
        accountStatus.textContent = currentLanguage === "tr"
          ? "Hesap oluşturuldu, ancak SMTP yapılandırması olmadığı için doğrulama e-postası gönderilemedi."
          : "Account created, but the verification email could not be sent because SMTP is not configured.";
      }
      return;
    }

    if (accountMode === "verify") {
      accountStatus.textContent = currentLanguage === "tr"
        ? "E-posta doğrulandı. Şimdi giriş yapabilirsiniz."
        : "Email verified. You can now log in.";
      showAccountToast(currentLanguage === "tr"
        ? "E-posta doğrulandı. Giriş yapabilirsiniz."
        : "Email verified. You can now log in.");
      document.querySelector("#accountEmail").value = pendingVerificationEmail;
      setAccountMode("login");
      return;
    }

    localStorage.setItem("earthquake-session-token", result.sessionToken);
    accountStatus.textContent = translations[currentLanguage].loginSuccess;
    setTimeout(() => accountDialog.close(), 600);
  } catch (error) {
    accountStatus.textContent = localizedAccountError(error.message || translations[currentLanguage].accountError);
    accountStatus.classList.add("warning");
  } finally {
    submitButton.disabled = false;
  }
}

document.querySelector("#accountOpenButton").addEventListener("click", () => {
  setAccountMode("register");
  accountDialog.showModal();
});
document.querySelector("#closeAccountDialog").addEventListener("click", () => accountDialog.close());
accountDialog.addEventListener("cancel", (event) => {
  if (accountMode === "register" || accountMode === "verify") {
    event.preventDefault();
  }
});
accountModeButton.addEventListener("click", () => setAccountMode(accountMode === "register" ? "login" : "register"));
accountForm.addEventListener("submit", submitAccount);

const verificationBoxes = document.querySelectorAll(".verification-code-box");
verificationBoxes.forEach((box, index) => {
  box.addEventListener("input", () => {
    box.value = box.value.replace(/\D/g, "").slice(-1);
    if (box.value && index < verificationBoxes.length - 1) {
      verificationBoxes[index + 1].focus();
    }
  });
  box.addEventListener("keydown", (event) => {
    if (event.key === "Backspace" && !box.value && index > 0) {
      verificationBoxes[index - 1].focus();
    }
  });
  box.addEventListener("paste", (event) => {
    event.preventDefault();
    const digits = (event.clipboardData?.getData("text") || "").replace(/\D/g, "").slice(0, 6);
    digits.split("").forEach((digit, digitIndex) => {
      if (verificationBoxes[digitIndex]) verificationBoxes[digitIndex].value = digit;
    });
    verificationBoxes[Math.min(digits.length, 5)]?.focus();
  });
});

async function restoreAccountSession() {
  const sessionToken = localStorage.getItem("earthquake-session-token");
  if (!sessionToken) {
    setTimeout(() => {
      if (!accountDialog.open) accountDialog.showModal();
    }, 350);
    return;
  }
  try {
    const response = await fetch(apiUrl("/api/account/session"), {
      headers: { Authorization: `Bearer ${sessionToken}` },
    });
    const result = await response.json();
    if (!result.authenticated) {
      localStorage.removeItem("earthquake-session-token");
      setTimeout(() => accountDialog.showModal(), 350);
    } else {
      accountStatus.textContent = `${translations[currentLanguage].loggedInAs}: ${result.session.email}`;
    }
  } catch {
    // The app remains usable while account session verification is unavailable.
  }
}

document.querySelector("#alertEnabled").checked = alertSettings.enabled;
document.querySelector("#alertMinimumMagnitude").value = String(alertSettings.minimumMagnitude);
document.querySelectorAll(".language-button").forEach((button) => {
  button.addEventListener("click", () => applyLanguage(button.dataset.language));
});
applyLanguage(currentLanguage);
updateLocationLabel();
showAlertStatus(alertSettings.enabled
  ? `${translations[currentLanguage].alertsOn} · M${alertSettings.minimumMagnitude}+ · 50 km`
  : translations[currentLanguage].alertsOff);

restoreAccountSession();
loadEarthquakes();
setInterval(loadEarthquakes, 60000);

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch((error) => {
    console.warn("Çevrimdışı uygulama desteği başlatılamadı:", error);
  });
}
