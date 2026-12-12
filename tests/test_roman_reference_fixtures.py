from __future__ import annotations

import unittest
from scripts.validate_roman_reference_fixtures import (
    COMMIT,
    RELEASE,
    build_report,
)


class RomanReferenceParserFixtureTests(unittest.TestCase):
    def test_version_pinned_oem_and_ecsv_fixtures_parse(self):
        report = build_report()
        self.assertEqual(report["status"], "parser_compatibility_passed_reference_only")
        self.assertEqual(report["upstream"]["commit"], COMMIT)
        self.assertEqual(report["upstream"]["release_version"], RELEASE)
        self.assertEqual(report["formats"]["ccsds_oem"]["center_name"], "Earth")
        self.assertEqual(report["formats"]["ccsds_oem"]["reference_frame"], "EME2000")
        self.assertEqual(report["formats"]["ccsds_oem"]["time_system"], "UTC")
        self.assertEqual(report["formats"]["ccsds_oem"]["state_vector_rows_checked"], 1)
        self.assertEqual(report["formats"]["ecsv_slew_settle"]["column_count"], 2)
        self.assertEqual(report["formats"]["ecsv_wfi_quantum_efficiency"]["column_count"], 19)
        self.assertEqual(report["formats"]["ecsv_wfi_quantum_efficiency"]["data_rows_checked"], 1)

    def test_roman_reference_values_are_never_promoted_to_operational_inputs(self):
        report = build_report()
        self.assertTrue(all(
            section["reference_only"]
            for section in report["formats"].values()
        ))
        self.assertTrue(any("not lunar" in item for item in report["reuse_boundaries"]))
        self.assertTrue(any("do not calibrate" in item for item in report["reuse_boundaries"]))


if __name__ == "__main__":
    unittest.main()
