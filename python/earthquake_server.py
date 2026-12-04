"""Canlı deprem verilerini toplayan ve yerel web arayüzünü sunan HTTP sunucusu."""

from __future__ import annotations

import json
import os
import re
import smtplib
import threading
import math
import hashlib
import secrets
import hmac
import base64
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.message import EmailMessage
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from time import time
from typing import Callable
from urllib.parse import parse_qs, urlsplit

from apns_push import APNsSender, PushRegistrationStore


KANDILLI_URL = "https://api.orhanaydogdu.com.tr/deprem/kandilli/live"
USGS_URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
PUBLIC_DIRECTORY = PROJECT_ROOT / "public"
ALERT_SETTINGS_PATH = PROJECT_ROOT / ".local-data" / "alert-settings.json"
DEFAULT_RECIPIENT = ""
ALERT_MINIMUM_MAGNITUDE = 5.0
ALERT_MINIMUM_MAGNITUDE_OPTIONS = (3.0, 4.0, 5.0)
ALERT_POLL_INTERVAL_SECONDS = 60
ALERT_FRESHNESS_MILLISECONDS = 15 * 60 * 1000
EARTHQUAKE_CACHE_TTL_SECONDS = 45
APNS_DEVICES_PATH = PROJECT_ROOT / ".local-data" / "push-devices.json"
ACCOUNT_STORE_PATH = PROJECT_ROOT / ".local-data" / "accounts.json"
WEB_PORT = 3000
MOBILE_PORT = 3001
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def within_turkey(latitude: float, longitude: float) -> bool:
    """Kabaca Türkiye sınırlarındaki koordinatları belirler."""
    return 35.7 <= latitude <= 42.2 and 25.5 <= longitude <= 45.2


def haversine_distance_km(
    latitude1: float,
    longitude1: float,
    latitude2: float,
    longitude2: float,
) -> float:
    """İki koordinat arasındaki büyük daire mesafesini kilometre olarak hesaplar."""
    earth_radius_km = 6371.0
    latitude_delta = math.radians(latitude2 - latitude1)
    longitude_delta = math.radians(longitude2 - longitude1)
    first_latitude = math.radians(latitude1)
    second_latitude = math.radians(latitude2)
    haversine = (
        math.sin(latitude_delta / 2) ** 2
        + math.cos(first_latitude)
        * math.cos(second_latitude)
        * math.sin(longitude_delta / 2) ** 2
    )
    angular_distance = 2 * math.atan2(
        math.sqrt(haversine),
        math.sqrt(max(0.0, 1.0 - haversine)),
    )
    return earth_radius_km * angular_distance


def email_alerts_enabled(environment: dict | None = None) -> bool:
    """E-posta uyarılarının bu çalıştırmada kullanılabilir olup olmadığını döndürür."""
    values = environment if environment is not None else os.environ
    return values.get("ENABLE_EMAIL_ALERTS", "true").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def configured_ports(environment: dict | None = None) -> tuple[int, ...]:
    """Bulut PORT ayarlıysa tek port, yerel geliştirmede iki port döndürür."""
    values = environment if environment is not None else os.environ
    configured_port = values.get("PORT")
    if configured_port is None:
        return WEB_PORT, MOBILE_PORT

    try:
        port = int(configured_port)
    except ValueError as error:
        raise ValueError("PORT 1 ile 65535 arasında bir sayı olmalıdır.") from error
    if not 1 <= port <= 65535:
        raise ValueError("PORT 1 ile 65535 arasında bir sayı olmalıdır.")
    return (port,)


def fetch_json(url: str, timeout: int = 10) -> dict:
    """Harici JSON uç noktasından veri indirir."""
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "TurkeyEarthquakeMonitor-Python/1.0"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def normalize_turkey_item(item: dict) -> dict | None:
    """Kandilli kaydını ortak deprem biçimine dönüştürür."""
    coordinates = item.get("geojson", {}).get("coordinates")
    if not coordinates or len(coordinates) < 2:
        return None

    longitude = float(coordinates[0])
    latitude = float(coordinates[1])
    created_at = item.get("created_at")
    date_time = item.get("date_time")

    if created_at:
        timestamp = int(created_at) * 1000
    elif date_time:
        timestamp = int(datetime.strptime(date_time, "%Y-%m-%d %H:%M:%S").replace(
            tzinfo=timezone.utc
        ).timestamp() * 1000)
    else:
        timestamp = 0

    return {
        "id": f"tr-{item.get('earthquake_id') or f'{latitude}-{longitude}-{timestamp}'}",
        "mag": float(item.get("mag", 0)),
        "depth": float(item.get("depth", 0)),
        "lat": latitude,
        "lon": longitude,
        "place": item.get("title") or item.get("location") or "Türkiye",
        "time": timestamp,
        "source": "Kandilli",
        "country": "TR",
    }


def normalize_usgs_feature(feature: dict) -> dict | None:
    """USGS GeoJSON özelliklerini ortak deprem biçimine dönüştürür."""
    coordinates = feature.get("geometry", {}).get("coordinates")
    properties = feature.get("properties", {})
    if not coordinates or len(coordinates) < 2:
        return None

    longitude = float(coordinates[0])
    latitude = float(coordinates[1])
    magnitude = properties.get("mag")
    if magnitude is None:
        return None

    magnitude = float(magnitude)
    return {
        "id": f"world-{feature.get('id')}",
        "mag": magnitude,
        "depth": float(coordinates[2]) if len(coordinates) > 2 else 0.0,
        "lat": latitude,
        "lon": longitude,
        "place": properties.get("place") or "Konum bilinmiyor",
        "time": int(properties.get("time") or 0),
        "source": "USGS",
        "country": "TR" if within_turkey(latitude, longitude) else "WORLD",
    }


def deduplicate(items: list[dict]) -> list[dict]:
    """Yakın konum ve zamanda gelen aynı kaydı tekilleştirir."""
    ordered = sorted(items, key=lambda item: item["time"], reverse=True)
    unique: list[dict] = []

    for item in ordered:
        duplicate = any(
            abs(existing["lat"] - item["lat"]) < 0.12
            and abs(existing["lon"] - item["lon"]) < 0.12
            and abs(existing["time"] - item["time"]) < 30 * 60 * 1000
            for existing in unique
        )
        if not duplicate:
            unique.append(item)

    return unique


def collect_earthquakes(
    fetcher: Callable[[str], dict] = fetch_json,
) -> dict:
    """Kandilli ve USGS kaynaklarından verileri paralel olarak toplar."""
    with ThreadPoolExecutor(max_workers=2) as executor:
        kandilli_future = executor.submit(fetcher, KANDILLI_URL)
        usgs_future = executor.submit(fetcher, USGS_URL)

    turkey_items: list[dict] = []
    world_items: list[dict] = []
    kandilli_available = False
    usgs_available = False

    try:
        kandilli_payload = kandilli_future.result()
        kandilli_available = True
        result = kandilli_payload.get("result", kandilli_payload)
        if isinstance(result, list):
            turkey_items = [
                normalized
                for item in result
                if (normalized := normalize_turkey_item(item)) is not None
            ]
    except Exception:
        kandilli_available = False

    try:
        usgs_payload = usgs_future.result()
        usgs_available = True
        world_items = [
            normalized
            for feature in usgs_payload.get("features", [])
            if (normalized := normalize_usgs_feature(feature)) is not None
            and normalized["mag"] >= 2.5
        ]
    except Exception:
        usgs_available = False

    turkey_items = deduplicate(turkey_items)
    all_items = deduplicate(turkey_items + world_items)

    return {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "sources": {
            "kandilli": kandilli_available,
            "usgs": usgs_available,
        },
        "total": len(all_items),
        "turkeyCount": sum(item["country"] == "TR" for item in all_items),
        "data": all_items,
    }


class EarthquakeDataCache:
    """Birden fazla ziyaretçi için harici deprem sorgularını kısa süreli önbelleğe alır."""

    def __init__(
        self,
        fetcher: Callable[[], dict] = collect_earthquakes,
        ttl_seconds: int = EARTHQUAKE_CACHE_TTL_SECONDS,
        clock: Callable[[], float] = time,
    ):
        self.fetcher = fetcher
        self.ttl_seconds = ttl_seconds
        self.clock = clock
        self._lock = threading.Lock()
        self._cached_at = 0.0
        self._payload: dict | None = None

    def get(self) -> dict:
        with self._lock:
            now = self.clock()
            if (
                self._payload is None
                or now - self._cached_at >= self.ttl_seconds
            ):
                self._payload = self.fetcher()
                self._cached_at = now
            return self._payload


EARTHQUAKE_CACHE = EarthquakeDataCache()

PUSH_REGISTRATIONS = PushRegistrationStore(APNS_DEVICES_PATH)
APNS_SENDER = APNsSender()


def smtp_settings(environment: dict | None = None) -> dict | None:
    """SMTP kimlik bilgileri tam ise gönderim yapılandırmasını döndürür."""
    values = environment if environment is not None else os.environ
    username = values.get("SMTP_USERNAME", "")
    password = values.get("SMTP_PASSWORD", "")
    sender = values.get("SMTP_FROM") or username
    host = values.get("SMTP_HOST", "")

    if not all((host, username, password, sender)):
        return None

    try:
        port = int(values.get("SMTP_PORT", "587"))
    except ValueError:
        return None
    if not 1 <= port <= 65535:
        return None

    return {
        "host": host,
        "port": port,
        "username": username,
        "password": password,
        "sender": sender,
    }


def send_alert_email(event: dict, recipient: str, settings: dict) -> None:
    """Bir deprem uyarısını TLS üzerinden SMTP ile gönderir."""
    message = EmailMessage()
    message["Subject"] = f"Deprem uyarısı: M{event['mag']:.1f} - {event['place']}"
    message["From"] = settings["sender"]
    message["To"] = recipient
    message.set_content(
        "Türkiye Deprem Gözlem Merkezi deprem uyarısı\n\n"
        f"Büyüklük: M{event['mag']:.1f}\n"
        f"Konum: {event['place']}\n"
        f"Bölge: {'Türkiye' if event['country'] == 'TR' else 'Dünya'}\n"
        f"Derinlik: {event['depth']:.1f} km\n"
        f"Kaynak: {event['source']}\n"
        f"Zaman (UTC): {datetime.fromtimestamp(event['time'] / 1000, timezone.utc).isoformat()}\n"
    )

    if settings["port"] == 465:
        with smtplib.SMTP_SSL(
            settings["host"], settings["port"], timeout=15
        ) as server:
            server.login(settings["username"], settings["password"])
            server.send_message(message)
        return

    with smtplib.SMTP(settings["host"], settings["port"], timeout=15) as server:
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(settings["username"], settings["password"])
        server.send_message(message)


def send_verification_email(
    recipient: str,
    verification_code: str,
    settings: dict,
    language: str = "tr",
) -> None:
    """Hesap e-posta adresini doğrulayan 6 haneli tek kullanımlık kodu gönderir."""
    message = EmailMessage()
    english = language == "en"
    message["Subject"] = (
        "Earthquake Monitor - Verify your email"
        if english
        else "Deprem Gözlem - E-posta adresinizi doğrulayın"
    )
    message["From"] = settings["sender"]
    message["To"] = recipient
    if english:
        message.set_content(
            "Your Earthquake Monitor account was created.\n\n"
            "Enter this 6-digit code in the verification screen:\n\n"
            f"{verification_code}\n\n"
            "This code is valid for 24 hours."
        )
    else:
        message.set_content(
            "Deprem Gözlem hesabınız oluşturuldu.\n\n"
            "Uygulamadaki doğrulama alanına şu 6 haneli kodu girin:\n\n"
            f"{verification_code}\n\n"
            "Bu kod 24 saat geçerlidir."
        )

    if settings["port"] == 465:
        with smtplib.SMTP_SSL(settings["host"], settings["port"], timeout=15) as server:
            server.login(settings["username"], settings["password"])
            server.send_message(message)
        return

    with smtplib.SMTP(settings["host"], settings["port"], timeout=15) as server:
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(settings["username"], settings["password"])
        server.send_message(message)


class AlertMonitor:
    """Ayarları saklar ve eşik üstündeki yeni depremleri e-posta ile bildirir."""

    def __init__(
        self,
        settings_path: Path = ALERT_SETTINGS_PATH,
        fetcher: Callable[[str], dict] = fetch_json,
        mailer: Callable[[dict, str, dict], None] = send_alert_email,
        interval: int = ALERT_POLL_INTERVAL_SECONDS,
        clock: Callable[[], float] = time,
    ):
        self.settings_path = settings_path
        self.fetcher = fetcher
        self.mailer = mailer
        self.interval = interval
        self.clock = clock
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def _read_settings(self) -> dict:
        if not self.settings_path.exists():
            return {
                "recipient": DEFAULT_RECIPIENT,
                "enabled": False,
                "minimumMagnitude": ALERT_MINIMUM_MAGNITUDE,
                "sent_ids": [],
            }

        with self.settings_path.open("r", encoding="utf-8") as settings_file:
            settings = json.load(settings_file)
        settings.setdefault("recipient", DEFAULT_RECIPIENT)
        settings.setdefault("enabled", False)
        settings.setdefault("minimumMagnitude", ALERT_MINIMUM_MAGNITUDE)
        settings.setdefault("sent_ids", [])
        if (
            isinstance(settings["minimumMagnitude"], bool)
            or settings["minimumMagnitude"] not in ALERT_MINIMUM_MAGNITUDE_OPTIONS
        ):
            settings["minimumMagnitude"] = ALERT_MINIMUM_MAGNITUDE
        return settings

    def _write_settings(self, settings: dict) -> None:
        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = self.settings_path.with_suffix(".tmp")
        with temporary_path.open("w", encoding="utf-8") as settings_file:
            json.dump(settings, settings_file, ensure_ascii=False)
        temporary_path.replace(self.settings_path)

    def public_status(self) -> dict:
        if not email_alerts_enabled():
            return {
                "alertsAvailable": False,
                "recipient": "",
                "enabled": False,
                "minimumMagnitude": ALERT_MINIMUM_MAGNITUDE,
                "smtpConfigured": False,
            }

        with self._lock:
            settings = self._read_settings()
        configured = smtp_settings() is not None
        return {
            "alertsAvailable": True,
            "recipient": settings["recipient"],
            "enabled": settings["enabled"],
            "minimumMagnitude": settings["minimumMagnitude"],
            "smtpConfigured": configured,
        }

    def update_settings(
        self,
        recipient: str,
        enabled: bool,
        minimum_magnitude: float = ALERT_MINIMUM_MAGNITUDE,
    ) -> dict:
        normalized_recipient = recipient.strip()
        if not EMAIL_PATTERN.fullmatch(normalized_recipient):
            raise ValueError("Geçerli bir e-posta adresi girin.")
        if (
            isinstance(minimum_magnitude, bool)
            or minimum_magnitude not in ALERT_MINIMUM_MAGNITUDE_OPTIONS
        ):
            raise ValueError("Deprem büyüklüğü eşiği 3, 4 veya 5 olmalıdır.")

        with self._lock:
            settings = self._read_settings()
            settings["recipient"] = normalized_recipient
            settings["enabled"] = bool(enabled)
            settings["minimumMagnitude"] = float(minimum_magnitude)
            self._write_settings(settings)
        return self.public_status()

    def scan_once(self) -> None:
        if not email_alerts_enabled():
            return

        payload = collect_earthquakes(self.fetcher)
        current_time_ms = int(self.clock() * 1000)

        with self._lock:
            settings = self._read_settings()
            if not settings["enabled"]:
                return

            mail_configuration = smtp_settings()
            if mail_configuration is None:
                print("[ALERT] SMTP yapılandırması eksik; e-posta gönderilmedi.")
                return

            sent_ids = set(settings["sent_ids"])
            for event in payload["data"]:
                event_id = event["id"]
                age = current_time_ms - event["time"]
                if (
                    event["mag"] < settings["minimumMagnitude"]
                    or event_id in sent_ids
                    or age < 0
                    or age > ALERT_FRESHNESS_MILLISECONDS
                ):
                    continue

                try:
                    self.mailer(event, settings["recipient"], mail_configuration)
                except (OSError, smtplib.SMTPException) as error:
                    print(f"[ALERT] {event_id} e-postası gönderilemedi: {error}")
                    continue

                sent_ids.add(event_id)
                settings["sent_ids"] = list(sent_ids)[-500:]
                self._write_settings(settings)

            if APNS_SENDER.configured():
                push_data = PUSH_REGISTRATIONS.read()
                for device_token, preferences in push_data.get("devices", {}).items():
                    if not preferences.get("enabled"):
                        continue
                    sent_ids = set(preferences.get("sentIds", []))
                    for event in payload["data"]:
                        event_id = event["id"]
                        age = current_time_ms - event["time"]
                        distance = haversine_distance_km(
                            preferences["latitude"],
                            preferences["longitude"],
                            event["lat"],
                            event["lon"],
                        )
                        if (
                            event["mag"] < preferences["minimumMagnitude"]
                            or event_id in sent_ids
                            or age < 0
                            or age > ALERT_FRESHNESS_MILLISECONDS
                            or distance > 50
                        ):
                            continue
                        if APNS_SENDER.send(
                            device_token,
                            event,
                            distance,
                            preferences.get("language", "tr"),
                        ):
                            sent_ids.add(event_id)
                            preferences["sentIds"] = list(sent_ids)[-500:]
                            PUSH_REGISTRATIONS.save(push_data)

    def _run(self) -> None:
        while not self._stop_event.is_set():
            try:
                self.scan_once()
            except Exception as error:
                print(f"[ALERT] Deprem kontrolü başarısız: {error}")
            self._stop_event.wait(self.interval)

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run,
            name="earthquake-alert-monitor",
            daemon=True,
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=2)


ALERT_MONITOR = AlertMonitor()


class AccountStore:
    """E-posta hesabı kayıtlarını ve doğrulama oturumlarını yönetir."""

    def __init__(self, path: Path = ACCOUNT_STORE_PATH):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def _read(self) -> dict:
        if not self.path.exists():
            return {"accounts": {}, "sessions": {}}
        with self.path.open("r", encoding="utf-8") as file:
            data = json.load(file)
        data.setdefault("accounts", {})
        data.setdefault("sessions", {})
        return data

    def _write(self, data: dict) -> None:
        temporary = self.path.with_suffix(".tmp")
        with temporary.open("w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False)
        temporary.replace(self.path)

    @staticmethod
    def _password_hash(password: str, salt: str) -> str:
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            300_000,
        )
        return base64.b64encode(digest).decode("ascii")

    def register(self, email: str, password: str) -> dict:
        normalized_email = email.strip().lower()
        if not EMAIL_PATTERN.fullmatch(normalized_email):
            raise ValueError("Geçerli bir e-posta adresi girin.")
        if len(password) < 8:
            raise ValueError("Şifre en az 8 karakter olmalıdır.")

        with self._lock:
            data = self._read()
            existing = data["accounts"].get(normalized_email)
            if existing and existing.get("verified"):
                raise ValueError("Bu e-posta adresiyle zaten kayıtlı bir hesap var.")

            salt = secrets.token_hex(16)
            verification_code = f"{secrets.randbelow(1_000_000):06d}"
            data["accounts"][normalized_email] = {
                "passwordSalt": salt,
                "passwordHash": self._password_hash(password, salt),
                "verified": False,
                "verificationCode": verification_code,
                "verificationExpires": int(time()) + 24 * 60 * 60,
                "createdAt": int(time()),
            }
            self._write(data)
        return {
            "email": normalized_email,
            "verificationCode": verification_code,
        }

    def verify(self, token: str) -> dict:
        with self._lock:
            data = self._read()
            for email, account in data["accounts"].items():
                if (
                    account.get("verificationToken") == token
                    and account.get("verificationExpires", 0) >= int(time())
                ):
                    account["verified"] = True
                    account.pop("verificationToken", None)
                    account.pop("verificationExpires", None)
                    self._write(data)
                    return {"verified": True, "email": email}
        raise ValueError("Doğrulama bağlantısı geçersiz veya süresi dolmuş.")

    def verify_code(self, email: str, code: str) -> dict:
        normalized_email = email.strip().lower()
        if not re.fullmatch(r"\d{6}", code):
            raise ValueError("Doğrulama kodu 6 rakam olmalıdır.")
        with self._lock:
            data = self._read()
            account = data["accounts"].get(normalized_email)
            if not account:
                raise ValueError("Bu e-posta adresi için hesap bulunamadı.")
            if account.get("verified"):
                return {"verified": True, "email": normalized_email}
            if account.get("verificationExpires", 0) < int(time()):
                raise ValueError("Doğrulama kodunun süresi dolmuş.")
            if not hmac.compare_digest(str(account.get("verificationCode", "")), code):
                raise ValueError("Doğrulama kodu hatalı.")
            account["verified"] = True
            account.pop("verificationCode", None)
            account.pop("verificationExpires", None)
            self._write(data)
        return {"verified": True, "email": normalized_email}

    def login(self, email: str, password: str) -> dict:
        normalized_email = email.strip().lower()
        with self._lock:
            data = self._read()
            account = data["accounts"].get(normalized_email)
            if not account:
                raise ValueError("E-posta veya şifre hatalı.")
            calculated = self._password_hash(password, account["passwordSalt"])
            if not hmac.compare_digest(calculated, account["passwordHash"]):
                raise ValueError("E-posta veya şifre hatalı.")
            if not account.get("verified"):
                raise ValueError("Hesabınızı doğrulamak için e-posta kutunuzu kontrol edin.")
            session_token = secrets.token_urlsafe(32)
            data["sessions"][session_token] = {
                "email": normalized_email,
                "createdAt": int(time()),
            }
            self._write(data)
        return {"sessionToken": session_token, "email": normalized_email}

    def session(self, session_token: str) -> dict | None:
        if not session_token:
            return None
        data = self._read()
        session = data["sessions"].get(session_token)
        if not session:
            return None
        return {"email": session["email"]}

    def logout(self, session_token: str) -> None:
        with self._lock:
            data = self._read()
            data["sessions"].pop(session_token, None)
            self._write(data)


ACCOUNT_STORE = AccountStore()


class EarthquakeRequestHandler(SimpleHTTPRequestHandler):
    """Statik dosyaları ve deprem API uç noktasını sunar."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PUBLIC_DIRECTORY), **kwargs)

    def do_GET(self) -> None:
        parsed_url = urlsplit(self.path)
        request_path = parsed_url.path
        if request_path == "/healthz":
            self.send_json({"status": "ok"})
            return
        if request_path == "/api/earthquakes":
            self.send_json(EARTHQUAKE_CACHE.get())
            return
        if request_path == "/api/earthquakes/nearby":
            query = parse_qs(parsed_url.query)
            try:
                latitude = float(query["lat"][0])
                longitude = float(query["lon"][0])
                radius_km = float(query.get("radiusKm", ["50"])[0])
                minimum_magnitude = float(query.get("minimumMagnitude", ["0"])[0])
                if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
                    raise ValueError
                if radius_km < 0 or radius_km > 50 or minimum_magnitude < 0:
                    raise ValueError
            except (KeyError, IndexError, ValueError):
                self.send_json({"error": "Geçerli konum, yarıçap ve büyüklük gerekli."}, status=400)
                return

            payload = EARTHQUAKE_CACHE.get()
            nearby = []
            for event in payload["data"]:
                distance = haversine_distance_km(
                    latitude,
                    longitude,
                    event["lat"],
                    event["lon"],
                )
                if event["mag"] >= minimum_magnitude and distance <= radius_km:
                    nearby.append({**event, "distanceKm": round(distance, 1)})
            nearby.sort(key=lambda event: event["distanceKm"])
            self.send_json({
                "updatedAt": payload["updatedAt"],
                "radiusKm": radius_km,
                "data": nearby,
            })
            return
        if request_path == "/api/alerts/status":
            self.send_json(ALERT_MONITOR.public_status())
            return
        if request_path == "/api/account/verify":
            token = parse_qs(parsed_url.query).get("token", [""])[0]
            if not token:
                self.send_json({"error": "Doğrulama anahtarı gerekli."}, status=400)
                return
            try:
                result = ACCOUNT_STORE.verify(token)
                self.send_html(
                    "<!doctype html><meta charset='utf-8'><title>E-posta doğrulandı</title>"
                    "<style>body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;"
                    "display:grid;place-items:center;height:100vh;margin:0;background:#f8fafb;color:#17212b}"
                    "main{text-align:center;max-width:420px;padding:24px}</style>"
                    "<main><h1>E-posta doğrulandı</h1>"
                    "<p>Hesabınız aktif. Uygulamaya dönüp giriş yapabilirsiniz.</p></main>",
                    status=200,
                )
            except ValueError as error:
                self.send_html(
                    "<!doctype html><meta charset='utf-8'><title>Doğrulama hatası</title>"
                    "<main style='font-family:system-ui;padding:32px'><h1>Doğrulama tamamlanamadı</h1>"
                    f"<p>{error}</p></main>",
                    status=400,
                )
            return
        if request_path == "/api/account/session":
            session_token = self.headers.get("Authorization", "").removeprefix("Bearer ").strip()
            session = ACCOUNT_STORE.session(session_token)
            self.send_json({"authenticated": session is not None, "session": session})
            return
        super().do_GET()

    def do_POST(self) -> None:
        request_path = urlsplit(self.path).path
        if request_path in {
            "/api/account/register",
            "/api/account/login",
            "/api/account/logout",
            "/api/account/verify-code",
        }:
            try:
                content_length = int(self.headers.get("Content-Length", "0"))
                if content_length <= 0 or content_length > 4096:
                    raise ValueError("Geçersiz istek gövdesi.")
                body = json.loads(self.rfile.read(content_length).decode("utf-8"))
                if not isinstance(body, dict):
                    raise ValueError("İstek JSON nesnesi olmalıdır.")

                if request_path == "/api/account/register":
                    email = body.get("email")
                    password = body.get("password")
                    if not isinstance(email, str) or not isinstance(password, str):
                        raise ValueError("E-posta ve şifre gerekli.")
                    registration = ACCOUNT_STORE.register(email, password)
                    mail_configuration = smtp_settings()
                    if mail_configuration is None:
                        self.send_json({
                            "registered": True,
                            "verificationRequired": True,
                            "email": registration["email"],
                            "emailSent": False,
                            "error": "SMTP yapılandırması olmadığı için doğrulama e-postası gönderilemedi.",
                        }, status=202)
                        return
                    send_verification_email(
                        registration["email"],
                        registration["verificationCode"],
                        mail_configuration,
                        "en" if language == "en" else "tr",
                    )
                    self.send_json({
                        "registered": True,
                        "verificationRequired": True,
                        "email": registration["email"],
                        "emailSent": True,
                    }, status=202)
                    return

                if request_path == "/api/account/login":
                    email = body.get("email")
                    password = body.get("password")
                    if not isinstance(email, str) or not isinstance(password, str):
                        raise ValueError("E-posta ve şifre gerekli.")
                    self.send_json(ACCOUNT_STORE.login(email, password))
                    return

                if request_path == "/api/account/verify-code":
                    email = body.get("email")
                    code = body.get("code")
                    if not isinstance(email, str) or not isinstance(code, str):
                        raise ValueError("E-posta ve doğrulama kodu gerekli.")
                    self.send_json(ACCOUNT_STORE.verify_code(email, code))
                    return

                session_token = body.get("sessionToken")
                if not isinstance(session_token, str):
                    raise ValueError("Oturum anahtarı gerekli.")
                ACCOUNT_STORE.logout(session_token)
                self.send_json({"authenticated": False})
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError, OSError, smtplib.SMTPException) as error:
                self.send_json({"error": str(error)}, status=400)
            return

        if request_path in {
            "/api/push/register",
            "/api/push/unregister",
            "/api/push/test",
        }:
            try:
                content_length = int(self.headers.get("Content-Length", "0"))
                if content_length <= 0 or content_length > 4096:
                    raise ValueError("Geçersiz istek gövdesi.")
                body = json.loads(self.rfile.read(content_length).decode("utf-8"))
                if not isinstance(body, dict):
                    raise ValueError("İstek JSON nesnesi olmalıdır.")
                device_token = body.get("deviceToken", "")
                if not isinstance(device_token, str):
                    raise ValueError("Cihaz anahtarı gerekli.")

                if request_path == "/api/push/register":
                    latitude = body.get("latitude")
                    longitude = body.get("longitude")
                    minimum_magnitude = body.get("minimumMagnitude", 3)
                    enabled = body.get("enabled", True)
                    language = body.get("language", "tr")
                    if (
                        isinstance(latitude, bool)
                        or isinstance(longitude, bool)
                        or isinstance(minimum_magnitude, bool)
                        or not isinstance(latitude, (int, float))
                        or not isinstance(longitude, (int, float))
                        or not isinstance(minimum_magnitude, (int, float))
                        or not isinstance(enabled, bool)
                    ):
                        raise ValueError("Konum, büyüklük ve etkinlik bilgisi gerekli.")
                    preference = PUSH_REGISTRATIONS.register(
                        device_token,
                        float(latitude),
                        float(longitude),
                        float(minimum_magnitude),
                        enabled,
                        "en" if language == "en" else "tr",
                    )
                    self.send_json({
                        "registered": True,
                        "apnsConfigured": APNS_SENDER.configured(),
                        "preference": preference,
                    })
                    return

                if request_path == "/api/push/unregister":
                    PUSH_REGISTRATIONS.unregister(device_token)
                    self.send_json({"registered": False})
                    return

                if not APNS_SENDER.configured():
                    self.send_json({"error": "APNs sunucu anahtarı yapılandırılmamış."}, status=503)
                    return
                test_event = {
                    "id": "push-test",
                    "mag": float(body.get("magnitude", 3)),
                    "place": "APNs test bildirimi",
                }
                sent = APNS_SENDER.send(device_token, test_event, 0)
                self.send_json({"sent": sent})
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
                self.send_json({"error": str(error)}, status=400)
            return

        if request_path != "/api/alerts/settings":
            self.send_error(404, "Not found")
            return

        if not email_alerts_enabled():
            self.send_json(
                {"error": "E-posta uyarıları bu dağıtımda devre dışı."},
                status=503,
            )
            return

        origin = self.headers.get("Origin")
        if origin and urlsplit(origin).netloc != self.headers.get("Host"):
            self.send_error(403, "Cross-origin settings updates are not allowed")
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            if content_length <= 0 or content_length > 4096:
                self.send_error(400, "Invalid request body size")
                return

            request_body = json.loads(self.rfile.read(content_length).decode("utf-8"))
            if not isinstance(request_body, dict):
                raise ValueError("Ayarlar JSON nesnesi olmalıdır.")
            recipient = request_body.get("recipient", "")
            enabled = request_body.get("enabled")
            minimum_magnitude = request_body.get(
                "minimumMagnitude", ALERT_MINIMUM_MAGNITUDE
            )
            if (
                not isinstance(recipient, str)
                or not isinstance(enabled, bool)
                or isinstance(minimum_magnitude, bool)
                or not isinstance(minimum_magnitude, (int, float))
            ):
                raise ValueError(
                    "Alıcı, etkinlik bilgisi ve geçerli büyüklük eşiği gerekli."
                )
            self.send_json(ALERT_MONITOR.update_settings(
                recipient, enabled, minimum_magnitude
            ))
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            self.send_json({"error": str(error)}, status=400)

    def send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_html(self, html: str, status: int = 200) -> None:
        body = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:
        print(f"[HTTP] {self.address_string()} - {format % args}")


def main() -> None:
    servers = [
        (port, ThreadingHTTPServer(("0.0.0.0", port), EarthquakeRequestHandler))
        for port in configured_ports()
    ]
    if len(servers) == 1:
        print(f"Uygulama: http://localhost:{servers[0][0]}")
    else:
        print(f"Masaüstü web ekranı: http://localhost:{WEB_PORT}")
        print(f"Mobil web ekranı: http://localhost:{MOBILE_PORT}")
    if email_alerts_enabled():
        ALERT_MONITOR.start()
    server_threads = [
        threading.Thread(
            target=server.serve_forever,
            name=f"earthquake-http-{port}",
            daemon=True,
        )
        for port, server in servers
    ]
    for server_thread in server_threads:
        server_thread.start()

    try:
        for server_thread in server_threads:
            server_thread.join()
    except KeyboardInterrupt:
        print("\nSunucu durduruldu.")
    finally:
        ALERT_MONITOR.stop()
        for _, server in servers:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    main()
