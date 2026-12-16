import tempfile
import unittest
from pathlib import Path

from scripts.analyze_osdr_lunar_potato import (
    analyze_potato_harvest,
    describe,
    numeric,
    summarize_iss_tomato_design,
)


class OSDRLunarPotatoAnalysisTests(unittest.TestCase):
    def test_numeric_parser_keeps_below_detection_values_missing(self):
        self.assertEqual(numeric("2.5"), 2.5)
        self.assertIsNone(numeric(""))
        self.assertIsNone(numeric("<0.01"))

    def test_descriptive_statistics_report_sample_count_and_spread(self):
        result = describe([1.0, 2.0, 3.0])
        self.assertEqual(result["n"], 3)
        self.assertEqual(result["mean"], 2.0)
        self.assertEqual(result["median"], 2.0)
        self.assertEqual(result["minimum"], 1.0)
        self.assertEqual(result["maximum"], 3.0)
        self.assertIsNotNone(result["sample_sd"])

    def test_potato_harvest_groups_keep_medium_and_compost_distinct(self):
        content = (
            "Sample Name,total_wet_biomass,total_tuber_wet_biomass,harvest_index,number_of_tubers\n"
            "SAM_EXP1_HARVEST_74DAP_ADK_00_A,20,5,25,2\n"
            "SAM_EXP1_HARVEST_74DAP_ADK_00_B,22,6,27,3\n"
            "SAM_EXP1_HARVEST_74DAP_ADK_15_A,21,7,33,3\n"
            "SAM_EXP1_HARVEST_74DAP_ADK_30_A,23,8,35,3\n"
            "SAM_EXP1_HARVEST_74DAP_LMS_00_A,8,1,12,2\n"
            "SAM_EXP1_HARVEST_74DAP_LMS_00_B,10,2,20,3\n"
            "SAM_EXP1_HARVEST_74DAP_LMS_15_A,17,5,29,3\n"
            "SAM_EXP1_HARVEST_74DAP_LMS_30_A,25,10,40,4\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "harvest.csv"
            path.write_text(content, encoding="utf-8")
            result = analyze_potato_harvest(path)
        groups = {row["group_id"]: row for row in result["groups"]}
        self.assertEqual(groups["LMS_00"]["replicate_count"], 2)
        self.assertEqual(groups["LMS_00"]["outcomes"]["total_tuber_wet_biomass"]["mean"], 1.5)
        self.assertEqual(groups["LMS_30"]["outcomes"]["total_tuber_wet_biomass"]["mean"], 10.0)
        self.assertEqual(len(result["tuber_biomass_comparisons"]), 3)


    def test_potato_harvest_can_enforce_the_production_row_count(self):
        content = (
            "Sample Name,total_wet_biomass,total_tuber_wet_biomass,harvest_index,number_of_tubers\\n"
            "SAM_EXP1_HARVEST_74DAP_ADK_00_A,20,5,25,2\\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "harvest.csv"
            path.write_text(content, encoding="utf-8")
            with self.assertRaises(Exception):
                analyze_potato_harvest(path, expected_sample_count=27)

    def test_iss_tomato_crosswalk_preserves_sample_design_factors(self):
        content = (
            "Sample Name,Factor Value[Spaceflight],Factor Value[light regimen],Factor Value[Organism Part]\n"
            "s1,Space Flight,red-rich,Plant Leaves\n"
            "s2,Ground Control,blue-rich,Plant Roots\n"
            "s3,Space Flight,blue-rich,Plant Roots\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "runsheet.csv"
            path.write_text(content, encoding="utf-8")
            result = summarize_iss_tomato_design(path)
        self.assertEqual(result["sample_record_count"], 3)
        self.assertEqual(result["factor_counts"]["spaceflight_status"]["Space Flight"], 2)
        self.assertEqual(result["factor_counts"]["organism_part"]["Plant Roots"], 2)


if __name__ == "__main__":
    unittest.main()
