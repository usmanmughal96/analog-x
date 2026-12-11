import copy
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

from scripts.validate_field_measurements import validate_bundle

UTC = "2026-12-11T09:30:00Z"


def empty_bundle():
    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X Field Measurement Bundle",
        "status": "not_started",
        "created_at_utc": None,
        "protocol_path": "science/field_validation_protocol.json",
        "equipment_matrix_path": "data/field_validation/equipment_method_matrix.json",
        "interpretation": "Test fixture only; not a real field record.",
        "observations": [],
        "instruments": [],
        "samples": [],
        "raw_files": [],
    }


def valid_observed_bundle():
    bundle = empty_bundle()
    bundle["status"] = "field_observed_unreviewed"
    bundle["created_at_utc"] = UTC
    bundle["instruments"] = [
        {
            "instrument_id": "GNSS-01",
            "make": "Test GNSS maker",
            "model": "Survey receiver",
            "serial_number": "GNSS-SERIAL-001",
            "measurement_role": "Position observation",
            "calibration_status": "field_check_passed",
            "calibration_date_utc": None,
            "calibration_due_utc": None,
            "calibration_reference": "Known check point CP-01",
            "field_check_result": "Check point residual recorded in test fixture.",
            "operator_id": "operator-01",
            "units_supported": ["degree", "metre"],
        },
        {
            "instrument_id": "TEMP-01",
            "make": "Test temperature maker",
            "model": "Contact probe",
            "serial_number": "TEMP-SERIAL-001",
            "measurement_role": "Surface temperature",
            "calibration_status": "calibrated",
            "calibration_date_utc": UTC,
            "calibration_due_utc": None,
            "calibration_reference": "Traceable temperature reference",
            "field_check_result": "Reference check passed.",
            "operator_id": "operator-02",
            "units_supported": ["degC"],
        },
    ]
    bundle["observations"] = [
        {
            "observation_id": "OBS-001",
            "station_id": "CHG-M01",
            "candidate_id": "chagai_small_playas",
            "observed_at_utc": UTC,
            "measurement_time_utc": UTC,
            "observer_ids": ["operator-01"],
            "observation_kind": "instrument_measurement",
            "geolocation": {
                "latitude_wgs84_deg": 28.0,
                "longitude_wgs84_deg": 64.0,
                "horizontal_accuracy_m": 0.5,
                "coordinate_method": "multi_frequency_gnss",
                "reference_frame": "WGS84",
                "reference_epoch": "2026.0",
                "height_m": None,
                "height_reference": "not_measured",
                "vertical_accuracy_m": None,
                "antenna_height_m": 2.0,
                "fix_type": "fixed",
                "correction_source": "test correction source",
                "check_point_residual_m": 0.04,
            },
            "measurements": [
                {
                    "measurement_id": "MEAS-001",
                    "domain": "temperature_meteorology",
                    "status": "measured",
                    "measurement_type": "quantitative_instrument",
                    "method_or_standard": "Test SOP 1",
                    "measured_at_utc": UTC,
                    "unit": "degC",
                    "value": 34.2,
                    "instrument_id": "TEMP-01",
                    "sample_id": None,
                    "uncertainty": {
                        "value": 0.2,
                        "unit": "degC",
                        "kind": "instrument_reported",
                        "method": "Manufacturer uncertainty statement",
                        "coverage_factor": None,
                    },
                    "detection_limit": None,
                    "repeat_group_id": "TEMP-REPEAT-01",
                    "replicate_index": 1,
                    "replicate_kind": "technical_repeat",
                    "quality_flags": [],
                    "notes": "Synthetic test fixture, not a field observation.",
                }
            ],
            "photo_ids": [],
            "sample_ids": [],
            "instrument_ids": ["GNSS-01", "TEMP-01"],
            "weather_conditions": "test conditions",
            "surface_description": "synthetic fixture",
            "geomorphology": None,
            "geological_description": None,
            "access_and_safety_note": "test fixture only",
            "review_status": "not_reviewed",
            "review": None,
            "interpretation_separation": "Direct observation, instrument measurement, laboratory result and interpretation are stored as separate fields/records.",
            "limitations": ["synthetic test fixture only"],
        }
    ]
    return bundle


class FieldMeasurementContractTests(unittest.TestCase):
    def test_empty_template_is_valid_but_remains_not_started(self):
        bundle = empty_bundle()
        self.assertEqual(validate_bundle(bundle), [])
        self.assertEqual(bundle["status"], "not_started")
        self.assertEqual(bundle["observations"], [])

    def test_nonempty_bundle_requires_creation_timestamp(self):
        bundle = valid_observed_bundle()
        bundle["created_at_utc"] = None
        errors = validate_bundle(bundle)
        self.assertTrue(any("created_at_utc" in error for error in errors))

    def test_valid_quantitative_measurement_requires_calibration_and_uncertainty(self):
        self.assertEqual(validate_bundle(valid_observed_bundle()), [])

    def test_rejects_date_only_or_local_time_timestamps(self):
        for invalid in ("2026-12-11", "2026-12-11T09:30:00", "2026-12-11T14:30:00+05:00"):
            bundle = valid_observed_bundle()
            bundle["observations"][0]["measurement_time_utc"] = invalid
            with self.subTest(value=invalid):
                errors = validate_bundle(bundle)
                self.assertTrue(any("measurement_time_utc" in e for e in errors))

    def test_rejects_instrument_reading_without_registered_calibration(self):
        bundle = valid_observed_bundle()
        bundle["instruments"][1]["calibration_status"] = "out_of_calibration"
        errors = validate_bundle(bundle)
        self.assertTrue(any("not calibrated/field-checked" in e for e in errors))

    def test_rejects_instrument_reading_without_uncertainty(self):
        bundle = valid_observed_bundle()
        bundle["observations"][0]["measurements"][0]["uncertainty"] = None
        errors = validate_bundle(bundle)
        self.assertTrue(any("requires an uncertainty record" in e for e in errors))

    def test_rejects_unregistered_instrument(self):
        bundle = valid_observed_bundle()
        bundle["observations"][0]["measurements"][0]["instrument_id"] = "UNKNOWN-01"
        errors = validate_bundle(bundle)
        self.assertTrue(any("requires a registered instrument" in e for e in errors))

    def test_rejects_duplicate_observation_ids_without_treating_repeats_as_independent(self):
        bundle = valid_observed_bundle()
        second = copy.deepcopy(bundle["observations"][0])
        second["station_id"] = bundle["observations"][0]["station_id"]
        second["measurements"][0]["measurement_id"] = "MEAS-002"
        second["measurements"][0]["replicate_index"] = 2
        bundle["observations"].append(second)
        errors = validate_bundle(bundle)
        self.assertTrue(any("duplicate observation_id" in e for e in errors))

    def test_rejects_sample_without_permission_and_custody(self):
        bundle = empty_bundle()
        bundle["samples"] = [{
            "sample_id": "S-001",
            "station_id": "CHG-M01",
            "candidate_id": "chagai_small_playas",
            "sample_material": "sediment",
            "sampling_method": "surface scraping",
            "depth_top_cm": 0,
            "depth_bottom_cm": 1,
            "sample_mass_g": 100,
            "collector_id": "operator-01",
            "collection_time_utc": UTC,
            "permission_reference": "",
            "container_id": "BAG-01",
            "seal_id": "SEAL-01",
            "chain_of_custody_events": [],
            "raw_file_ids": [],
        }]
        errors = validate_bundle(bundle)
        self.assertTrue(any("permission_reference" in e for e in errors))
        self.assertTrue(any("chain_of_custody_events" in e for e in errors))

    def test_rejects_raw_file_without_sha256_or_immutable_original_flag(self):
        bundle = empty_bundle()
        bundle["raw_files"] = [{
            "raw_file_id": "RAW-001",
            "relative_path_or_uri": "raw/photo.jpg",
            "sha256": "bad",
            "media_type": "image/jpeg",
            "captured_at_utc": UTC,
            "created_by": "operator",
            "is_original_unmodified": False,
        }]
        errors = validate_bundle(bundle)
        self.assertTrue(any("sha256" in e for e in errors))
        self.assertTrue(any("unmodified" in e for e in errors))

    def test_independent_review_requires_a_separate_review_record(self):
        bundle = valid_observed_bundle()
        bundle["observations"][0]["review_status"] = "independently_reviewed"
        errors = validate_bundle(bundle)
        self.assertTrue(any("requires a separate review record" in e for e in errors))

    def test_non_measured_record_cannot_carry_a_measurement_value(self):
        bundle = valid_observed_bundle()
        item = bundle["observations"][0]["measurements"][0]
        item["status"] = "not_measured"
        errors = validate_bundle(bundle)
        self.assertTrue(any("non-measured status must not contain" in e for e in errors))

    def test_not_started_status_cannot_hide_observation_records(self):
        bundle = valid_observed_bundle()
        bundle["status"] = "not_started"
        errors = validate_bundle(bundle)
        self.assertTrue(any("status not_started is inconsistent" in e for e in errors))


class FieldMeasurementReadinessTests(unittest.TestCase):
    def test_readiness_report_rebuilds_exactly_and_does_not_claim_fieldwork(self):
        from scripts.audit_field_measurement_readiness import (
            PROTOCOL, MATRIX, CAMPAIGN, LEGACY_LEDGER, MEASUREMENT_BUNDLE,
            build_readiness, read_json,
        )

        report = json.loads((ROOT / "data/field_validation/measurement_readiness.json").read_text(encoding="utf-8"))
        rebuilt = build_readiness(
            read_json(PROTOCOL), read_json(MATRIX), read_json(CAMPAIGN),
            read_json(LEGACY_LEDGER), read_json(MEASUREMENT_BUNDLE),
        )
        self.assertEqual(report, rebuilt)
        self.assertEqual(report["status"], "planning_complete_fieldwork_not_started")
        self.assertEqual(report["planning_state"]["measurement_domain_count"], 11)
        self.assertEqual(report["planning_state"]["preplanned_station_count"], 12)
        self.assertFalse(report["field_governance"]["fieldwork_authorized"])
        self.assertEqual(report["actual_field_evidence"]["legacy_field_observations"], 0)
        self.assertEqual(report["actual_field_evidence"]["structured_observations"], 0)
        self.assertEqual(report["actual_field_evidence"]["instrument_register_records"], 0)
        self.assertEqual(report["actual_field_evidence"]["sample_records"], 0)
        self.assertEqual(report["actual_field_evidence"]["independently_reviewed_observations"], 0)

    def test_eleven_requested_field_domains_are_in_the_method_plan(self):
        matrix = json.loads((ROOT / "data/field_validation/equipment_method_matrix.json").read_text(encoding="utf-8"))
        domain_ids = {item["id"] for item in matrix["measurement_domains"]}
        self.assertTrue({
            "gnss_geodesy", "soil_sediment_sampling", "grain_size", "mineralogy_geochemistry",
            "vegetation_biocrust", "surface_roughness_slope", "moisture",
            "temperature_meteorology", "repeat_calibration", "sample_provenance", "geotechnical_mobility"
        }.issubset(domain_ids))

    def test_geotechnical_protocol_has_a_separate_strict_trial_schema_and_no_lunar_claim(self):
        schema = json.loads((ROOT / "data/field_validation/geotechnical_trial_schema.json").read_text(encoding="utf-8"))
        matrix = json.loads((ROOT / "data/field_validation/equipment_method_matrix.json").read_text(encoding="utf-8"))
        readiness = json.loads((ROOT / "data/field_validation/measurement_readiness.json").read_text(encoding="utf-8"))
        domain = next(item for item in matrix["measurement_domains"] if item["id"] == "geotechnical_mobility")
        self.assertIn("penetration_index_mm_per_blow_or_cone_index_kpa", domain["required_fields"])
        self.assertIn("wheel_sinkage_mm", domain["required_fields"])
        self.assertEqual(schema["$defs"]["testRun"]["properties"]["measurements"]["items"]["$ref"], "#/$defs/measurement")
        self.assertIn("not lunar", schema["interpretation_boundary"].lower())
        self.assertEqual(readiness["planning_state"]["measurement_domain_count"], 11)
        self.assertEqual(readiness["actual_field_evidence"]["geotechnical_mobility_measurements"], 0)


if __name__ == "__main__":
    unittest.main()
