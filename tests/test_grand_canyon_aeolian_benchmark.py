import io
import tempfile
import unittest
import zipfile
from unittest.mock import patch
from pathlib import Path

from scripts.fetch_grand_canyon_aeolian_benchmark import (
    SOURCES,
    build_report,
    build_geometry_issue_ledger,
    crosscheck_inactive_cover_against_published_table1,
    crosscheck_river_km_against_published_table1,
    build_landcover_classification_semantics_audit,
    build_linear_reference_crosswalk_gate,
    csv_summary,
    environmental_metadata_qa,
    parse_fgdc_domains,
    safe_zip_inventory,
    select_source_item,
    summarize_inactive_cover_by_site,
    validate_site_interval_uniqueness,
)


class FakeResponse:
    def __init__(self, url, raw):
        self.url = url
        self.raw = raw
        self.status_code = 200
        self.headers = {"Content-Length": str(len(raw)), "Content-Type": "application/octet-stream"}

    def raise_for_status(self):
        return None

    def iter_content(self, chunk_size=65536):
        yield self.raw

    def close(self):
        return None


class FakeSession:
    def __init__(self, payloads):
        self.payloads = payloads
        self.calls = []

    def get(self, url, stream=True, timeout=(20, 120)):
        self.calls.append(url)
        if url not in self.payloads:
            raise AssertionError(f"Unexpected URL: {url}")
        return FakeResponse(url, self.payloads[url])


def make_zip(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return stream.getvalue()


class GrandCanyonAeolianIntakeTests(unittest.TestCase):
    def test_csv_summary_counts_nonempty_rows_and_preserves_headers(self):
        raw = b"Site_ID,Area_m2\n1,100\n2,200\n,\n"
        summary = csv_summary(raw)
        self.assertEqual(summary["record_count"], 2)
        self.assertEqual(summary["empty_rows"], 1)
        self.assertEqual(summary["header"], ["Site_ID", "Area_m2"])

    def test_environmental_metadata_does_not_infer_unspecified_units(self):
        raw = b"""<metadata><idinfo><citation><citeinfo><title>Environmental table</title></citeinfo></citation></idinfo><eainfo><detailed>
        <attr><attrlabl>Area_m2</attrlabl><attrdef>Area of each dune in square meters.</attrdef></attr>
        <attr><attrlabl>DistRivCen</attrlabl><attrdef>Distance to the center of the river channel.</attrdef></attr>
        <attr><attrlabl>DASTD</attrlabl><attrdef>Dominant aeolian sand transport direction.</attrdef></attr>
        </detailed></eainfo></metadata>"""
        report = environmental_metadata_qa(raw)
        self.assertEqual(report["attribute_count"], 3)
        self.assertEqual(report["attributes"][0]["unit_interpretation"], "square metres")
        self.assertIn("DistRivCen", report["fields_with_unspecified_units"])
        self.assertIn("do not infer", report["attributes"][1]["unit_interpretation"])
        self.assertIn("not applicable", report["attributes"][2]["unit_interpretation"])

    def test_different_grand_canyon_river_chainage_origins_are_normalized_but_not_joined(self):
        environmental_xml = b"""<metadata><eainfo><detailed>
        <attr>
          <attrlabl>TENTH_MILE</attrlabl>
          <attrdef>River mile zero is at USGS Colorado River at Lees Ferry, Arizona river gage 09380000.</attrdef>
          <attrdomv><rdom><rdommin>0.7</rdommin><rdommax>223.5</rdommax><attrunit>river miles</attrunit></rdom></attrdomv>
        </attr>
        </detailed></eainfo></metadata>"""
        topographic_xml = b"""<metadata><eainfo><detailed>
        <attr>
          <attrlabl>KM</attrlabl>
          <attrdef>Downstream distance from Glen Canyon dam to each study site along the Colorado River.</attrdef>
          <attrdomv><rdom><rdommin>24.1</rdommin><rdommax>382.9</rdommax><attrunit>kilometers</attrunit><attrmres>0.1</attrmres></rdom></attrdomv>
        </attr>
        </detailed></eainfo></metadata>"""

        env_qa = environmental_metadata_qa(environmental_xml)
        km_qa = parse_fgdc_domains(topographic_xml, "KM")["attribute"]
        env_records = [
            {"dunefield_id": "1", "dunefield": "LeesFerry", "river_mile_from_lees_ferry": 0.7},
            {"dunefield_id": "2", "dunefield": "BadgerRight", "river_mile_from_lees_ferry": 8.1},
            {"dunefield_id": "3", "dunefield": "SoapCreek", "river_mile_from_lees_ferry": 11.5},
        ]
        env_records.extend(
            {"dunefield_id": str(i), "dunefield": f"Reference{i}", "river_mile_from_lees_ferry": 50.0 + i}
            for i in range(4, 57)
        )
        env_records.extend([
            {"dunefield_id": "57", "dunefield": "NearTieA", "river_mile_from_lees_ferry": 20.0},
            {"dunefield_id": "58", "dunefield": "NearTieB", "river_mile_from_lees_ferry": 20.02},
        ])
        env_table_qa = {"river_chainage_records": env_records}
        km_for_rm_10_0 = (10.0 + 15.85) * 1.609344
        km_for_rm_20_005 = (20.005 + 15.85) * 1.609344
        site_records = [
            {"site_no": 1, "km_from_glen_canyon_dam": 24.1},
            {"site_no": 2, "km_from_glen_canyon_dam": km_for_rm_10_0},
            {"site_no": 3, "km_from_glen_canyon_dam": km_for_rm_10_0},
            {"site_no": 4, "km_from_glen_canyon_dam": km_for_rm_20_005},
        ]
        site_records.extend(
            {"site_no": site_no, "km_from_glen_canyon_dam": 140.0 + site_no}
            for site_no in range(5, 25)
        )
        tabular_qa = {
            "distance_reference_field": km_qa,
            "site_chainage_records": site_records,
        }
        gate = build_linear_reference_crosswalk_gate(env_qa, env_table_qa, tabular_qa)

        self.assertEqual(
            gate["status"],
            "origin_offset_source_verified_normalized_chainage_available_site_identity_unvalidated",
        )
        self.assertFalse(gate["direct_raw_numeric_join_permitted"])
        self.assertTrue(gate["normalized_chainage_comparison_permitted"])
        self.assertFalse(gate["site_identity_crosswalk_created"])
        self.assertEqual(gate["confirmed_site_matches_created"], 0)
        self.assertEqual(gate["environmental_dataset_field"]["units"], ["river miles"])
        self.assertEqual(gate["environmental_dataset_field"]["numeric_domains"][0]["minimum"], "0.7")
        self.assertEqual(gate["environmental_dataset_field"]["numeric_domains"][0]["maximum"], "223.5")
        self.assertEqual(gate["topographic_dataset_field"]["units"], ["kilometers"])
        self.assertEqual(gate["topographic_dataset_field"]["numeric_domains"][0]["minimum"], "24.1")
        self.assertEqual(gate["topographic_dataset_field"]["numeric_domains"][0]["maximum"], "382.9")
        self.assertAlmostEqual(
            gate["normalized_chainage_proximity_diagnostic"]["topographic_sites"][1]["normalized_river_mile_from_lees_ferry"],
            10.0,
            places=8,
        )
        self.assertEqual(
            gate["normalized_chainage_proximity_diagnostic"]["topographic_sites"][1]["nearest_environmental_reference_by_chainage_only"]["dunefield"],
            "SoapCreek",
        )
        self.assertAlmostEqual(
            gate["normalized_chainage_proximity_diagnostic"]["topographic_sites"][1]["absolute_chainage_difference_miles"],
            1.5,
            places=8,
        )
        diagnostic = gate["normalized_chainage_proximity_diagnostic"]
        site_two = next(row for row in diagnostic["topographic_sites"] if row["site_no"] == 2)
        self.assertEqual(
            site_two["second_nearest_environmental_reference_by_chainage_only"]["dunefield"],
            "BadgerRight",
        )
        self.assertAlmostEqual(site_two["second_nearest_absolute_chainage_difference_miles"], 1.9, places=8)
        self.assertAlmostEqual(site_two["nearest_candidate_margin_miles"], 0.4, places=8)
        self.assertEqual(site_two["nearest_reference_topographic_site_count"], 2)
        self.assertTrue(site_two["nearest_reference_reused"])
        self.assertEqual(
            diagnostic["duplicate_topographic_chainage_groups"],
            [{"km_from_glen_canyon_dam": km_for_rm_10_0, "site_nos": [2, 3]}],
        )
        self.assertGreater(diagnostic["reused_nearest_environmental_reference_count"], 0)
        self.assertGreater(diagnostic["topographic_sites_assigned_to_reused_reference_count"], 0)
        self.assertAlmostEqual(diagnostic["topographic_km_source_resolution_miles"], 0.1 / 1.609344)
        self.assertEqual(
            diagnostic["site_nos_with_margin_at_or_below_one_km_source_resolution"],
            [4, 7],
        )
        site_four = next(row for row in diagnostic["topographic_sites"] if row["site_no"] == 4)
        self.assertTrue(site_four["nearest_candidate_margin_at_or_below_one_km_source_resolution"])
        self.assertEqual(
            gate["reference_conversion"]["environmental_tenth_mile_source_resolution"],
            None,
        )
        self.assertIn(
            "not a positional-error estimate",
            gate["reference_conversion"]["precision_note"],
        )
        self.assertIn("Lees Ferry", gate["environmental_dataset_field"]["reference_origin"])
        self.assertIn("Glen Canyon Dam", gate["topographic_dataset_field"]["reference_origin"])
        self.assertEqual(gate["reference_conversion"]["source_doi"], "10.5066/P9L1XEZO")
        self.assertAlmostEqual(gate["reference_conversion"]["glen_canyon_dam_river_mile"], -15.85)

        wrong_origin = dict(km_qa)
        wrong_origin["definition"] = "Downstream distance from Lees Ferry gage along the Colorado River."
        with self.assertRaisesRegex(ValueError, "KM origin/unit is not verified"):
            build_linear_reference_crosswalk_gate(env_qa, env_table_qa, {
                "distance_reference_field": wrong_origin,
                "site_chainage_records": tabular_qa["site_chainage_records"],
            })

    def test_zip_inventory_reports_shapefile_components_and_csv_tables(self):
        raw = make_zip({
            "site_a/site_a.shp": b"shape",
            "site_a/site_a.shx": b"index",
            "site_a/site_a.dbf": b"table",
            "site_a/site_a.prj": b"WKT",
            "tables/change.csv": b"Site_ID,Rate\n1,2.5\n",
        })
        report = safe_zip_inventory(raw, "test.zip")
        self.assertEqual(report["member_count"], 5)
        self.assertEqual(len(report["shapefile_groups"]), 1)
        self.assertTrue(report["shapefile_groups"][0]["has_shp_shx_dbf"])
        self.assertTrue(report["shapefile_groups"][0]["has_prj"])
        self.assertEqual(report["csv_tables"][0]["record_count"], 1)

    def test_geometry_issue_ledger_identifies_invalid_features_and_overlap_pairs(self):
        from shapely.geometry import Polygon

        bow_tie = Polygon([(0, 0), (2, 2), (0, 2), (2, 0), (0, 0)])
        covering_polygon = Polygon([(0, 0), (2, 0), (2, 2), (0, 2), (0, 0)])
        separate_polygon = Polygon([(5, 5), (6, 5), (6, 6), (5, 6), (5, 5)])
        self.assertFalse(bow_tie.is_valid)

        features = [
            {
                "source_feature_index_0_based": 0,
                "source_record_number_1_based": 1,
                "site_no": 1,
                "class": "ActiveSand",
                "zone": "Dunefield",
                "geometry": bow_tie,
            },
            {
                "source_feature_index_0_based": 1,
                "source_record_number_1_based": 2,
                "site_no": 1,
                "class": "BasalMaterial",
                "zone": "Dunefield",
                "geometry": covering_polygon,
            },
            {
                "source_feature_index_0_based": 2,
                "source_record_number_1_based": 3,
                "site_no": 2,
                "class": "InactiveSand",
                "zone": "Adjacent",
                "geometry": separate_polygon,
            },
        ]

        ledger = build_geometry_issue_ledger(features)
        self.assertEqual(ledger["invalid_geometry_count"], 1)
        invalid = ledger["invalid_feature_ledger"][0]
        self.assertEqual(invalid["source_feature_index_0_based"], 0)
        self.assertEqual(invalid["source_record_number_1_based"], 1)
        self.assertEqual(invalid["site_no"], 1)
        self.assertEqual(invalid["class"], "ActiveSand")
        self.assertIn("Self-intersection", invalid["validity_reason"])
        self.assertEqual(ledger["invalid_geometry_counts_by_site"], [
            {"site_no": 1, "invalid_feature_count": 1}
        ])

        self.assertEqual(ledger["cross_class_overlap_pair_count_over_0_1_m2"], 1)
        self.assertEqual(ledger["cross_class_overlap_pair_counts_by_site"], [
            {"site_no": 1, "overlap_pair_count": 1}
        ])
        overlap = ledger["cross_class_overlap_pair_ledger"][0]
        self.assertEqual(overlap["site_no"], 1)
        self.assertEqual(overlap["zone"], "Dunefield")
        self.assertEqual(overlap["left_source_record_number_1_based"], 1)
        self.assertEqual(overlap["left_class"], "ActiveSand")
        self.assertEqual(overlap["right_source_record_number_1_based"], 2)
        self.assertEqual(overlap["right_class"], "BasalMaterial")
        self.assertGreater(overlap["overlap_area_m2_after_in_memory_make_valid"], 0.1)

        self.assertFalse(bow_tie.is_valid)
        self.assertFalse(ledger["raw_geometries_modified_or_rewritten"])
        self.assertIn("no persistent feature-ID", ledger["feature_identifier_note"])

    def test_zip_inventory_rejects_path_traversal(self):
        raw = make_zip({"../outside.txt": b"bad"})
        with self.assertRaisesRegex(ValueError, "Unsafe ZIP member"):
            safe_zip_inventory(raw, "unsafe.zip")

    def test_paired_landcover_change_diagnostic_uses_same_site_and_interval(self):
        from scripts.fetch_grand_canyon_aeolian_benchmark import paired_landcover_change_diagnostic

        rows = [
            {"Site_No": "1", "Surv_Int": "T3", "Dune_Act_Ztot": "8", "Dune_Inact_Ztot": "2",
             "Dune_Act_Znet": "-3", "Dune_Inact_Znet": "1"},
            {"Site_No": "2", "Surv_Int": "T3", "Dune_Act_Ztot": "6", "Dune_Inact_Ztot": "3",
             "Dune_Act_Znet": "-2", "Dune_Inact_Znet": "0"},
            {"Site_No": "3", "Surv_Int": "T3", "Dune_Act_Ztot": "4", "Dune_Inact_Ztot": ""},
            {"Site_No": "4", "Surv_Int": "T2", "Dune_Act_Ztot": "100", "Dune_Inact_Ztot": "1"},
        ]
        result = paired_landcover_change_diagnostic(rows, "T3")
        total = result["paired_total_change"]
        self.assertEqual(total["paired_site_count"], 2)
        self.assertEqual(total["active_greater_site_count"], 2)
        self.assertEqual(total["site_ids"], [1, 2])
        self.assertEqual(total["median_active_minus_inactive"], 4.5)
        self.assertEqual(total["median_active_to_inactive_ratio"], 3)
        self.assertEqual(result["paired_net_change"]["paired_site_count"], 2)
        self.assertIn("not direct aeolian mass flux", result["interpretation_limit"])
        with self.assertRaisesRegex(ValueError, "Duplicate Site_No 1"):
            paired_landcover_change_diagnostic(rows + [rows[0]], "T3")

        malformed_site_row = {
            "Site_No": "not-a-site-id",
            "Surv_Int": "T3",
            "Dune_Act_Ztot": "5",
            "Dune_Inact_Ztot": "2",
        }
        with self.assertRaisesRegex(ValueError, "Missing or invalid Site_No"):
            paired_landcover_change_diagnostic(rows + [malformed_site_row], "T3")

        missing_site_row = {
            "Site_No": "",
            "Surv_Int": "T3",
            "Dune_Act_Ztot": "5",
            "Dune_Inact_Ztot": "2",
        }
        with self.assertRaisesRegex(ValueError, "Missing or invalid Site_No"):
            paired_landcover_change_diagnostic(rows + [missing_site_row], "T3")

        malformed_measurement_row = {
            "Site_No": "5",
            "Surv_Int": "T3",
            "Dune_Act_Ztot": "not-a-number",
            "Dune_Inact_Ztot": "2",
        }
        with self.assertRaisesRegex(ValueError, "Invalid numeric value for Dune_Act_Ztot"):
            paired_landcover_change_diagnostic(rows + [malformed_measurement_row], "T3")

    def test_site_interval_integrity_rejects_duplicates_and_bad_keys_across_all_intervals(self):
        valid_rows = [
            {"Site_No": "1", "Surv_Int": "T1"},
            {"Site_No": "1", "Surv_Int": "T2"},
            {"Site_No": "2", "Surv_Int": "T3"},
        ]
        self.assertEqual(validate_site_interval_uniqueness(valid_rows), 3)

        duplicate_t2 = valid_rows + [{"Site_No": "1", "Surv_Int": "T2"}]
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            validate_site_interval_uniqueness(duplicate_t2)

        malformed_site = valid_rows + [{"Site_No": "", "Surv_Int": "T4"}]
        with self.assertRaisesRegex(ValueError, "Missing or invalid Site_No"):
            validate_site_interval_uniqueness(malformed_site)

        missing_interval = valid_rows + [{"Site_No": "3", "Surv_Int": ""}]
        with self.assertRaisesRegex(ValueError, "Missing Surv_Int"):
            validate_site_interval_uniqueness(missing_interval)

    def test_inactive_cover_reproduces_all_24_published_table1_values(self):
        source_values = [
            8.05, 0.0, 15.4, 58.53, 57.65, 12.5,
            77.68, 22.15, 79.48, 43.82, 15.14, 39.41,
            34.8, 20.88, 10.32, 60.42, 69.95, 42.58,
            52.0, 72.28, 56.26, 50.82, 39.59, 40.64,
        ]
        site_values = [
            {"site_no": site_no, "dunefield_inactive_area_percent": value}
            for site_no, value in enumerate(source_values, start=1)
        ]
        result = crosscheck_inactive_cover_against_published_table1(site_values)
        self.assertEqual(
            result["status"],
            "all_24_site_values_reproduce_published_table1_within_one_decimal_rounding",
        )
        self.assertEqual(result["site_count_compared"], 24)
        self.assertEqual(result["sites_within_tolerance"], 24)
        self.assertAlmostEqual(result["maximum_absolute_difference_percentage_points"], 0.05, places=8)
        self.assertEqual(result["published_comparison"]["published_precision_decimal_places"], 1)
        self.assertIn("does not compare or validate polygon-level", result["interpretation_limit"])

        mismatched = [dict(row) for row in site_values]
        mismatched[0]["dunefield_inactive_area_percent"] = 8.3
        with self.assertRaisesRegex(ValueError, "does not reproduce published Table 1"):
            crosscheck_inactive_cover_against_published_table1(mismatched)

        missing_site = site_values[:-1]
        with self.assertRaisesRegex(ValueError, "site IDs do not match"):
            crosscheck_inactive_cover_against_published_table1(missing_site)

    def test_river_km_field_is_compared_with_published_table1_without_silent_correction(self):
        source_values = [
            24.1, 41.8, 63.6, 104.6, 117.5, 120.7,
            133.5, 136.8, 137.6, 148.0, 175.4, 220.4,
            220.4, 222.0, 225.3, 246.2, 300.9, 329.8,
            349.2, 358.8, 364.4, 365.2, 381.3, 382.9,
        ]
        site_records = [
            {"site_no": site_no, "km_from_glen_canyon_dam": value}
            for site_no, value in enumerate(source_values, start=1)
        ]
        metadata = {
            "definition": "Downstream distance from Glen Canyon Dam to each study site along the Colorado River.",
            "numeric_domains": [
                {"minimum": "24.1", "maximum": "382.9", "unit": "kilometers", "resolution": "0.1"}
            ],
        }

        result = crosscheck_river_km_against_published_table1(site_records, metadata)
        self.assertEqual(result["site_count_compared"], 24)
        self.assertEqual(result["site_count_within_tolerance"], 22)
        self.assertEqual(result["site_count_outside_tolerance"], 2)
        self.assertEqual(
            [row["site_no"] for row in result["sites_outside_tolerance"]],
            [13, 16],
        )
        self.assertAlmostEqual(result["comparison_tolerance_km"], 0.55, places=8)
        self.assertAlmostEqual(result["maximum_absolute_difference_km"], 1.8, places=8)
        self.assertAlmostEqual(result["mean_absolute_difference_km"], 0.3416666667, places=8)
        duplicate = result["duplicate_source_chainage_groups"]
        self.assertEqual(len(duplicate), 1)
        self.assertEqual(duplicate[0]["source_km_from_glen_canyon_dam"], 220.4)
        self.assertEqual(duplicate[0]["site_nos"], [12, 13])
        self.assertEqual(
            duplicate[0]["published_table1_river_km_by_site"],
            [
                {"site_no": 12, "published_table1_river_km_integer": 220},
                {"site_no": 13, "published_table1_river_km_integer": 221},
            ],
        )
        self.assertIn("not silently corrected", result["interpretation_limit"])

        with self.assertRaisesRegex(ValueError, "site IDs do not match"):
            crosscheck_river_km_against_published_table1(site_records[:-1], metadata)
        with self.assertRaisesRegex(ValueError, "Duplicate Site_No 1"):
            crosscheck_river_km_against_published_table1(site_records + [site_records[0]], metadata)
        bad_metadata = dict(metadata, definition="Downstream distance from an unspecified point")
        with self.assertRaisesRegex(ValueError, "origin/units are not confirmed"):
            crosscheck_river_km_against_published_table1(site_records, bad_metadata)

    def test_dune_inactive_cover_summary_is_site_area_share_not_polygon_cover(self):
        rows = [
            {"Site_No": "1", "Dune_Inact_Cover": "20.88"},
            {"Site_No": "1", "Dune_Inact_Cover": "20.88"},
            {"Site_No": "2", "Dune_Inact_Cover": "0"},
            {"Site_No": "3", "Dune_Inact_Cover": "40.64"},
        ]
        summary = summarize_inactive_cover_by_site(rows)
        self.assertEqual(summary["source_record_count"], 4)
        self.assertEqual(summary["unique_site_count"], 3)
        self.assertEqual(summary["site_count_exactly_20_percent"], 0)
        self.assertEqual(summary["site_nos_exactly_20_percent"], [])
        self.assertEqual(summary["closest_sites_to_20_percent"][0]["site_no"], 1)
        self.assertAlmostEqual(
            summary["closest_sites_to_20_percent"][0]["absolute_difference_from_20_percentage_points"],
            0.88,
            places=8,
        )
        self.assertFalse(summary["is_polygon_level_vegetation_or_biocrust_cover"])
        self.assertIn("not the vegetation/biocrust cover percentage", summary["interpretation_limit"])

        inconsistent = rows + [{"Site_No": "1", "Dune_Inact_Cover": "21.0"}]
        with self.assertRaisesRegex(ValueError, "changes across survey intervals"):
            summarize_inactive_cover_by_site(inconsistent)

    def test_landcover_classification_semantics_audit_preserves_boundary_and_multi_criterion_method(self):
        tabular_qa = {
            "inactive_sand_cover_definition": {
                "definition": (
                    "Percentage of dunefield classified as inactive sand. Inactive sand represents river sourced "
                    "sand with annual grass and/or biocrust cover greater than 20% and no visible indicators "
                    "of aeolian transport."
                )
            },
            "inactive_cover_site_summary": {
                "site_count_exactly_20_percent": 0,
                "is_polygon_level_vegetation_or_biocrust_cover": False,
            },
        }
        shapefile_qa = {
            "published_class_definitions": {
                "domains": {
                    "ActiveSand": "Sand with less than 20% vegetative or biocrust cover with visible indicators of aeolian transport",
                    "InactiveSand": "20% or more vegetation or biocrust cover",
                }
            }
        }
        audit = build_landcover_classification_semantics_audit(tabular_qa, shapefile_qa)
        self.assertEqual(
            audit["status"],
            "source_metadata_threshold_wording_mismatch_multi_criterion_paper_method_preserved_no_reclassification",
        )
        comparison = audit["threshold_wording_comparison"]
        self.assertEqual(comparison["shapefile_threshold_interpretation"], "20% or more (>=20%)")
        self.assertEqual(comparison["tabular_threshold_interpretation"], "greater than 20% (>20%) plus no visible indicators of aeolian transport")
        self.assertTrue(comparison["wording_differs_at_exactly_20_percent"])
        self.assertEqual(comparison["boundary_status"], "unresolved_in_source_metadata; exact-20 polygon-level cover observations are not supplied")
        method = audit["published_peer_reviewed_method"]
        self.assertFalse(method["method_is_single_threshold_only"])
        self.assertIn("dominant substrate was sand", method["method_summary"])
        self.assertIn("surrounding active patches", method["method_summary"])
        self.assertTrue(audit["source_classes_preserved_without_reclassification"])
        self.assertEqual(audit["analogue_or_benchmark_labels_created"], 0)
        self.assertIn("not the percentage of vegetation/biocrust cover", audit["why_the_site_field_cannot_resolve_the_boundary"])

    def test_source_identity_requires_exact_doi_detail_and_cc0(self):
        source = SOURCES[0]
        item = {
            "item_id": source["item_id"],
            "title": source["expected_title"],
            "item_detail_status": "retrieved",
            "citation": f"USGS release DOI {source['doi']}",
            "rights": "Creative Commons Zero v1.0 Universal (CC0-1.0)",
            "files": [],
        }
        discovery = {"items": [item]}
        self.assertEqual(select_source_item(discovery, source)["item_id"], source["item_id"])
        item["citation"] = "wrong DOI"
        with self.assertRaisesRegex(ValueError, "DOI mismatch"):
            select_source_item(discovery, source)

    def test_bounded_download_builds_checksums_and_zero_label_report(self):
        csv_58 = b"Site_ID,Area_m2\n1,100\n2,200\n"
        xml_58 = b"""<metadata><idinfo><citation><citeinfo><title>Environmental metadata</title></citeinfo></citation></idinfo><eainfo><detailed>
        <attr><attrlabl>TENTH_MILE</attrlabl><attrdef>River mile zero is at USGS Colorado River at Lees Ferry, Arizona river gage 09380000.</attrdef>
        <attrdomv><rdom><rdommin>0.7</rdommin><rdommax>223.5</rdommax><attrunit>river miles</attrunit></rdom></attrdomv></attr>
        </detailed></eainfo></metadata>"""
        tabular_zip = make_zip({"change.csv": b"Site_ID,Rate\n1,2.5\n"})
        polygon_zip = make_zip({
            "site_a/site_a.shp": b"shape",
            "site_a/site_a.shx": b"index",
            "site_a/site_a.dbf": b"table",
            "site_a/site_a.prj": b"WKT",
        })
        xml_24 = b"<metadata><title>test</title></metadata>"
        payload_by_name = {
            "GC_Dune_Atlas_Environmental_Variables.csv": csv_58,
            "Metadata_EnvironmentalAttributesForSBDs.xml": xml_58,
            "Tabular_datasets.zip": tabular_zip,
            "Shapefile_datasets.zip": polygon_zip,
            "FluvialAeolianGeomorph_Metadata.xml": xml_24,
        }
        items = []
        payloads = {}
        for source in SOURCES:
            files = []
            for filename in source["expected_files"]:
                raw = payload_by_name[filename]
                url = f"https://www.sciencebase.gov/catalog/file/{source['item_id']}/{filename}"
                payloads[url] = raw
                files.append({
                    "name": filename,
                    "url": url,
                    "size": len(raw),
                    "content_type": "text/csv" if filename.endswith(".csv") else "application/zip" if filename.endswith(".zip") else "application/fgdc+xml",
                })
            items.append({
                "item_id": source["item_id"],
                "title": source["expected_title"],
                "item_detail_status": "retrieved",
                "citation": f"USGS release DOI {source['doi']}",
                "rights": "Creative Commons Zero v1.0 Universal (CC0-1.0)",
                "files": files,
                "spatial": {"boundingBox": {}},
                "contacts": [],
            })
        discovery = {"search_policy": {"bounded_search": True}, "items": items}
        session = FakeSession(payloads)
        with tempfile.TemporaryDirectory() as temp, \
             patch("scripts.fetch_grand_canyon_aeolian_benchmark.environmental_table_qa", return_value={
                 "record_count": 58,
                 "river_chainage_records": [
                     {"dunefield_id": str(i), "dunefield": f"Reference{i}", "river_mile_from_lees_ferry": float(i)}
                     for i in range(1, 59)
                 ],
             }), \
             patch("scripts.fetch_grand_canyon_aeolian_benchmark.tabular_archive_qa", return_value={
                 "record_count": 88,
                 "unique_site_ids": 24,
                 "distance_reference_field": {
                     "definition": "Downstream distance from Glen Canyon dam to each study site along the Colorado River.",
                     "numeric_domains": [{"minimum": "24.1", "maximum": "382.9", "unit": "kilometers", "resolution": "0.1"}],
                 },
                 "inactive_sand_cover_definition": {
                     "definition": "Percentage of dunefield classified as inactive sand. Inactive sand cover is greater than 20%."
                 },
                 "inactive_cover_site_summary": {
                     "source_record_count": 88,
                     "unique_site_count": 24,
                     "site_count_exactly_20_percent": 0,
                     "is_polygon_level_vegetation_or_biocrust_cover": False,
                     "published_table1_crosscheck": {
                         "status": "all_24_site_values_reproduce_published_table1_within_one_decimal_rounding",
                         "site_count_compared": 24,
                         "sites_within_tolerance": 24,
                         "maximum_absolute_difference_percentage_points": 0.05
                     },
                     "interpretation_limit": "Whole-dunefield inactive-area share, not polygon vegetation cover."
                 },
                 "site_chainage_records": [
                     {"site_no": site_no, "km_from_glen_canyon_dam": 24.1 + site_no}
                     for site_no in range(1, 25)
                 ],
                 "river_km_published_table1_crosscheck": {
                     "status": "two_site_values_differ_beyond_integer_table_and_source_resolution",
                     "site_count_compared": 24,
                     "site_count_within_tolerance": 22,
                     "site_count_outside_tolerance": 2,
                     "sites_outside_tolerance": [{"site_no": 13}, {"site_no": 16}]
                 },
             }), \
             patch("scripts.fetch_grand_canyon_aeolian_benchmark.shapefile_archive_qa", return_value={
                 "feature_count": 331,
                 "published_class_definitions": {
                     "domains": {
                         "ActiveSand": "Sand with less than 20% vegetative or biocrust cover with visible indicators of aeolian transport",
                         "InactiveSand": "20% or more vegetation or biocrust cover",
                     }
                 },
             }):
            report = build_report(discovery, Path(temp), session=session)
            self.assertEqual(report["schema_version"], "1.4.0")
            self.assertEqual(
                report["landcover_classification_semantics_audit"]["analogue_or_benchmark_labels_created"],
                0,
            )
            self.assertEqual(
                report["landcover_classification_semantics_audit"]["dune_inactive_cover_site_summary"]["published_table1_crosscheck"]["site_count_compared"],
                24,
            )
            self.assertEqual(
                report["linear_reference_crosswalk"]["published_table1_chainage_comparison"]["site_count_outside_tolerance"],
                2,
            )
            self.assertEqual(report["status"], "downloaded_for_integrity_review_not_scientifically_validated")
            self.assertEqual(report["total_files_downloaded"], 5)
            self.assertGreater(report["total_bytes_downloaded"], 0)
            self.assertEqual(report["governance"]["benchmark_labels_created"], 0)
            self.assertEqual(report["governance"]["field_study_footprints_verified"], 0)
            self.assertEqual(
                report["linear_reference_crosswalk"]["status"],
                "origin_offset_source_verified_normalized_chainage_available_site_identity_unvalidated",
            )
            self.assertFalse(report["linear_reference_crosswalk"]["direct_raw_numeric_join_permitted"])
            self.assertTrue(report["linear_reference_crosswalk"]["normalized_chainage_comparison_permitted"])
            self.assertFalse(report["linear_reference_crosswalk"]["site_identity_crosswalk_created"])
            self.assertEqual(len(session.calls), 5)
            self.assertTrue(all(file["download"]["sha256"] for source in report["sources"] for file in source["files"]))
            self.assertTrue(all((Path(temp) / source["source_id"]).exists() for source in report["sources"]))


if __name__ == "__main__":
    unittest.main()
