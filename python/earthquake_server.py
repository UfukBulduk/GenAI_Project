"""Canlı deprem verilerini toplayan ve yerel web arayüzünü sunan HTTP sunucusu."""

from __future__ import annotations

import json
import os
import re
import smtplib
import threading
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.message import EmailMessage
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from time import time
from typing import Callable
from urllib.parse import urlsplit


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
WEB_PORT = 3000
MOBILE_PORT = 3001
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def within_turkey(latitude: float, longitude: float) -> bool:
    """Kabaca Türkiye sınırlarındaki koordinatları belirler."""
    return 35.7 <= latitude <= 42.2 and 25.5 <= longitude <= 45.2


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


class EarthquakeRequestHandler(SimpleHTTPRequestHandler):
    """Statik dosyaları ve deprem API uç noktasını sunar."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PUBLIC_DIRECTORY), **kwargs)

    def do_GET(self) -> None:
        request_path = urlsplit(self.path).path
        if request_path == "/healthz":
            self.send_json({"status": "ok"})
            return
        if request_path == "/api/earthquakes":
            self.send_json(EARTHQUAKE_CACHE.get())
            return
        if request_path == "/api/alerts/status":
            self.send_json(ALERT_MONITOR.public_status())
            return
        super().do_GET()

    def do_POST(self) -> None:
        if urlsplit(self.path).path != "/api/alerts/settings":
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
