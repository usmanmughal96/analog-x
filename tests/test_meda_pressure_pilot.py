import unittest

from scripts.ingest_meda_pressure_pilot import (
    parse_pds_label, product_urls, quantile, sol_bucket, summarize_csv,
)


class MedaPressurePilotTests(unittest.TestCase):
    def test_sol_buckets(self):
        self.assertEqual(sol_bucket(661), (660, 779))
        self.assertEqual(sol_bucket(1322), (1260, 1379))
        self.assertEqual(sol_bucket(1979), (1860, 1979))

    def test_derived_pressure_url(self):
        directory, csv_url, label_url = product_urls(661)
        self.assertIn("data_derived_env/sol_0660_0779/sol_0661/", directory)
        self.assertTrue(csv_url.endswith("WE__0661___________DER_PS__________________P01.CSV"))
        self.assertTrue(label_url.endswith("WE__0661___________DER_PS__________________P01.xml"))

    def test_label_fields_and_observation_time_metadata(self):
        label = b"""<Product_Observational><Identification_Area><logical_identifier>urn:test:pressure</logical_identifier><version_id>1.0</version_id></Identification_Area><Observation_Area><Time_Coordinates><start_date_time>2022-01-01T00:00:00Z</start_date_time><stop_date_time>2022-01-02T00:00:00Z</stop_date_time></Time_Coordinates><Mission_Area><Observation_Information><start_sol_number>00661</start_sol_number><start_solar_longitude unit="deg">1.2</start_solar_longitude></Observation_Information></Mission_Area></Observation_Area><File_Area_Observational><File><file_name>example.csv</file_name><file_size>123</file_size><md5_checksum>0123456789abcdef0123456789abcdef</md5_checksum></File><Table_Delimited><Record_Delimited><Field_Delimited><name>PRESSURE</name><unit>pascal</unit></Field_Delimited><Field_Delimited><name>PRESSURE UNCERTAINTY</name><unit>kelvin</unit></Field_Delimited></Record_Delimited></Table_Delimited></File_Area_Observational></Product_Observational>"""
        parsed = parse_pds_label(label)
        self.assertEqual(parsed["logical_identifier"], "urn:test:pressure")
        self.assertEqual(parsed["file"]["file_size"], 123)
        self.assertEqual(parsed["field_units"]["PRESSURE"], "pascal")
        self.assertEqual(parsed["field_units"]["PRESSURE_UNCERTAINTY"], "kelvin")
        self.assertEqual(parsed["time_range_utc"]["start_date_time"], "2022-01-01T00:00:00Z")
        self.assertEqual(parsed["mission_observation"]["start_sol_number"], "00661")

    def test_preserves_empty_and_documented_sentinel(self):
        raw = (
            b"SCLK,LMST,LTST,PRESSURE,PRESSURE_UNCERTAINTY,TRANSDUCER\n"
            b"1,0001M00:00:00,0000 23:17:20,700,,1\n"
            b"2,0001M00:00:01,0000 23:17:21,9999999999,,1\n"
        )
        report = summarize_csv(raw, {"PRESSURE": "pascal", "PRESSURE_UNCERTAINTY": "kelvin"})
        self.assertEqual(report["row_count"], 2)
        self.assertEqual(report["columns"]["PRESSURE"]["documented_9999999999_sentinel_values"], 1)
        self.assertEqual(report["columns"]["PRESSURE"]["finite_numeric_values_excluding_documented_sentinel"], 1)
        self.assertEqual(report["columns"]["PRESSURE_UNCERTAINTY"]["missing_values"], 2)
        self.assertEqual(report["time_columns"], ["SCLK", "LMST", "LTST"])
        self.assertFalse(report["quality_flag_fields_available"])

    def test_unexplained_extreme_is_flagged_not_discarded(self):
        raw = (
            b"SCLK,LMST,LTST,PRESSURE\n"
            b"1,0001M00:00:00,0000 23:17:20,700\n"
            b"2,0001M00:00:01,0000 23:17:21,999999999\n"
            b"3,0001M00:00:02,0000 23:17:22,701\n"
        )
        summary = summarize_csv(raw, {"PRESSURE": "pascal"})
        pressure = summary["columns"]["PRESSURE"]
        sclk = summary["columns"]["SCLK"]
        self.assertEqual(pressure["unexplained_extreme_values_abs_ge_1e6"], 1)
        self.assertEqual(sclk["unexplained_extreme_values_abs_ge_1e6"], 0)
        self.assertEqual(sclk["unexplained_extreme_examples"], [])
        self.assertEqual(pressure["finite_numeric_values_excluding_documented_sentinel"], 3)
        self.assertEqual(pressure["numeric_median"], 701)
        self.assertEqual(pressure["numeric_max_including_unexplained_extremes"], 999999999)
        self.assertEqual(pressure["unexplained_extreme_examples"][0]["csv_data_row_number"], 2)

    def test_quantiles(self):
        self.assertAlmostEqual(quantile([1, 2, 3, 4, 5], 0.05), 1.2)
        self.assertAlmostEqual(quantile([1, 2, 3, 4, 5], 0.95), 4.8)

    def test_malformed_label_fails_closed(self):
        with self.assertRaises(ValueError):
            parse_pds_label(b"<broken")


if __name__ == "__main__":
    unittest.main()
