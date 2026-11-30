import unittest

from scripts.fetch_usgs_analog_reference import (
    build_feature_collection,
    chunked,
    object_id_field,
    to_geojson_feature,
)


class USGSAnalogReferenceTests(unittest.TestCase):
    def setUp(self):
        self.ids = [2, 5]
        self.rows = [
            {
                "attributes": {"OBJECTID": 2, "SiteName": "Example A"},
                "geometry": {"x": -111.5, "y": 35.2},
            },
            {
                "attributes": {"OBJECTID": 5, "SiteName": "Example B"},
                "geometry": {"x": 72.4, "y": 31.6},
            },
        ]

    def test_object_id_field_uses_metadata_then_oid_type(self):
        self.assertEqual(object_id_field({"objectIdField": "OBJECTID"}), "OBJECTID")
        self.assertEqual(
            object_id_field({
                "fields": [
                    {"name": "SiteName", "type": "esriFieldTypeString"},
                    {"name": "OID", "type": "esriFieldTypeOID"},
                ]
            }),
            "OID",
        )

    def test_batches_are_bounded_and_complete(self):
        self.assertEqual(list(chunked([1, 2, 3, 4, 5], 2)), [[1, 2], [3, 4], [5]])
        result = build_feature_collection(self.rows, "OBJECTID", self.ids)
        self.assertEqual(result["type"], "FeatureCollection")
        self.assertEqual([feature["id"] for feature in result["features"]], self.ids)
        self.assertEqual(result["features"][0]["geometry"]["coordinates"], [-111.5, 35.2])
        self.assertEqual(result["features"][1]["properties"]["SiteName"], "Example B")

    def test_incomplete_or_duplicate_inventory_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "inventory incomplete"):
            build_feature_collection(self.rows[:1], "OBJECTID", self.ids)
        with self.assertRaisesRegex(ValueError, "contains duplicates"):
            build_feature_collection(self.rows, "OBJECTID", [2, 2])

    def test_out_of_range_coordinates_and_unrequested_ids_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "outside WGS84"):
            to_geojson_feature(
                {
                    "attributes": {"OBJECTID": 2},
                    "geometry": {"x": 400, "y": 35},
                },
                "OBJECTID",
                set(self.ids),
            )
        with self.assertRaisesRegex(ValueError, "unrequested object ID"):
            to_geojson_feature(
                {
                    "attributes": {"OBJECTID": 99},
                    "geometry": {"x": 72.4, "y": 31.6},
                },
                "OBJECTID",
                set(self.ids),
            )

    def test_missing_geometry_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "null or missing point geometry"):
            to_geojson_feature(
                {"attributes": {"OBJECTID": 2}, "geometry": None},
                "OBJECTID",
                set(self.ids),
            )


if __name__ == "__main__":
    unittest.main()
