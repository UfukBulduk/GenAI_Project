import json
import os
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path
from email.message import EmailMessage
from http.server import ThreadingHTTPServer
from unittest import TestCase
from unittest.mock import Mock, patch

from earthquake_server import (
    AccountStore,
    ALERT_MINIMUM_MAGNITUDE,
    USGS_URL,
    AlertMonitor,
    EarthquakeDataCache,
    EarthquakeRequestHandler,
    configured_ports,
    deduplicate,
    email_alerts_enabled,
    haversine_distance_km,
    normalize_turkey_item,
    normalize_usgs_feature,
    send_alert_email,
    smtp_settings,
    within_turkey,
)
from apns_push import PushRegistrationStore


class EarthquakeNormalizationTests(TestCase):
    def test_within_turkey(self):
        self.assertTrue(within_turkey(39.0, 35.0))
        self.assertFalse(within_turkey(51.0, 10.0))

    def test_haversine_distance_is_within_fifty_kilometres(self):
        distance = haversine_distance_km(39.0, 35.0, 39.3, 35.0)
        self.assertGreater(distance, 32)
        self.assertLess(distance, 35)

    def test_normalize_turkey_item(self):
        item = normalize_turkey_item({
            "earthquake_id": "test",
            "title": "ANKARA",
            "mag": 4.2,
            "depth": 12,
            "created_at": 1795878703,
            "geojson": {"coordinates": [32.85, 39.93]},
        })
        self.assertEqual(item["source"], "Kandilli")
        self.assertEqual(item["country"], "TR")
        self.assertEqual(item["mag"], 4.2)

    def test_normalize_usgs_feature(self):
        item = normalize_usgs_feature({
            "id": "us1",
            "properties": {"mag": 5.1, "place": "Türkiye", "time": 123},
            "geometry": {"coordinates": [35.0, 39.0, 8.0]},
        })
        self.assertEqual(item["source"], "USGS")
        self.assertEqual(item["depth"], 8.0)
        self.assertEqual(item["country"], "TR")

    def test_deduplicate(self):
        item = {"lat": 39.0, "lon": 35.0, "time": 1000}
        duplicate = {"lat": 39.05, "lon": 35.05, "time": 2000}
        separate = {"lat": 40.0, "lon": 36.0, "time": 3000}
        result = deduplicate([item, duplicate, separate])
        self.assertEqual(len(result), 2)


class AccountStoreTests(TestCase):
    def test_registration_verification_and_login(self):
        with tempfile.TemporaryDirectory() as directory:
            store = AccountStore(Path(directory) / "accounts.json")
            registration = store.register("User@example.com", "password123")
            verification = store.verify_code(
                "User@example.com",
                registration["verificationCode"],
            )
            self.assertEqual(verification["email"], "user@example.com")
            session = store.login("user@example.com", "password123")
            self.assertEqual(store.session(session["sessionToken"])["email"], "user@example.com")


class AlertSettingsTests(TestCase):
    def test_push_registration_persists_location_and_threshold(self):
        with tempfile.TemporaryDirectory() as directory:
            store = PushRegistrationStore(Path(directory) / "push-devices.json")
            preference = store.register(
                "ABCD" * 8,
                39.0,
                35.0,
                3.5,
                True,
            )
            self.assertEqual(preference["latitude"], 39.0)
            self.assertEqual(preference["minimumMagnitude"], 3.5)
            store.unregister("ABCD" * 8)
            self.assertEqual(store.read()["devices"], {})

    def test_smtp_requires_complete_valid_settings(self):
        self.assertIsNone(smtp_settings({}))
        self.assertIsNone(smtp_settings({
            "SMTP_HOST": "smtp.example.com",
            "SMTP_USERNAME": "alerts@example.com",
            "SMTP_PASSWORD": "secret",
            "SMTP_PORT": "invalid",
        }))
        configured = smtp_settings({
            "SMTP_HOST": "smtp.example.com",
            "SMTP_USERNAME": "alerts@example.com",
            "SMTP_PASSWORD": "secret",
            "SMTP_PORT": "465",
        })
        self.assertEqual(configured["port"], 465)

    def test_recipient_settings_are_validated_and_persisted(self):
        with tempfile.TemporaryDirectory() as directory:
            monitor = AlertMonitor(settings_path=Path(directory) / "settings.json")
            with self.assertRaises(ValueError):
                monitor.update_settings("not-an-email", True)

            settings = monitor.update_settings("reader@example.com", False, 4)
            self.assertEqual(settings["recipient"], "reader@example.com")
            self.assertFalse(settings["enabled"])
            self.assertEqual(settings["minimumMagnitude"], 4.0)
            with self.assertRaises(ValueError):
                monitor.update_settings("reader@example.com", True, 2)

            saved = json.loads(monitor.settings_path.read_text(encoding="utf-8"))
            self.assertEqual(saved["recipient"], "reader@example.com")
            self.assertEqual(saved["minimumMagnitude"], 4.0)

    @patch.dict(os.environ, {
        "SMTP_HOST": "smtp.example.com",
        "SMTP_USERNAME": "alerts@example.com",
        "SMTP_PASSWORD": "secret",
        "SMTP_FROM": "alerts@example.com",
    })
    def test_monitor_sends_events_at_saved_magnitude_threshold(self):
        current_time = 1_800_000_000
        features = [
            {
                "id": f"quake-{magnitude}",
                "properties": {
                    "mag": magnitude,
                    "place": f"Test region M{magnitude}",
                    "time": current_time * 1000,
                },
                "geometry": {"coordinates": [140.0 + index, 35.0, 12.0]},
            }
            for index, magnitude in enumerate((2.9, 3.0, 3.6))
        ]

        def fake_fetcher(url):
            return {"features": features} if url == USGS_URL else {"result": []}

        with tempfile.TemporaryDirectory() as directory:
            mailer = Mock()
            monitor = AlertMonitor(
                settings_path=Path(directory) / "settings.json",
                fetcher=fake_fetcher,
                mailer=mailer,
                clock=lambda: current_time,
            )
            monitor.update_settings("reader@example.com", True, 3)
            monitor.scan_once()

            self.assertEqual(
                {call.args[0]["mag"] for call in mailer.call_args_list},
                {3.0, 3.6},
            )

    @patch.dict(os.environ, {
        "SMTP_HOST": "smtp.example.com",
        "SMTP_USERNAME": "alerts@example.com",
        "SMTP_PASSWORD": "secret",
        "SMTP_FROM": "alerts@example.com",
        "SMTP_PORT": "587",
    })
    def test_monitor_sends_recent_m5_alert_once(self):
        current_time = 1_800_000_000
        turkey_item = {
            "earthquake_id": "turkey-quake",
            "title": "Türkiye test bölgesi",
            "mag": 5.2,
            "depth": 8,
            "created_at": current_time,
            "geojson": {"coordinates": [35.0, 39.0]},
        }
        feature = {
            "id": "quake-5",
            "properties": {
                "mag": 5.4,
                "place": "World test region",
                "time": current_time * 1000,
            },
            "geometry": {"coordinates": [140.0, 35.0, 12.0]},
        }

        def fake_fetcher(url):
            if url == USGS_URL:
                return {"features": [feature]}
            return {"result": [turkey_item]}

        with tempfile.TemporaryDirectory() as directory:
            mailer = Mock()
            monitor = AlertMonitor(
                settings_path=Path(directory) / "settings.json",
                fetcher=fake_fetcher,
                mailer=mailer,
                clock=lambda: current_time,
            )
            monitor.update_settings("reader@example.com", True, 5)
            monitor.scan_once()
            monitor.scan_once()

            self.assertEqual(mailer.call_count, 2)
            self.assertEqual(
                {call.args[0]["country"] for call in mailer.call_args_list},
                {"TR", "WORLD"},
            )
            self.assertTrue(all(
                call.args[1] == "reader@example.com"
                for call in mailer.call_args_list
            ))

    @patch.dict(os.environ, {}, clear=True)
    def test_monitor_does_not_send_without_smtp_configuration(self):
        feature = {
            "id": "quake-6",
            "properties": {"mag": 6.0, "place": "Test region", "time": 1000000},
            "geometry": {"coordinates": [140.0, 35.0, 12.0]},
        }

        def fake_fetcher(url):
            return {"features": [feature]} if url == USGS_URL else {"result": []}

        with tempfile.TemporaryDirectory() as directory:
            mailer = Mock()
            monitor = AlertMonitor(
                settings_path=Path(directory) / "settings.json",
                fetcher=fake_fetcher,
                mailer=mailer,
                clock=lambda: 1000,
            )
            monitor.scan_once()
            mailer.assert_not_called()
            self.assertFalse(monitor.public_status()["smtpConfigured"])


class DeploymentConfigurationTests(TestCase):
    def test_cloud_port_overrides_local_ports(self):
        self.assertEqual(configured_ports({}), (3000, 3001))
        self.assertEqual(configured_ports({"PORT": "8080"}), (8080,))
        with self.assertRaises(ValueError):
            configured_ports({"PORT": "70000"})

    def test_email_alerts_are_disabled_by_environment(self):
        self.assertFalse(email_alerts_enabled({"ENABLE_EMAIL_ALERTS": "false"}))
        self.assertTrue(email_alerts_enabled({"ENABLE_EMAIL_ALERTS": "true"}))

    @patch.dict(os.environ, {"ENABLE_EMAIL_ALERTS": "false"}, clear=True)
    def test_public_status_hides_saved_recipient_when_alerts_are_disabled(self):
        with tempfile.TemporaryDirectory() as directory:
            settings_path = Path(directory) / "settings.json"
            settings_path.write_text(
                json.dumps({"recipient": "private@example.com", "enabled": True}),
                encoding="utf-8",
            )
            status = AlertMonitor(settings_path=settings_path).public_status()

        self.assertFalse(status["alertsAvailable"])
        self.assertEqual(status["recipient"], "")
        self.assertNotIn("private@example.com", json.dumps(status))

    def test_earthquake_cache_reuses_payload_until_ttl_expires(self):
        clock = Mock(return_value=100)
        fetcher = Mock(side_effect=[{"revision": 1}, {"revision": 2}])
        cache = EarthquakeDataCache(fetcher=fetcher, ttl_seconds=45, clock=clock)

        self.assertEqual(cache.get(), {"revision": 1})
        clock.return_value = 144
        self.assertEqual(cache.get(), {"revision": 1})
        clock.return_value = 145
        self.assertEqual(cache.get(), {"revision": 2})
        self.assertEqual(fetcher.call_count, 2)

    @patch.dict(os.environ, {"ENABLE_EMAIL_ALERTS": "false"}, clear=True)
    def test_public_alert_settings_endpoint_is_disabled(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), EarthquakeRequestHandler)
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            with urllib.request.urlopen(
                f"http://127.0.0.1:{server.server_port}/healthz"
            ) as response:
                self.assertEqual(
                    json.loads(response.read().decode("utf-8")),
                    {"status": "ok"},
                )
            request = urllib.request.Request(
                f"http://127.0.0.1:{server.server_port}/api/alerts/settings",
                data=b'{"email":"reader@example.com","enabled":true}',
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as error:
                urllib.request.urlopen(request)
            self.assertEqual(error.exception.code, 503)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


class AlertEmailTests(TestCase):
    @patch("earthquake_server.smtplib.SMTP")
    def test_alert_email_uses_tls_and_contains_earthquake_details(self, smtp_class):
        server = smtp_class.return_value.__enter__.return_value
        event = {
            "mag": 5.4,
            "place": "Test bölgesi",
            "country": "TR",
            "depth": 11.5,
            "source": "Kandilli",
            "time": 1_800_000_000_000,
        }

        send_alert_email(event, "recipient@example.com", {
            "host": "smtp.example.com",
            "port": 587,
            "username": "sender@example.com",
            "password": "test-secret",
            "sender": "sender@example.com",
        })

        server.starttls.assert_called_once()
        message = server.send_message.call_args.args[0]
        self.assertIsInstance(message, EmailMessage)
        self.assertEqual(message["To"], "recipient@example.com")
        self.assertIn("M5.4", message["Subject"])
        self.assertIn("Test bölgesi", message.get_content())

    @patch.dict(os.environ, {
        "SMTP_HOST": "smtp.example.com",
        "SMTP_USERNAME": "alerts@example.com",
        "SMTP_PASSWORD": "secret",
        "SMTP_FROM": "alerts@example.com",
    })
    def test_monitor_skips_stale_m5_events(self):
        feature = {
            "id": "stale-quake",
            "properties": {"mag": 5.8, "place": "Old event", "time": 1000},
            "geometry": {"coordinates": [140.0, 35.0, 12.0]},
        }

        def fake_fetcher(url):
            return {"features": [feature]} if url == USGS_URL else {"result": []}

        with tempfile.TemporaryDirectory() as directory:
            mailer = Mock()
            monitor = AlertMonitor(
                settings_path=Path(directory) / "settings.json",
                fetcher=fake_fetcher,
                mailer=mailer,
                clock=lambda: 10_000,
            )
            monitor.scan_once()
            mailer.assert_not_called()
