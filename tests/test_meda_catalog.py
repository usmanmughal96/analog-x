import hashlib
import unittest

from scripts.audit_meda_catalog import build_report, parse_inventory, select_spread


class MEDACatalogTests(unittest.TestCase):
    def sample_inventory(self):
        return (
            "member_status,lid_reference\n"
            "PRESENT,urn:nasa:pds:mars2020_meda:data_calibrated_env:we__0001___________cal_ats_________________p::1.0\n"
            "PRESENT,urn:nasa:pds:mars2020_meda:data_calibrated_env:we__0001___________cal_wind________________p::1.0\n"
            "PRESENT,urn:nasa:pds:mars2020_meda:data_calibrated_env:we__0002___________cal_ws1__________________p::1.0\n"
            "PRESENT,urn:nasa:pds:mars2020_meda:data_calibrated_env:we__0002___________cal_eng_________________p::1.0\n"
            "PRESENT,urn:nasa:pds:mars2020_meda:data_calibrated_env:we__0001___________cal_ps__________________p::1.0\n"
            "PRESENT,urn:nasa:pds:mars2020_meda:data_calibrated_env:we__1739___________cal_rhs_________________p::1.0\n"
        ).encode("utf-8")

    def test_select_spread_is_deterministic_and_bounded(self):
        self.assertEqual(select_spread([], 4), [])
        self.assertEqual(select_spread([2, 9], 4), [2, 9])
        self.assertEqual(select_spread(list(range(10)), 4), [0, 3, 6, 9])

    def test_parser_counts_distinct_products_and_keeps_sensor_groups_separate(self):
        result = parse_inventory(self.sample_inventory())
        self.assertEqual(result["unique_product_lids"], 6)
        self.assertEqual(result["distinct_sol_count"], 3)
        self.assertEqual(result["sol_range"], {"minimum": 1, "maximum": 1739})
        self.assertEqual(result["sensor_product_counts"]["air_temperature"], 1)
        self.assertEqual(result["sensor_product_counts"]["wind"], 2)
        self.assertEqual(result["sensor_product_counts"]["engineering"], 1)
        self.assertEqual(result["sensor_product_counts"]["pressure"], 1)
        self.assertEqual(result["sensor_product_counts"]["relative_humidity"], 1)
        self.assertEqual(result["unclassified_product_count"], 0)
        self.assertEqual(result["stratified_sol_examples"][0]["sol"], 1)

    def test_parser_rejects_empty_or_wrong_collection(self):
        with self.assertRaisesRegex(ValueError, "No calibrated MEDA"):
            parse_inventory(b"member_status,lid_reference\nPRESENT,urn:nasa:pds:other:collection:x\n")
        with self.assertRaises(ValueError):
            parse_inventory(b"\xff")

    def test_report_remains_metadata_only_and_never_claims_measurement_ingestion(self):
        raw = self.sample_inventory()
        report = build_report(raw, {"last_modified": "Tue, 08 Dec 2026 08:54:00 GMT"})
        self.assertEqual(report["status"], "metadata_only")
        snapshot = report["source"]["collection_metadata_snapshot"]
        self.assertEqual(snapshot["collection_version"], "17.0")
        self.assertEqual(snapshot["observed_on"], "2026-12-25")
        self.assertEqual(snapshot["versioned_collection_stop_utc"], "2026-09-14T02:47:18.129Z")
        quality = report["sensor_quality_rules"]
        self.assertEqual(quality["relative_humidity"]["exclude_sol_before"], 63)
        self.assertEqual(quality["wind"]["exclude_sol_before"], 36)
        self.assertIn("9999999999", " ".join(quality["missing_values"]))
        self.assertTrue(any("Sol 36" in item for item in report["follow_up"]["avoid"]))
        self.assertTrue(any("Sol 63" in item for item in report["follow_up"]["avoid"]))
        self.assertEqual(report["retrieval"]["inventory_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertTrue(report["retrieval"]["inventory_downloaded"])
        self.assertEqual(report["science_payload"]["measurement_rows_decoded"], 0)
        self.assertFalse(report["science_payload"]["scientific_summaries_generated"])
        self.assertIn("not a global Mars weather network", " ".join(report["limitations"]))


if __name__ == "__main__":
    unittest.main()
