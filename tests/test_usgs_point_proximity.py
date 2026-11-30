import unittest

from scripts.build_quantitative_validation import usgs_analog_point_proximity_report


class USGSPointProximityTests(unittest.TestCase):
    def setUp(self):
        self.global_data = {
            "targets": {
                "moon": {
                    "candidate_windows": [
                        {
                            "id": "moon-near",
                            "global_sample_rank": 3,
                            "latitude": 34.74118,
                            "longitude": -116.37375,
                            "core_terrain_index": 95.2,
                            "window_footprint_km": 5.55,
                        },
                        {
                            "id": "moon-far",
                            "global_sample_rank": 1,
                            "latitude": 45.0,
                            "longitude": -100.0,
                            "core_terrain_index": 99.8,
                            "window_footprint_km": 5.55,
                        },
                    ]
                },
                "mars": {
                    "candidate_windows": [
                        {
                            "id": "mars-near-pisgah",
                            "global_sample_rank": 9,
                            "latitude": 34.75,
                            "longitude": -116.37,
                            "core_terrain_index": 88.0,
                            "window_footprint_km": 5.55,
                        },
                        {
                            "id": "mars-near-baugur-geometry",
                            "global_sample_rank": 10,
                            "latitude": 64.8910229,
                            "longitude": -16.8511133,
                            "core_terrain_index": 87.0,
                            "window_footprint_km": 5.55,
                        },
                        {
                            "id": "mars-near-baugur-attributes",
                            "global_sample_rank": 11,
                            "latitude": 64.85942,
                            "longitude": -16.85907,
                            "core_terrain_index": 86.0,
                            "window_footprint_km": 5.55,
                        }
                    ]
                },
            }
        }
        self.reference = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "id": 191,
                    "geometry": {"type": "Point", "coordinates": [-116.37375, 34.74118]},
                    "properties": {
                        "Name": "Pisgah Lava Flow",
                        "AnalogType": "Volcanic",
                        "AnalogBody": " ",
                        "Lat": 34.7412,
                        "Lon": -116.374,
                    },
                },
                {
                    "type": "Feature",
                    "id": 214,
                    "geometry": {"type": "Point", "coordinates": [-16.8511133, 64.8910229]},
                    "properties": {
                        "Name": "Baugur",
                        "AnalogType": "Volcanic",
                        "AnalogBody": None,
                        "Lat": 64.85942,
                        "Lon": -16.85907,
                    },
                },
            ],
        }

    def test_reports_nearest_centres_without_assigning_labels(self):
        report = usgs_analog_point_proximity_report(self.global_data, self.reference)
        self.assertEqual(report["status"], "nearest_candidate_centres_computed")
        self.assertEqual(report["moon"]["reference_point_count"], 2)
        pisgah = report["moon"]["points"][0]
        self.assertEqual(
            pisgah["nearest_shortlisted_candidate_from_feature_geometry"]["candidate_id"],
            "moon-near",
        )
        self.assertFalse(pisgah["coordinate_review_required"])
        self.assertEqual(report["auc_eligible_labels"], 0)
        self.assertTrue(any("not a polygon intersection" in item for item in report["limitations"]))

    def test_coordinate_conflict_preserves_both_nearest_results(self):
        report = usgs_analog_point_proximity_report(self.global_data, self.reference)
        baugur = report["mars"]["points"][1]
        self.assertTrue(baugur["coordinate_review_required"])
        self.assertGreater(baugur["geometry_attribute_offset_km"], 3.5)
        self.assertIsNotNone(baugur["nearest_shortlisted_candidate_from_feature_geometry"])
        self.assertIsNotNone(baugur["nearest_shortlisted_candidate_from_source_attributes"])
        self.assertEqual(
            baugur["nearest_shortlisted_candidate_from_feature_geometry"]["candidate_id"],
            "mars-near-baugur-geometry",
        )
        self.assertEqual(
            baugur["nearest_shortlisted_candidate_from_source_attributes"]["candidate_id"],
            "mars-near-baugur-attributes",
        )

    def test_no_shortlist_rows_returns_null_nearest_candidates(self):
        data = {
            "targets": {
                "moon": {"candidate_windows": []},
                "mars": {"candidate_windows": []},
            }
        }
        report = usgs_analog_point_proximity_report(data, self.reference)
        self.assertIsNone(
            report["moon"]["points"][0]["nearest_shortlisted_candidate_from_feature_geometry"]
        )

    def test_malformed_point_geometry_is_rejected(self):
        bad = {
            "type": "FeatureCollection",
            "features": [{
                "type": "Feature",
                "id": 1,
                "geometry": {"type": "Polygon", "coordinates": []},
                "properties": {},
            }],
        }
        with self.assertRaisesRegex(ValueError, "must have Point geometry"):
            usgs_analog_point_proximity_report(self.global_data, bad)


if __name__ == "__main__":
    unittest.main()
