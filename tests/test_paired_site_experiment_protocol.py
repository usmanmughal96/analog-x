import copy
import json
import unittest
from pathlib import Path

from scripts.validate_paired_site_experiment import validate_observation_record, validate_plan

ROOT = Path(__file__).resolve().parents[1]
PLAN = json.loads((ROOT / "data/field_validation/paired_site_experiment_protocol.json").read_text(encoding="utf-8"))
LEDGER = json.loads((ROOT / "data/field_validation/observations.json").read_text(encoding="utf-8"))


class PairedSiteExperimentProtocolTests(unittest.TestCase):
    def test_protocol_is_draft_and_current_ledger_is_empty(self):
        self.assertEqual(validate_plan(PLAN, LEDGER), [])
        self.assertEqual(PLAN["status"], "draft_protocol_not_registered")
        self.assertEqual(PLAN["fieldwork_status"], "not_started")
        self.assertEqual(PLAN["observation_status"], "not_collected")
        self.assertEqual(LEDGER["status"], "not_started")
        self.assertEqual(LEDGER["observations"], [])

    def test_design_has_matched_arms_blinding_and_measurable_primary_outcome(self):
        self.assertEqual(PLAN["site_selection"]["candidate_arm"]["arm_code"], "A")
        self.assertEqual(PLAN["site_selection"]["comparator_arm"]["arm_code"], "B")
        self.assertNotEqual(
            PLAN["site_selection"]["candidate_arm"]["selection_method"],
            PLAN["site_selection"]["comparator_arm"]["selection_method"],
        )
        self.assertGreaterEqual(PLAN["design"]["minimum_matched_transect_pairs"], 3)
        self.assertEqual(PLAN["design"]["minimum_planned_station_count_per_arm"], 15)
        self.assertEqual(PLAN["primary_outcome"]["unit"], "metres")
        self.assertIn("without seeing the predicted orbital boundary",
                      PLAN["roles_and_blinding"]["field_reference_team"])

    def test_plan_validator_rejects_premature_promotion_and_missing_governance(self):
        broken = copy.deepcopy(PLAN)
        broken["status"] = "validated"
        broken["pre_field_go_no_go"] = ["Go to site and take photos"]
        errors = validate_plan(broken, LEDGER)
        self.assertTrue(any("status must remain" in error for error in errors))
        self.assertTrue(any("landowner or competent-authority access permission" in error for error in errors))
        self.assertTrue(any("Current security, travel, weather" in error for error in errors))

    def test_plan_validator_rejects_weak_sample_design_or_unblinded_capture(self):
        broken = copy.deepcopy(PLAN)
        broken["design"]["minimum_matched_transect_pairs"] = 1
        broken["roles_and_blinding"]["field_reference_team"] = "Team sees the satellite boundary."
        errors = validate_plan(broken)
        self.assertTrue(any("three matched transect pairs" in error for error in errors))
        self.assertTrue(any("blinded to predicted orbital boundary" in error for error in errors))

    def test_field_validation_kit_has_paired_site_experiment_mode(self):
        page = (ROOT / "field-validation.html").read_text(encoding="utf-8")
        for control in ("experimentMode", "armCode", "matchedPairId", "transectId", "surfaceClass", "measurementTime", "permissionDecision", "observerCode"):
            self.assertIn(f'id="{control}"', page)
        self.assertIn("AX-PAIRED-HAMUN-001", page)
        self.assertIn("Paired-site protocol field required", page)
        self.assertIn('if(paired)$("candidate").value="hamun_i_mashkel"', page)

    def test_boundary_reference_record_requires_ten_unique_measured_vertices(self):
        from scripts.validate_paired_site_experiment import validate_boundary_reference_record

        vertices = [
            {
                "vertex_id": f"V{index:02d}",
                "latitude_wgs84": 27.0 + index * 0.0001,
                "longitude_wgs84": 64.0 + index * 0.0001,
                "coordinate_accuracy_m": 2.5,
                "measurement_time_utc": "2026-12-07T07:05:00.000Z",
                "observer_code": "OBSERVER-TEST",
            }
            for index in range(10)
        ]
        boundary = {
            "record_type": "transect_boundary_reference",
            "experiment_id": "AX-PAIRED-HAMUN-001",
            "candidate_id": "hamun_i_mashkel",
            "arm_code": "A",
            "boundary_record_id": "BOUNDARY-TEST-01",
            "matched_pair_id": "PAIR-TEST-01",
            "transect_id": "TRANSECT-TEST-01",
            "frozen_orbital_boundary_code": "MAP-CODE-TEST-01",
            "frozen_orbital_boundary_sha256": "a" * 64,
            "field_reference_vertices": vertices,
            "observer_code": "OBSERVER-TEST",
            "permission_status": "Synthetic permit notes for unit test only",
            "permission_decision": "documented_for_activity",
            "safety_observations": "Synthetic fixture only",
            "blinding_confirmation": True,
        }
        self.assertEqual(validate_boundary_reference_record(boundary, PLAN), [])

        broken = copy.deepcopy(boundary)
        broken["field_reference_vertices"] = vertices[:9]
        self.assertTrue(any(
            "at least ten field-reference boundary vertices" in error
            for error in validate_boundary_reference_record(broken, PLAN)
        ))

        broken = copy.deepcopy(boundary)
        broken["field_reference_vertices"][1]["vertex_id"] = "V00"
        self.assertTrue(any(
            "unique vertex_id" in error
            for error in validate_boundary_reference_record(broken, PLAN)
        ))

        broken = copy.deepcopy(boundary)
        broken["field_reference_vertices"][0]["latitude_wgs84"] = 95
        self.assertTrue(any(
            "latitude_wgs84" in error
            for error in validate_boundary_reference_record(broken, PLAN)
        ))

        broken = copy.deepcopy(boundary)
        broken["blinding_confirmation"] = False
        self.assertTrue(any(
            "blinding_confirmation" in error
            for error in validate_boundary_reference_record(broken, PLAN)
        ))

    def test_field_validation_kit_boundary_capture_is_separate_and_exportable(self):
        page = (ROOT / "field-validation.html").read_text(encoding="utf-8")
        self.assertIn('id="pairedBoundaryCapture"', page)
        self.assertIn('id="boundaryVerticesJson"', page)
        self.assertIn('id="boundaryRecordsList"', page)
        self.assertIn("function validateBoundaryRecord", page)
        self.assertIn("function saveBoundary", page)
        self.assertIn("transect_boundaries:boundaryRecords", page)
        self.assertIn("at least ten field-reference boundary vertices are required", page)
        self.assertIn("without viewing the predicted orbital boundary", page)

    def test_future_record_contract_accepts_test_fixture_only(self):
        fixture = {
            "experiment_id":"AX-PAIRED-HAMUN-001","arm_code":"A",
            "matched_pair_id":"PAIR-TEST-01","transect_id":"TRANSECT-TEST-01",
            "station_id":"STATION-TEST-01","date_utc":"2026-12-07T07:00:00Z",
            "measurement_time_utc":"2026-12-07T07:05:00Z","observer_code":"OBSERVER-TEST",
            "latitude_wgs84":27.0,"longitude_wgs84":64.0,"coordinate_accuracy_m":3.0,
            "coordinate_method":"GNSS","surface_class":"uncertain",
            "surface_description":"Synthetic unit-test fixture only; not a site observation.",
            "photo_ids":["PHOTO-TEST-01"],"instrument_ids":["GNSS-TEST-01"],
            "calibration_status":"Synthetic test fixture; no real instrument.",
            "uncertainty_notes":"Fixture value only; do not interpret as measurement.",
            "permission_status":"Synthetic permit record for test only","permission_decision":"documented_for_activity","safety_observations":"Synthetic fixture only."
        }
        self.assertEqual(validate_observation_record(fixture, PLAN), [])

    def test_future_record_contract_rejects_bad_coordinates_time_and_labels(self):
        fixture = {
            "experiment_id":"AX-PAIRED-HAMUN-001","arm_code":"A",
            "matched_pair_id":"P1","transect_id":"T1","station_id":"S1",
            "date_utc":"2026-12-07","measurement_time_utc":"2026-12-07T07:05:00",
            "observer_code":"OBSERVER-TEST","latitude_wgs84":95,"longitude_wgs84":200,
            "coordinate_accuracy_m":-1,"coordinate_method":"GNSS",
            "surface_class":"bright_means_salt","surface_description":"Fixture",
            "photo_ids":[],"instrument_ids":[],"calibration_status":"not checked",
            "uncertainty_notes":"test only","permission_status":"pending","permission_decision":"unknown","safety_observations":"test only"
        }
        errors = validate_observation_record(fixture, PLAN)
        self.assertTrue(any("date_utc" in error for error in errors))
        self.assertTrue(any("measurement_time_utc" in error for error in errors))
        self.assertTrue(any("latitude_wgs84" in error for error in errors))
        self.assertTrue(any("longitude_wgs84" in error for error in errors))
        self.assertTrue(any("coordinate_accuracy_m" in error for error in errors))
        self.assertTrue(any("controlled vocabulary" in error for error in errors))
        self.assertTrue(any("permission_decision" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
