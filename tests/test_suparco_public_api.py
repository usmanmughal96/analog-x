import unittest
from scripts.ingest_suparco_public_api import safe_url, summarize_json, parse_capabilities


class SuparcoPublicApiTests(unittest.TestCase):
    def test_geojson_schema_summary(self):
        payload = {"type": "FeatureCollection", "features": [
            {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": []},
             "properties": {"basin": "Hunza", "area": 1.2}},
            {"type": "Feature", "geometry": {"type": "MultiPolygon", "coordinates": []},
             "properties": {"basin": "Shigar"}}
        ]}
        result = summarize_json(payload)
        self.assertEqual(result["feature_count"], 2)
        self.assertEqual(result["geometry_types"], {"Polygon": 1, "MultiPolygon": 1})
        self.assertIn("basin", result["property_names"])

    def test_list_of_dicts_summary(self):
        result = summarize_json([{"district": "A", "area": 1}, {"district": "B", "area": 2}])
        self.assertEqual(result["record_count"], 2)
        self.assertEqual(result["property_names"], ["area", "district"])

    def test_sanitizes_query_and_embedded_firms_key(self):
        self.assertEqual(safe_url("https://example.test/api/x?token=secret#x"), "https://example.test/api/x")
        self.assertIn("[REDACTED]", safe_url("https://firms.modaps.eosdis.nasa.gov/api/area/csv/secret-key/VIIRS"))

    def test_wms_capabilities_summary(self):
        xml = b'<WMS_Capabilities><Capability><Layer><Name>test:layer</Name><Title>Example Layer</Title></Layer></Capability></WMS_Capabilities>'
        result = parse_capabilities(xml)
        self.assertEqual(result["named_layers_or_features"], ["test:layer"])
        self.assertIn("Example Layer", result["titles"])


if __name__ == "__main__":
    unittest.main()
