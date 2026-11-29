import unittest
from scripts.ingest_suparco_public_api import safe_url, summarize_json, summarize_atmospheric_features, summarize_vector_tile, extract_waterways_client_config, parse_capabilities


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

    def test_atmospheric_summary_tracks_date_city_nulls_and_provenance(self):
        features = [
            {"id": "a.1", "geometry": {"type": "Point", "coordinates": [74.34, 31.55]},
             "properties": {"reading_date": "2018-01-18Z", "city": "Lahore", "pm25": 300.0}},
            {"id": "a.2", "geometry": {"type": "Point", "coordinates": [67.0, 24.86]},
             "properties": {"reading_date": "2018-01-18Z", "city": "Karachi", "pm25": None}},
            {"id": "a.3", "geometry": {"type": "Point", "coordinates": [74.34, 31.55]},
             "properties": {"reading_date": "2018-02-18Z", "city": "Lahore", "pm25": 150.0}},
            {"id": "a.4", "geometry": {"type": "Point", "coordinates": [67.0, 24.86]},
             "properties": {"reading_date": "2018-02-18Z", "city": "Karachi", "pm25": 80.0}},
        ]
        result = summarize_atmospheric_features(features)
        self.assertEqual(result["feature_count"], 4)
        self.assertEqual(result["date_min"], "2018-01-18Z")
        self.assertEqual(result["date_max"], "2018-02-18Z")
        self.assertEqual(result["unique_city_count"], 2)
        self.assertEqual(result["null_counts"]["pm25"], 1)
        self.assertEqual(result["coordinate_bounds_wgs84"]["west"], 67.0)
        self.assertEqual(result["measurement_provenance_fields_present"], [])
        self.assertIn("not specified", result["classification"])
        self.assertEqual(result["unique_month_count"], 2)
        self.assertEqual(result["city_month_pair_count"], 4)
        self.assertEqual(result["duplicate_city_month_records"], 0)
        self.assertEqual(result["records_per_city_min"], 2)
        self.assertEqual(result["records_per_city_max"], 2)
        self.assertEqual(result["reading_day_of_month_counts"], {"18": 2})
        self.assertIn("one record per location label per calendar month", result["record_cadence_interpretation"])

    def test_waterways_client_config_finds_base_and_related_urls_without_secrets(self):
        js = 'const V=window.location.origin+"/vector-api"; const img="https://api-aks.suparco.gov.pk/v1/base/satellite_with_labels/{z}/{x}/{y}.png"; fetch(V+"/api/v1/waterways/tiles/");'
        result = extract_waterways_client_config(js)
        self.assertEqual(result["runtime_base_candidates"], ["/vector-api"])
        self.assertIn("https://api-aks.suparco.gov.pk/v1/base/satellite_with_labels/{z}/{x}/{y}.png", result["related_https_urls"])
        self.assertEqual(result["tile_route_references"], 1)

    def test_vector_tile_summary_reports_layers_features_and_attributes(self):
        decoded = {
            "forest_cover_choropleth_2025": {
                "extent": 4096,
                "version": 2,
                "features": [
                    {"geometry": {"type": "Polygon", "coordinates": [[[1, 2], [3, 4], [5, 6]]]},
                     "properties": {"district": "Chagai", "fc_2025": 123.4, "geom_3857": "A" * 5000}},
                    {"geometry": {"type": "MultiPolygon", "coordinates": [[[[7, 8], [9, 10]]]]},
                     "properties": {"district": "Washuk", "fc_2025": 56.7, "name": "Washuk Forest"}},
                ]
            }
        }
        result = summarize_vector_tile(decoded)
        self.assertEqual(result["layer_count"], 1)
        self.assertEqual(result["feature_count"], 2)
        layer = result["layers"]["forest_cover_choropleth_2025"]
        self.assertEqual(layer["extent"], 4096)
        self.assertEqual(layer["geometry_types"], {"Polygon": 1, "MultiPolygon": 1})
        self.assertEqual(layer["property_names"], ["district", "fc_2025", "geom_3857", "name"])
        self.assertEqual(len(layer["sample_properties"]), 2)
        self.assertEqual(layer["geometry_coordinate_count"], 5)
        self.assertEqual(layer["unique_name_count"], 1)
        self.assertEqual(layer["name_examples"], ["Washuk Forest"])
        self.assertNotIn("geom_3857", layer["sample_properties"][0])
        self.assertNotIn("A" * 100, str(layer["sample_properties"]))

    def test_wms_capabilities_summary(self):
        xml = b'<WMS_Capabilities><Capability><Layer><Name>test:layer</Name><Title>Example Layer</Title></Layer></Capability></WMS_Capabilities>'
        result = parse_capabilities(xml)
        self.assertEqual(result["named_layers_or_features"], ["test:layer"])
        self.assertIn("Example Layer", result["titles"])


if __name__ == "__main__":
    unittest.main()
