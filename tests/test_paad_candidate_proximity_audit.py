from __future__ import annotations

import csv
import hashlib
import json
import math
import tempfile
import unittest
from pathlib import Path

from scripts.audit_paad_candidate_proximity import (
    build,
    distance_summary,
    haversine_km,
    nearest,
)


class PaadCandidateProximityAuditTests(unittest.TestCase):
    def test_haversine_one_equatorial_degree(self):
        distance = haversine_km(
            {"latitude": 0.0, "longitude": 0.0},
            {"latitude": 0.0, "longitude": 1.0},
        )
        self.assertAlmostEqual(distance, 111.195, places=2)

    def test_nearest_preserves_candidate_identity(self):
        site = {"latitude": 0.0, "longitude": 0.0}
        candidates = [
            {"id": "far", "latitude": 1.0, "longitude": 1.0, "shortlist_rank": 9},
            {"id": "near", "latitude": 0.0, "longitude": 0.1, "shortlist_rank": 2},
        ]
        result = nearest(site, candidates)
        self.assertEqual(result["candidate_id"], "near")
        self.assertEqual(result["shortlist_rank"], 2)
        self.assertAlmostEqual(result["distance_km"], 11.119, places=2)

    def test_distance_summary_is_deterministic(self):
        result = distance_summary([1.0, 2.0, 3.0, 4.0])
        self.assertEqual(result["n"], 4)
        self.assertEqual(result["median_km"], 2.5)
        self.assertEqual(result["within_5_55_km"], 4)
        self.assertEqual(result["within_25_km"], 4)

    def test_build_keeps_source_row_shape_exceptions_visible_and_creates_no_labels(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            csv_path = root / (
                "data/validation/sciencebase_priority_data/usgs_paad_2023/"
                "Planetary Aeolian Analog Database_core attributes.csv"
            )
            csv_path.parent.mkdir(parents=True)
            headers = [
                "Country", "Field_Site", "Description_of_Location", "Dune_Type",
                "Sand_Source", "Composition_of_Sand", "Center_Latitude",
                "Center_Longitude", "Elevation", "Areal_Coverage",
                "Köppen_Geiger_Climate_Classification", "References",
            ]
            with csv_path.open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(headers)
                for index in range(45):
                    row = [
                        "Testland", f"Test dune {index:02d}", "Test location", "B",
                        "Test sand source", "Test composition", 0.0, index * 0.001,  # All 45 fixture centres remain within 5.55 km of the origin.
                        100, "n/a", "Hot arid desert", "Test reference",
                    ]
                    if index == 0:
                        row.append("extra source field retained")
                    writer.writerow(row)

            inventory = {
                "sources": [{
                    "source_id": "usgs_paad_2023",
                    "item_id": "fixture-item",
                    "files": [{
                        "filename": "paad.csv",
                        "download": {"sha256": hashlib.sha256(csv_path.read_bytes()).hexdigest(), "bytes_read": csv_path.stat().st_size},
                    }],
                }]
            }
            discovery = {"targets": {"mars": {"candidate_windows": [
                {"id": f"terrain-{i}", "latitude": 0.0, "longitude": 0.0, "shortlist_rank": i + 1,
                 "core_terrain_index": 1.0}
                for i in range(1200)
            ]}}}
            surface = [
                {"id": f"surface-{i}", "latitude": 0.0, "longitude": 0.0,
                 "terrain_rank_before_screen": i + 1,
                 "climate_status": "climate_context_pass" if i < 35 else "climate_context_fail"}
                for i in range(36)
            ]
            screen = {"targets": {"mars": {"surface_candidates": surface}}}
            for path, data in [
                (root / "data/validation/sciencebase_priority_data_inventory.json", inventory),
                (root / "data/global_discovery/global_discovery.json", discovery),
                (root / "data/global_discovery/environmental_screen.json", screen),
            ]:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(data), encoding="utf-8")

            report = build(root)
            self.assertEqual(report["source"]["observed_records"], 45)
            self.assertEqual(report["source"]["unique_countries"], 1)
            self.assertEqual(report["source"]["rows_with_field_count_mismatch"], 1)
            self.assertEqual(report["source"]["csv_schema_audit"]["coordinate_rows_valid"], 45)
            self.assertEqual(report["source"]["csv_schema_audit"]["rows_with_field_count_mismatch"], 1)
            self.assertEqual(len(report["results"]), 45)
            self.assertEqual(report["candidate_sets"]["mars_terrain_shortlist"]["count"], 1200)
            self.assertEqual(report["candidate_sets"]["mars_surface_screen"]["count"], 36)
            self.assertEqual(report["candidate_sets"]["mars_climate_proxy_pass"]["count"], 35)
            self.assertEqual(report["method"]["labels_created"], 0)
            self.assertFalse(report["method"]["auc_computed"])
            self.assertEqual(report["summary"]["distance_to_nearest_candidate_km"]["mars_terrain_shortlist"]["within_5_55_km"], 45)


if __name__ == "__main__":
    unittest.main()
