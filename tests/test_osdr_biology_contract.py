import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class OSDRBiologicalAnalogsContractTests(unittest.TestCase):
    def test_registry_is_explicit_about_discovery_and_ingestion_state(self):
        data = json.loads((ROOT / "data/biology/osdr_study_registry.json").read_text(encoding="utf-8"))
        self.assertTrue(data["status"].startswith("official_nasa_inventory_verified_curated_processed_subset_downloaded_"))
        self.assertEqual(len(data["studies"]), 15)
        self.assertEqual(data["study_count"], 15)
        self.assertEqual(data["api"]["file_inventory_study_count"], 15)
        self.assertEqual(data["api"]["file_inventory_record_count"], 2394)
        self.assertEqual(data["open_science_challenge"]["tracks"], ["precision_health", "space_crops"])
        self.assertEqual(next(s for s in data["studies"] if s["id"] == "OSD-773")["track"], "space_crops")
        ids = {study["id"] for study in data["studies"]}
        self.assertTrue({"OSD-750", "OSD-883", "OSD-856", "OSD-855", "OSD-772", "OSD-767", "OSD-766", "OSD-948", "OSD-971", "OSD-773", "OSD-895", "OSD-1003", "OSD-984", "OSD-1018", "OSD-1010"}.issubset(ids))
        for study in data["studies"]:
            self.assertTrue(study["official_url"].startswith("https://osdr.nasa.gov/"))
            self.assertTrue(study["api_metadata_url"].startswith("https://osdr.nasa.gov/osdr/data/osd/meta/"))
            self.assertTrue(study["api_files_url"].startswith("https://osdr.nasa.gov/osdr/data/osd/files/"))
            if study["id"] in {"OSD-750", "OSD-767", "OSD-1018"}:
                self.assertIn(study["data_state"], {
                    "selected_processed_tables_downloaded_sha256_verified_descriptive_profile_complete",
                    "selected_processed_tables_downloaded_sha256_verified_descriptive_analysis_complete",
                })
            else:
                self.assertEqual(study["data_state"], "metadata_and_file_inventory_captured_science_file_analysis_pending")
            self.assertTrue(study["limits"])

    def test_biology_is_not_mixed_into_planetary_terrain_ranking(self):
        data = json.loads((ROOT / "data/biology/osdr_study_registry.json").read_text(encoding="utf-8"))
        self.assertIn("not part of the Earth-Moon-Mars terrain ranking", data["scope"])
        self.assertTrue(any("not a geomorphic Earth analogue" in rule for rule in data["interpretation_rules"]))
        self.assertTrue(any("No OSDR result is used as a feature, label, training target" in rule for rule in data["interpretation_rules"]))

    def test_page_links_registry_api_and_methodology(self):
        page = (ROOT / "biological-analogs.html").read_text(encoding="utf-8")
        self.assertIn("data/biology/osdr_study_registry.json", page)
        self.assertIn("osdr.nasa.gov/osdr/data/osd/meta/{accession}", page)
        self.assertIn("data-track=\"precision_health\"", page)
        self.assertIn("BIOdata-API documentation", page)
        self.assertIn("osdr.nasa.gov/osdr/data/osd/files/{accession}", page)
        self.assertIn("OSDR_BIOLOGICAL_ANALOGS.md", page)
        self.assertIn("Nothing here changes planetary candidate rankings.", page)
        self.assertIn("data/biology/osdr_acquisition_report.json", page)
        self.assertIn("data/biology/osdr_study_metadata_summary.json", page)
        report = json.loads((ROOT / "data/biology/osdr_acquisition_report.json").read_text(encoding="utf-8"))
        summary = json.loads((ROOT / "data/biology/osdr_study_metadata_summary.json").read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "complete")
        self.assertEqual(report["study_count_captured"], 15)
        self.assertEqual(report["total_file_records_discovered"], 2394)
        self.assertEqual(summary["study_count"], 15)
        self.assertEqual(summary["total_file_references"], 2394)
        self.assertEqual(summary["inventory_validation"]["studies_with_complete_file_inventory"], 15)
        service_worker = (ROOT / "service-worker.js").read_text(encoding="utf-8")
        self.assertIn('CACHE_VERSION="analogx-offline-v52"', service_worker)
        self.assertIn('"./data/biology/osdr_acquisition_report.json"', service_worker)
        self.assertIn('"./data/biology/osdr_study_metadata_summary.json"', service_worker)

    def test_source_registry_has_osdr_as_partially_processed(self):
        sources = json.loads((ROOT / "data/source_registry.json").read_text(encoding="utf-8"))["sources"]
        record = next(item for item in sources if item["id"] == "nasa_osdr_biological")
        self.assertEqual(record["state"], "partially_processed")
        limitations = " ".join(record["limitations"]).lower()
        self.assertIn("only 20 explicitly allow-listed", limitations)
        self.assertIn("other study files remain inventory-only", limitations)
        self.assertIn("no restricted/hidden records or large raw fastq/bam archives were downloaded", limitations)
