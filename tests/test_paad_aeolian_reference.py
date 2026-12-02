import csv
import json
import tempfile
import unittest
from pathlib import Path

from scripts.analyze_paad_aeolian_reference import (
    build_analysis,
    nearest_shortlist_centres,
    read_paad,
    valid_site_rows,
)


HEADER = [
    "Country",
    "Field_Site",
    "Description_of_Location",
    "Dune_Type",
    "Sand_Source",
    "Composition_of_Sand",
    "Center_Latitude",
    "Center_Longitude",
    "Elevation",
    "Areal_Coverage",
    "Köppen_Geiger_Climate_Classification",
    "References",
]


def write_paad(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=HEADER)
        writer.writeheader()
        writer.writerows(rows)


def make_row(name, latitude, longitude, **overrides):
    row = {
        "Country": "USA",
        "Field_Site": name,
        "Description_of_Location": "Published representative dune-field context",
        "Dune_Type": "B",
        "Sand_Source": "Colorado River-derived sediment",
        "Composition_of_Sand": "Quartz-rich",
        "Center_Latitude": str(latitude),
        "Center_Longitude": str(longitude),
        "Elevation": "90",
        "Areal_Coverage": "~2600 (source text; units not normalized)",
        "Köppen_Geiger_Climate_Classification": "Hot arid desert",
        "References": "Published references",
    }
    row.update(overrides)
    return row


class PAADAeolianReferenceTests(unittest.TestCase):
    def test_reads_45_rows_and_preserves_raw_reference_attributes(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "paad.csv"
            rows = [
                make_row("Dune A", 32.9290, -115.0640),
                make_row("Dune B", -77.5599, 161.8502, Dune_Type="MG, RP"),
            ]
            write_paad(path, rows)
            source_rows, digest = read_paad(path)
            self.assertEqual(len(source_rows), 2)
            self.assertEqual(len(digest), 64)
            features, rejected = valid_site_rows(source_rows)
            self.assertEqual(len(features), 2)
            self.assertEqual(rejected, [])
            self.assertEqual(features[0]["geometry"]["coordinates"], [-115.064, 32.929])
            self.assertEqual(features[1]["properties"]["Dune_Type"], "MG, RP")
            self.assertEqual(
                features[0]["properties"]["Areal_Coverage"],
                "~2600 (source text; units not normalized)",
            )

    def test_rejects_invalid_or_missing_center_coordinates_without_silent_fixing(self):
        rows = [
            make_row("Good", 34.0, -112.0),
            make_row("Bad latitude", 91, -112.0),
            make_row("Missing longitude", 34.0, ""),
        ]
        features, rejected = valid_site_rows(rows)
        self.assertEqual(len(features), 1)
        self.assertEqual(len(rejected), 2)
        self.assertEqual(
            rejected[0]["reason"],
            "invalid_name_country_or_wgs84_coordinates",
        )

    def test_nearest_shortlist_centres_are_context_not_labels(self):
        features, rejected = valid_site_rows([make_row("Dune A", 32.9290, -115.0640)])
        self.assertEqual(rejected, [])
        global_data = {
            "targets": {
                "moon": {
                    "candidate_windows": [{
                        "id": "moon-near",
                        "global_sample_rank": 5,
                        "latitude": 32.9291,
                        "longitude": -115.0641,
                        "core_terrain_index": 97.5,
                    }]
                },
                "mars": {
                    "candidate_windows": [{
                        "id": "mars-far",
                        "global_sample_rank": 9,
                        "latitude": 50.0,
                        "longitude": -100.0,
                        "core_terrain_index": 91.0,
                    }]
                },
            }
        }
        report = nearest_shortlist_centres(features, global_data)
        self.assertEqual(report["status"], "nearest_shortlist_centres_computed")
        self.assertEqual(report["moon"]["results"][0]["nearest_candidate_id"], "moon-near")
        self.assertLess(report["moon"]["results"][0]["nearest_candidate_center_distance_km"], 0.1)
        self.assertEqual(report["mars"]["results"][0]["nearest_candidate_id"], "mars-far")
        self.assertEqual(report["auc_eligible_labels"], 0)
        self.assertTrue(report["limitations"])

    def test_build_analysis_reports_source_counts_and_no_project_labels(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "paad.csv"
            write_paad(path, [
                make_row("Dune A", 32.9290, -115.0640),
                make_row("Dune B", 33.0, -115.1, Country="Mexico", Dune_Type="TR, S"),
            ])
            global_path = Path(temp) / "global.json"
            global_path.write_text(json.dumps({
                "targets": {
                    "moon": {"candidate_windows": [{
                        "id": "moon-a", "latitude": 32.9, "longitude": -115.0,
                        "global_sample_rank": 1,
                    }]},
                    "mars": {"candidate_windows": [{
                        "id": "mars-a", "latitude": 40.0, "longitude": -100.0,
                        "global_sample_rank": 2,
                    }]},
                }
            }), encoding="utf-8")
            geojson, report = build_analysis(path, global_path)
            self.assertEqual(report["inventory"]["source_record_count"], 2)
            self.assertEqual(report["inventory"]["valid_coordinate_feature_count"], 2)
            self.assertEqual(report["inventory"]["country_record_counts"], {"Mexico": 1, "USA": 1})
            self.assertEqual(len(geojson["features"]), 2)
            self.assertEqual(report["governance"]["benchmark_labels_created"], 0)
            self.assertEqual(report["governance"]["analogx_physical_field_observations_created"], 0)
            self.assertEqual(report["candidate_shortlist_proximity"]["auc_eligible_labels"], 0)

    def test_malformed_global_data_returns_unavailable_not_false_success(self):
        features, _ = valid_site_rows([make_row("Dune A", 32.9290, -115.0640)])
        report = nearest_shortlist_centres(features, None)
        self.assertEqual(report["status"], "global_discovery_unavailable")
        self.assertEqual(report["moon"]["candidate_count"], 0)


if __name__ == "__main__":
    unittest.main()
