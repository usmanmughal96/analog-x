import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class OSDRBiologicalPageIntegrationTests(unittest.TestCase):
    def test_page_surfaces_verified_api_inventory_and_curated_downloads(self):
        page = (ROOT / "biological-analogs.html").read_text(encoding="utf-8")
        self.assertIn("osdr_processed_download_manifest.json", page)
        self.assertIn("osdr_lunar_potato_analysis.json", page)
        self.assertIn("iss-crosswalk", page)
        self.assertIn("spaceflight_light_tissue_crosswalk", page)
        self.assertIn("NASA API inventory:", page)
        self.assertIn("Every listed file has a computed SHA-256", page)

    def test_page_keeps_biological_evidence_out_of_terrain_ranking(self):
        page = (ROOT / "biological-analogs.html").read_text(encoding="utf-8")
        self.assertIn("Nothing here changes planetary candidate rankings.", page)
        self.assertIn("not a lunar surface test", page)
        self.assertIn("they are not astronaut clinical outcomes", page)


    def test_iss_chile_pepper_published_summary_is_bounded_and_linked(self):
        page = (ROOT / "biological-analogs.html").read_text(encoding="utf-8")
        report = json.loads((ROOT / "data/biology/osdr_lunar_potato_analysis.json").read_text(encoding="utf-8"))
        chile = report["iss_chile_pepper_published_findings"]
        self.assertIn('id="iss-chile-pepper"', page)
        self.assertEqual(chile["accession"], "OSD-772")
        self.assertEqual(chile["experiment"]["edible_fruit_count"], 26)
        self.assertEqual(chile["experiment"]["growth_duration_days"], 137)
        self.assertFalse(chile["experiment"]["simultaneous_ground_control"])
        self.assertFalse(chile["source_basis"]["raw_sequence_reanalysis_performed"])
        self.assertEqual(chile["osdr_inventory"]["raw_fastq_files"], 218)
        self.assertEqual(chile["published_results"]["potential_core_microbiome"]["identified_genera"], 13)
        self.assertEqual(chile["published_results"]["potential_core_microbiome"]["share_of_total_community_percent"], 4.5)
        self.assertTrue(chile["published_results"]["beta_diversity"]["less_than_50_percent_similarity_explained_by_grouping"])
        self.assertEqual(chile["published_results"]["beta_diversity"]["adonis_p_values"]["above_surface_tissue_types"], 0.001)
        self.assertEqual(chile["published_results"]["alpha_diversity"]["reported_rhizosphere_shannon_range"], [1.6, 2.1])
        self.assertIn("not a new ANALOG-X analysis of raw sequencing reads", " ".join(chile["limitations"]))


if __name__ == "__main__":
    unittest.main()
