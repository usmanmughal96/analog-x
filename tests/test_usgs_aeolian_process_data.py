import csv
import tempfile
import unittest
from pathlib import Path

from scripts.analyze_usgs_aeolian_process_data import FILES, REQUIRED, build_report, paired_drying_response


def write_table(root, key, rows):
    folder, filename = FILES[key]
    path = root / folder / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    headers = list(REQUIRED[key])
    for row in rows:
        for name in row:
            if name not in headers:
                headers.append(name)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)


def build_fixture(root):
    values = {
        "paad": [{"Country": "USA", "Field_Site": "Test Dune", "Center_Latitude": "34", "Center_Longitude": "-110"}],
        "flux": [{"PlotID": "P1", "Start_Seas_Date": "6/1/2020", "Coll_Seas_Date": "9/1/2020", "Flux_100cm": "1.25"}],
        "plots": [{"PlotID": "P1", "UTM_Northing": "4000000", "UTM_Easting": "500000"}],
        "threshold": [{"Location_ID": "L1", "Latitude_NAD83": "36.8", "Longitude _NAD83": "-111.6", "Date": "3/16/2021", "Site": "Sandbar", "PI-SWERL_u*t": "0.5", "Volumetric_Water": "12"}],
        "moisture": [{"Date": "3/16/2021", "Volumetric_Water": "12", "Distance_from_shore": "3"}],
        "wind": [{"RunTime": "3/16/2021 15:00", "Wind_Speed": "2.5"}],
        "dsm": [{"Int_Lab": "2002-1984", "Class": "All"}],
        "tls": [{"Surv_Int": "Feb11_Mar19", "Class": "All"}],
        "dictionary": [{"Table Name": "4_Particle_Size_summary", "Parameter": "Sand_percent", "Definition": "Percent sand"}],
        "wetland": [{"Sample_no": "W1", "UTM_Zone": "11S", "Easting": "650000", "Northing": "4020000"}],
        "alluvial": [{"Sample_no": "A1", "UTM_Zone": "11S", "Easting": "650100", "Northing": "4020100"}],
        "dust_traps": [{"Dust_Trap_no": "T1", "Area": "Tule Springs"}],
        "particle": [
            {"Sample_no": "W1 ", "Sample_Type": "Las_Vegas_Formation_Sediments", "Sand_percent": "20", "Silt_percent": "60", "Clay_percent": "20"},
            {"Sample_no": "A1", "Sample_Type": "Alluvium_<2mm", "Sand_percent": "80", "Silt_percent": "15", "Clay_percent": "5"},
        ],
        "particle_detail": [{"Sample_no": "W1", "0.12-0.06_micrometers": "100"}],
        "mineral_wetland": [{"Sample_no": "W1", "Quartz_percent": "10", "Calcite_percent": "40"}],
        "mineral_alluvial": [{"Sample_no": "A1", "Size_fraction": "<2mm", "Quartz_percent": "20"}],
        "magnetic": [{"Sample_no": "W1", "MSlf_meters_cubed_per_kilogram": "1e-7"}],
        "geochemistry": [{"Sample_no": "A1", "Sample_Type": "Alluvium"}],
    }
    for key, rows in values.items():
        write_table(root, key, rows)
    for key in ("tls", "magnetic", "geochemistry"):
        folder, filename = FILES[key]
        path = root / folder / filename
        with path.open("r", encoding="utf-8", newline="") as stream:
            headers = next(csv.reader(stream))
        # Match source files that contain comma-delimited all-empty records,
        # not merely blank physical lines that DictReader skips automatically.
        blank_record = ",".join([""] * len(headers)) + "\n"
        with path.open("a", encoding="utf-8", newline="") as stream:
            stream.write(blank_record * 2)


class USGSAeolianProcessAnalysisTests(unittest.TestCase):
    def test_builds_descriptive_report_and_keeps_scientific_guardrails(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            build_fixture(root)
            report = build_report(root)
        self.assertEqual(report["status"], "usgs_aeolian_process_reference_descriptives_computed")
        metadata = report["measurement_metadata"]["lees_ferry_2021"]
        self.assertEqual(metadata["study_design"]["unique_site_coordinate_locations"], 1)
        self.assertEqual(metadata["catalog_spatial_extent"]["extent_type"], "USGS Science Data Catalog bounding extent; not a surveyed field polygon")
        self.assertEqual(metadata["variables"]["Volumetric_Water"]["unit"], "percent by volume")
        self.assertEqual(metadata["variables"]["PI-SWERL_u*t"]["unit"], "m s-1")
        self.assertIn("Mars threshold", metadata["variables"]["PI-SWERL_u*t"]["interpretation_limit"])
        summary = report["source_release_summary"]
        self.assertEqual(summary["paad"]["valid_center_coordinate_rows"], 1)
        self.assertEqual(summary["colorado_plateau_flux"]["flux_records"], 1)
        self.assertEqual(summary["colorado_plateau_flux"]["flux_plot_ids_with_metadata"], 1)
        self.assertEqual(summary["lees_ferry_process"]["threshold_coordinate_records"], 1)
        self.assertEqual(summary["lees_ferry_process"]["paired_location_drying_response"]["eligible_paired_locations"], 0)
        self.assertEqual(summary["lees_ferry_process"]["site_level_process_summaries"]["Sandbar"]["record_count"], 1)
        self.assertEqual(summary["las_vegas_paleowetland"]["wetland_sample_info_records"], 1)
        texture = summary["las_vegas_paleowetland"]["particle_size_by_sample_type"]
        self.assertEqual(texture["Las_Vegas_Formation_Sediments"]["texture_percentages"]["Silt_percent"]["mean_percent"], 60.0)
        lvf = summary["las_vegas_paleowetland"]
        self.assertEqual(lvf["particle_size_detail_qa"]["rows_total_within_1_percent_of_100"], 1)
        self.assertEqual(lvf["wetland_mineralogy_summary"]["all_records"]["mineral_percentages"]["Calcite_percent"]["mean_percent"], 40.0)
        crosswalk = lvf["sample_id_crosswalk"]
        self.assertEqual(crosswalk["particle"]["matches_wetland_sample_info"], 1)
        self.assertEqual(crosswalk["particle"]["matches_alluvial_sample_info"], 1)
        self.assertEqual(report["governance"]["benchmark_labels_created"], 0)
        self.assertEqual(report["governance"]["analogx_physical_field_observations_created"], 0)
        self.assertIn("not inferred", summary["colorado_plateau_flux"]["flux_100cm"]["unit_interpretation"])
        self.assertEqual(summary["lees_ferry_topographic_change"]["tls_interval_records"], 1)
        self.assertEqual(lvf["magnetic_susceptibility_records"], 1)
        self.assertEqual(lvf["geochemistry_records"], 1)
        self.assertEqual(report["csv_row_accounting"]["tls"]["empty_rows_excluded"], 2)
        self.assertEqual(report["csv_row_accounting"]["magnetic"]["empty_rows_excluded"], 2)
        self.assertEqual(report["csv_row_accounting"]["geochemistry"]["empty_rows_excluded"], 2)
        self.assertTrue(report["interpretation_limits"])

    def test_pairs_repeated_coordinates_when_location_ids_change_by_day(self):
        rows = [
            {
                "Location_ID": "LFD1.0", "Latitude_NAD83": "36.86146798",
                "Longitude _NAD83": "-111.5971766", "Day": "0", "Site": "Dunefield",
                "Volumetric_Water": "5", "PI-SWERL_u*t": "0.6",
            },
            {
                "Location_ID": "LFD1.2", "Latitude_NAD83": "36.86146798",
                "Longitude _NAD83": "-111.5971766", "Day": "2", "Site": "Dunefield",
                "Volumetric_Water": "3", "PI-SWERL_u*t": "0.5",
            },
        ]
        report = paired_drying_response(rows)
        self.assertEqual(report["eligible_paired_locations"], 1)
        self.assertEqual(report["summary_by_site"]["Dunefield"]["locations_with_both_decreased"], 1)
        detail = report["paired_location_details"][0]
        self.assertEqual(detail["source_location_ids"], ["LFD1.0", "LFD1.2"])
        self.assertEqual(detail["first_day_index"], 0)
        self.assertEqual(detail["last_day_index"], 2)
        self.assertAlmostEqual(detail["delta_volumetric_water_raw"], -2.0)
        self.assertAlmostEqual(detail["delta_empirical_pi_swerl_u_star_t_raw"], -0.1)
        self.assertIn("Fecan_u*td", report["theoretical_estimate_columns_excluded"])

    def test_endpoint_deltas_are_summarized_by_site_not_pooled(self):
        rows = [
            {"Location_ID":"A.1","Latitude_NAD83":"36.8","Longitude _NAD83":"-111.6","Day":"1","Site":"Sandbar","Volumetric_Water":"12","PI-SWERL_u*t":"0.5"},
            {"Location_ID":"A.4","Latitude_NAD83":"36.8","Longitude _NAD83":"-111.6","Day":"4","Site":"Sandbar","Volumetric_Water":"6","PI-SWERL_u*t":"0.3"},
            {"Location_ID":"B.1","Latitude_NAD83":"36.81","Longitude _NAD83":"-111.61","Day":"1","Site":"Sandbar","Volumetric_Water":"10","PI-SWERL_u*t":"0.4"},
            {"Location_ID":"B.4","Latitude_NAD83":"36.81","Longitude _NAD83":"-111.61","Day":"4","Site":"Sandbar","Volumetric_Water":"11","PI-SWERL_u*t":"0.5"},
        ]
        report = paired_drying_response(rows)
        sandbar = report["summary_by_site"]["Sandbar"]
        self.assertEqual(sandbar["eligible_paired_locations"], 2)
        self.assertEqual(sandbar["locations_with_both_decreased"], 1)
        self.assertEqual(sandbar["locations_with_both_increased"], 1)
        self.assertAlmostEqual(sandbar["median_endpoint_delta_volumetric_water_raw"], -2.5)
        self.assertAlmostEqual(sandbar["median_endpoint_delta_empirical_pi_swerl_u_star_t_raw"], -0.05)

    def test_paired_endpoint_delta_association_is_descriptive_and_reports_loo_sensitivity(self):
        rows = []
        moisture_deltas = [1.0, 2.0, 3.0, 4.0]
        threshold_deltas = [1.0, 3.0, 2.0, 4.0]
        for index, (moisture_delta, threshold_delta) in enumerate(zip(moisture_deltas, threshold_deltas)):
            latitude = f"{36.80 + index * 0.001:.8f}"
            rows.extend([
                {"Location_ID": f"SB{index}.1", "Latitude_NAD83": latitude, "Longitude _NAD83": "-111.60000000", "Day": "1", "Site": "Sandbar", "Volumetric_Water": "10", "PI-SWERL_u*t": "0.5"},
                {"Location_ID": f"SB{index}.4", "Latitude_NAD83": latitude, "Longitude _NAD83": "-111.60000000", "Day": "4", "Site": "Sandbar", "Volumetric_Water": str(10 + moisture_delta), "PI-SWERL_u*t": str(0.5 + threshold_delta)},
            ])
        report = paired_drying_response(rows)
        association = report["summary_by_site"]["Sandbar"]["within_setting_endpoint_delta_association"]
        self.assertEqual(association["n_coordinate_locations"], 4)
        self.assertEqual(association["spearman_rho_moisture_vs_empirical_threshold_endpoint_delta"], 0.8)
        self.assertEqual(association["leave_one_location_out_rho_min"], 0.5)
        self.assertEqual(association["leave_one_location_out_rho_max"], 1.0)
        self.assertEqual(association["leave_one_location_out_valid_fits"], 4)
        self.assertIsNone(association["inferential_p_value"])
        self.assertIn("not a randomized sample", association["interpretation_limit"])

    def test_paired_endpoint_delta_association_is_withheld_for_two_locations(self):
        rows = [
            {"Location_ID":"A.1","Latitude_NAD83":"36.8","Longitude _NAD83":"-111.6","Day":"1","Site":"Sandbar","Volumetric_Water":"12","PI-SWERL_u*t":"0.5"},
            {"Location_ID":"A.4","Latitude_NAD83":"36.8","Longitude _NAD83":"-111.6","Day":"4","Site":"Sandbar","Volumetric_Water":"6","PI-SWERL_u*t":"0.3"},
            {"Location_ID":"B.1","Latitude_NAD83":"36.81","Longitude _NAD83":"-111.61","Day":"1","Site":"Sandbar","Volumetric_Water":"10","PI-SWERL_u*t":"0.4"},
            {"Location_ID":"B.4","Latitude_NAD83":"36.81","Longitude _NAD83":"-111.61","Day":"4","Site":"Sandbar","Volumetric_Water":"11","PI-SWERL_u*t":"0.5"},
        ]
        report = paired_drying_response(rows)
        association = report["summary_by_site"]["Sandbar"]["within_setting_endpoint_delta_association"]
        self.assertIsNone(association["spearman_rho_moisture_vs_empirical_threshold_endpoint_delta"])
        self.assertEqual(association["n_coordinate_locations"], 2)
        self.assertIsNone(association["inferential_p_value"])
    def test_missing_source_file_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            build_fixture(root)
            (root / FILES["paad"][0] / FILES["paad"][1]).unlink()
            with self.assertRaisesRegex(FileNotFoundError, "Required source CSV is missing"):
                build_report(root)

    def test_missing_required_column_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            build_fixture(root)
            folder, filename = FILES["paad"]
            bad_path = root / folder / filename
            with bad_path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=["Country", "Field_Site"])
                writer.writeheader()
                writer.writerow({"Country": "USA", "Field_Site": "No coordinates"})
            with self.assertRaisesRegex(ValueError, "missing required columns"):
                build_report(root)


if __name__ == "__main__":
    unittest.main()
