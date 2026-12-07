import unittest

from scripts.analyze_paired_site_boundaries import analyze_payload

PROTOCOL = {
    "protocol_id": "AX-PAIRED-HAMUN-001",
    "design": {"minimum_matched_transect_pairs": 3},
}


def field_boundary(arm, pair_id, transect_id, code, sha):
    return {
        "record_type": "transect_boundary_reference",
        "experiment_id": "AX-PAIRED-HAMUN-001",
        "candidate_id": "hamun_i_mashkel",
        "arm_code": arm,
        "boundary_record_id": f"B-{arm}-{pair_id}",
        "matched_pair_id": pair_id,
        "transect_id": transect_id,
        "frozen_orbital_boundary_code": code,
        "frozen_orbital_boundary_sha256": sha,
        "observer_code": "OBSERVER-TEST",
        "permission_status": "Synthetic permit notes for unit test only",
        "permission_decision": "documented_for_activity",
        "safety_observations": "Synthetic fixture only",
        "blinding_confirmation": True,
        "field_reference_vertices": [
            {
                "vertex_id": f"{arm}-{pair_id}-V{i:02d}",
                "latitude_wgs84": 27.0 + i * 0.0001,
                "longitude_wgs84": 64.0 + (0.0001 if arm == "A" else 0.0002),
                "coordinate_accuracy_m": 2.5,
                "measurement_time_utc": "2026-12-07T07:05:00.000Z",
                "observer_code": "OBSERVER-TEST",
            }
            for i in range(10)
        ],
    }


def orbital_feature(arm, pair_id, transect_id, code, longitude_offset):
    return {
        "type": "Feature",
        "properties": {
            "boundary_code": code,
            "candidate_id": "hamun_i_mashkel",
            "arm_code": arm,
            "matched_pair_id": pair_id,
            "transect_id": transect_id,
            "image_pixel_size_m": 10.0,
            "georegistration_uncertainty_m": 3.0,
            "source_scene_ids": ["SYNTHETIC-SCENE-ONLY"],
        },
        "geometry": {
            "type": "LineString",
            "coordinates": [
                [64.0 + longitude_offset, 27.0],
                [64.0 + longitude_offset, 27.002],
            ],
        },
    }


class PairedBoundaryAnalysisTests(unittest.TestCase):
    def test_computes_field_to_orbit_errors_and_pair_differences_in_metres(self):
        sha = "a" * 64
        boundaries = []
        features = []
        for number in range(1, 4):
            pair = f"PAIR-{number:02d}"
            boundaries.append(field_boundary("A", pair, f"A-T{number}", f"MAP-A-{number}", sha))
            boundaries.append(field_boundary("B", pair, f"B-T{number}", f"MAP-B-{number}", sha))
            features.append(orbital_feature("A", pair, f"A-T{number}", f"MAP-A-{number}", 0.0001))
            features.append(orbital_feature("B", pair, f"B-T{number}", f"MAP-B-{number}", 0.0002))
        field_payload = {"project": "ANALOG-X", "observations": [], "transect_boundaries": boundaries}
        orbital_payload = {
            "type": "FeatureCollection",
            "properties": {
                "protocol_id": "AX-PAIRED-HAMUN-001",
                "frozen_at_utc": "2026-12-07T06:00:00.000Z",
                "map_analyst_code": "MAP-ANALYST-TEST",
                "source_scene_ids": ["SYNTHETIC-SCENE-ONLY"],
            },
            "features": features,
        }
        result = analyze_payload(
            field_payload,
            orbital_payload,
            PROTOCOL,
            orbital_file_sha256=sha,
            projected_crs="EPSG:32641",
        )
        primary = result["primary_outcome"]
        self.assertEqual(len(primary["transect_results"]), 6)
        self.assertEqual(primary["complete_matched_pair_count"], 3)
        self.assertTrue(primary["minimum_pair_count_met"])
        self.assertEqual(len(primary["matched_pair_differences"]), 3)
        self.assertIsNotNone(primary["median_arm_a_minus_arm_b_error_m"])
        self.assertEqual(result["independent_review_status"], "not_performed_by_this_script")
        self.assertIn("uncertainty_components_not_combined", result)

    def test_rejects_mismatched_frozen_map_checksum(self):
        sha = "a" * 64
        field_payload = {
            "project": "ANALOG-X",
            "observations": [],
            "transect_boundaries": [field_boundary("A", "PAIR-01", "T1", "MAP-A", "b" * 64)],
        }
        orbital_payload = {
            "type": "FeatureCollection",
            "properties": {
                "protocol_id": "AX-PAIRED-HAMUN-001",
                "frozen_at_utc": "2026-12-07T06:00:00.000Z",
                "map_analyst_code": "MAP-ANALYST-TEST",
                "source_scene_ids": ["SYNTHETIC-SCENE-ONLY"],
            },
            "features": [orbital_feature("A", "PAIR-01", "T1", "MAP-A", 0.0001)],
        }
        with self.assertRaisesRegex(ValueError, "SHA-256 does not match"):
            analyze_payload(
                field_payload,
                orbital_payload,
                PROTOCOL,
                orbital_file_sha256=sha,
                projected_crs="EPSG:32641",
            )

    def test_rejects_geographic_crs_for_metre_distance_reporting(self):
        with self.assertRaisesRegex(ValueError, "projected CRS"):
            analyze_payload(
                {"project": "ANALOG-X", "observations": [], "transect_boundaries": [{}]},
                {
                    "type": "FeatureCollection",
                    "properties": {
                        "protocol_id": "AX-PAIRED-HAMUN-001",
                        "frozen_at_utc": "2026-12-07T06:00:00.000Z",
                        "map_analyst_code": "MAP-ANALYST-TEST",
                        "source_scene_ids": ["SYNTHETIC-SCENE-ONLY"],
                    },
                    "features": [],
                },
                PROTOCOL,
                orbital_file_sha256="a" * 64,
                projected_crs="EPSG:4326",
            )


if __name__ == "__main__":
    unittest.main()
