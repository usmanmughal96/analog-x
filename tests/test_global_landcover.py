import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import enrich_global_landcover as lc


class GlobalLandCoverTests(unittest.TestCase):
    def test_class_codes_are_explicit(self):
        self.assertEqual(lc.CLASSES[1],"water")
        self.assertEqual(lc.CLASSES[8],"bare_ground")
        self.assertEqual(lc.CLASSES[9],"snow_ice")
        self.assertEqual(lc.CLASSES[11],"rangeland")

    def test_bbox_is_wgs84_order(self):
        west,south,east,north=lc.candidate_bbox(28.5,62.6)
        self.assertLess(west,62.6)
        self.assertGreater(east,62.6)
        self.assertLess(south,28.5)
        self.assertGreater(north,28.5)
        self.assertTrue(-180<=west<east<=180)
        self.assertTrue(-90<=south<north<=90)

    def test_high_latitude_bbox_stays_bounded(self):
        west,south,east,north=lc.candidate_bbox(83.0,179.8)
        self.assertTrue(-180<=west<east<=180)
        self.assertTrue(-90<=south<north<=90)

    def test_landcover_cog_url_signing_replaces_expired_sas(self):
        href="https://example.test/file.tif?st=2026-11-28&se=2026-11-29&sp=rl&sv=old&sig=expired&view=rgb"
        token="?st=2026-12-02&se=2026-12-03&sp=rl&sv=new&sig=current"
        signed=lc.sign_href(href,token)
        self.assertIn("st=2026-12-02",signed)
        self.assertIn("se=2026-12-03",signed)
        self.assertIn("sig=current",signed)
        self.assertIn("view=rgb",signed)
        self.assertNotIn("2026-11-28",signed)
        self.assertNotIn("2026-11-29",signed)
        self.assertNotIn("sig=expired",signed)
        self.assertEqual(signed.count("sig="),1)

    def test_landcover_cog_url_signing_without_existing_query(self):
        token="?sig=abc"
        self.assertEqual(lc.sign_href("https://example.test/file.tif",token),"https://example.test/file.tif?sig=abc")

    def test_landcover_asset_provenance_redacts_temporary_sas(self):
        href="https://example.test/file.tif?st=2026-12-02&se=2026-12-03&sig=temporary"
        self.assertEqual(lc.public_asset_href(href),"https://example.test/file.tif")

    def test_stale_sas_is_not_reused_without_fresh_token(self):
        with self.assertRaisesRegex(ValueError,"expired or unknown SAS token"):
            lc.sign_href("https://example.test/file.tif?se=2026-11-29&sig=expired","")

    def test_stac_search_keeps_exact_2023_annual_tile(self):
        self.assertEqual(lc.item_year({"id":"33P-2023"}),2023)
        self.assertEqual(lc.item_year({"id":"33P-2022"}),2022)
        self.assertEqual(lc.item_year({"assets":{"data":{"href":"https://example.test/33P_20230101-20240101.tif"}}}),2023)
        self.assertIsNone(lc.item_year({"id":"33P"}))

    def test_error_sanitizer_removes_temporary_sas_query(self):
        error=RuntimeError("read failed at https://example.test/file.tif?st=2026-12-02&se=2026-12-03&sig=secret")
        safe=lc.sanitize_error(error)
        self.assertIn("https://example.test/file.tif",safe)
        self.assertNotIn("st=2026-12-02",safe)
        self.assertNotIn("se=2026-12-03",safe)
        self.assertNotIn("sig=secret",safe)

    def test_global_source_and_year_are_fixed(self):
        self.assertEqual(lc.COLLECTION,"io-lulc-annual-v02")
        self.assertIn("2023",lc.YEAR_START)
        self.assertIn("2024",lc.YEAR_END)


if __name__=="__main__":
    unittest.main()
