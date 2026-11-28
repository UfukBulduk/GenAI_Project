import json
import os
import tempfile
from pathlib import Path
from email.message import EmailMessage
from unittest import TestCase
from unittest.mock import Mock, patch

from earthquake_server import (
    ALERT_MINIMUM_MAGNITUDE,
    USGS_URL,
    AlertMonitor,
    deduplicate,
    normalize_turkey_item,
    normalize_usgs_feature,
    send_alert_email,
    smtp_settings,
    within_turkey,
)


class EarthquakeNormalizationTests(TestCase):
    def test_within_turkey(self):
        self.assertTrue(within_turkey(39.0, 35.0))
        self.assertFalse(within_turkey(51.0, 10.0))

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


class AlertSettingsTests(TestCase):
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
            monitor.scan_once()
            monitor.scan_once()

            self.assertEqual(mailer.call_count, 2)
            self.assertEqual(
                {call.args[0]["country"] for call in mailer.call_args_list},
                {"TR", "WORLD"},
            )
            self.assertTrue(all(
                call.args[1] == "buldukufuk@gmail.com"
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
