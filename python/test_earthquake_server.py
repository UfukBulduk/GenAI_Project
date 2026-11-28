from unittest import TestCase

from earthquake_server import (
    deduplicate,
    normalize_turkey_item,
    normalize_usgs_feature,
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
