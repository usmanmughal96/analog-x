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


if __name__ == "__main__":
    unittest.main()
