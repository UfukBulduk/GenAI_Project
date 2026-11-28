"""Canlı deprem verilerini toplayan ve yerel web arayüzünü sunan HTTP sunucusu."""

from __future__ import annotations

import json
import mimetypes
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable


KANDILLI_URL = "https://api.orhanaydogdu.com.tr/deprem/kandilli/live"
USGS_URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
PUBLIC_DIRECTORY = PROJECT_ROOT / "public"


def within_turkey(latitude: float, longitude: float) -> bool:
    """Kabaca Türkiye sınırlarındaki koordinatları belirler."""
    return 35.7 <= latitude <= 42.2 and 25.5 <= longitude <= 45.2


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


class EarthquakeRequestHandler(SimpleHTTPRequestHandler):
    """Statik dosyaları ve deprem API uç noktasını sunar."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PUBLIC_DIRECTORY), **kwargs)

    def do_GET(self) -> None:
        if self.path.split("?", 1)[0] == "/api/earthquakes":
            self.send_json(collect_earthquakes())
            return
        super().do_GET()

    def send_json(self, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:
        print(f"[HTTP] {self.address_string()} - {format % args}")


def main() -> None:
    port = int(__import__("os").environ.get("PORT", "3000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), EarthquakeRequestHandler)
    print(f"Python deprem uygulaması: http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nSunucu durduruldu.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
