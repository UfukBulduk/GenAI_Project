from __future__ import annotations

import base64
import json
import os
import time
from pathlib import Path

import httpx
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature


class PushRegistrationStore:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def read(self) -> dict:
        if not self.path.exists():
            return {"devices": {}}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def register(
        self,
        device_token: str,
        latitude: float,
        longitude: float,
        minimum_magnitude: float,
        enabled: bool = True,
        language: str = "tr",
    ) -> dict:
        token = device_token.strip().lower()
        if not token or len(token) < 20:
            raise ValueError("Geçerli bir APNs cihaz anahtarı gerekli.")
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise ValueError("Geçerli bir konum gerekli.")
        if minimum_magnitude < 0 or minimum_magnitude > 10:
            raise ValueError("Geçerli bir deprem büyüklüğü eşiği gerekli.")

        data = self.read()
        data.setdefault("devices", {})
        data["devices"][token] = {
            "enabled": bool(enabled),
            "latitude": float(latitude),
            "longitude": float(longitude),
            "minimumMagnitude": float(minimum_magnitude),
            "language": "en" if language == "en" else "tr",
            "updatedAt": int(time.time()),
        }
        self._write(data)
        return data["devices"][token]

    def unregister(self, device_token: str) -> None:
        token = device_token.strip().lower()
        data = self.read()
        data.setdefault("devices", {})
        data["devices"].pop(token, None)
        self._write(data)

    def save(self, data: dict) -> None:
        self._write(data)

    def _write(self, data: dict) -> None:
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(
            json.dumps(data, ensure_ascii=False),
            encoding="utf-8",
        )
        temporary.replace(self.path)


class APNsSender:
    def __init__(self, environment: dict | None = None):
        values = environment if environment is not None else os.environ
        self.team_id = values.get("APNS_TEAM_ID", "").strip()
        self.key_id = values.get("APNS_KEY_ID", "").strip()
        self.bundle_id = values.get("APNS_BUNDLE_ID", "").strip()
        self.key_path = values.get("APNS_KEY_PATH", "").strip()
        encoded_key = values.get("APNS_KEY_P8_BASE64", "").strip()
        self.private_key_pem = ""
        if encoded_key:
            self.private_key_pem = base64.b64decode(encoded_key).decode("utf-8")
        elif self.key_path:
            self.private_key_pem = Path(self.key_path).read_text(encoding="utf-8")
        self.production = values.get("APNS_ENVIRONMENT", "production").lower() != "development"

    def configured(self) -> bool:
        return bool(self.team_id and self.key_id and self.bundle_id and self.private_key_pem)

    def _jwt(self) -> str:
        private_key = serialization.load_pem_private_key(
            self.private_key_pem.encode("utf-8"),
            password=None,
        )
        if not isinstance(private_key, ec.EllipticCurvePrivateKey):
            raise ValueError("APNs P8 anahtarı EC/ECDSA anahtarı olmalıdır.")

        header = {"alg": "ES256", "kid": self.key_id}
        payload = {"iss": self.team_id, "iat": int(time.time())}
        encoded_header = base64.urlsafe_b64encode(
            json.dumps(header, separators=(",", ":")).encode()
        ).rstrip(b"=").decode()
        encoded_payload = base64.urlsafe_b64encode(
            json.dumps(payload, separators=(",", ":")).encode()
        ).rstrip(b"=").decode()
        signing_input = f"{encoded_header}.{encoded_payload}".encode()
        der_signature = private_key.sign(signing_input, ec.ECDSA(hashes.SHA256()))
        r, s = decode_dss_signature(der_signature)
        raw_signature = r.to_bytes(32, "big") + s.to_bytes(32, "big")
        encoded_signature = base64.urlsafe_b64encode(raw_signature).rstrip(b"=").decode()
        return f"{encoded_header}.{encoded_payload}.{encoded_signature}"

    def send(self, device_token: str, event: dict, distance_km: float, language: str = "tr") -> bool:
        if not self.configured():
            return False

        host = (
            "https://api.push.apple.com"
            if self.production
            else "https://api.sandbox.push.apple.com"
        )
        english = language == "en"
        payload = {
            "aps": {
                "alert": {
                    "title": (
                        f"New earthquake · M{event['mag']:.1f}"
                        if english
                        else f"Yeni deprem · M{event['mag']:.1f}"
                    ),
                    "body": (
                        f"{event['place']} · {distance_km:.1f} km away"
                        if english
                        else f"{event['place']} · {distance_km:.1f} km uzaklık"
                    ),
                },
                "sound": "default",
                "badge": 1,
                "thread-id": "earthquake-alerts",
            },
            "earthquakeId": event["id"],
            "magnitude": event["mag"],
            "distanceKm": round(distance_km, 1),
        }
        headers = {
            "authorization": f"bearer {self._jwt()}",
            "apns-topic": self.bundle_id,
            "apns-push-type": "alert",
        }
        with httpx.Client(http2=True, timeout=10) as client:
            response = client.post(
                f"{host}/3/device/{device_token}",
                headers=headers,
                json=payload,
            )
        if response.status_code == 200:
            return True
        print(
            f"[APNS] Cihaz bildirimi başarısız: "
            f"{response.status_code} {response.text}"
        )
        return False
