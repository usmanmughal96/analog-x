import unittest

from scripts.validate_rover_mobility_assessment import (
    TERRAIN_FIELDS,
    VEHICLE_FIELDS,
    validate_assessment,
)


class RoverMobilityGateTests(unittest.TestCase):
    def empty_assessment(self):
        return {
            "vehicle_requirements": {key: None for key in VEHICLE_FIELDS},
            "terrain_evidence": {key: None for key in TERRAIN_FIELDS},
            "routes": [],
            "traverse_trials": [],
            "engineering_review": {},
        }

    def complete_fixture(self):
        data = self.empty_assessment()
        data["vehicle_requirements"] = {key: "documented" for key in VEHICLE_FIELDS}
        for key in (
            "operating_mass_kg", "wheel_radius_m", "wheel_width_m", "ground_clearance_m",
            "maximum_longitudinal_slope_deg", "maximum_cross_slope_deg",
            "maximum_step_height_m", "maximum_obstacle_height_m", "allowable_sinkage_m",
            "maximum_slip_ratio", "minimum_traction_or_shear_limit", "ground_pressure_kpa",
            "turning_radius_m", "maximum_speed_m_s", "braking_distance_m", "energy_budget_wh",
        ):
            data["vehicle_requirements"][key] = 1
        data["vehicle_requirements"]["wheel_count"] = 6
        data["terrain_evidence"] = {key: "documented" for key in TERRAIN_FIELDS}
        data["routes"] = [{
            "route_id": "R-01",
            "hazard_map_source": "independent high-resolution map DOI",
            "dem_resolution_m": 0.1,
            "segments": [{
                "segment_id": "R-01-S01",
                "max_longitudinal_slope_deg": 5,
                "max_cross_slope_deg": 3,
                "maximum_step_m": 0.05,
                "maximum_obstacle_m": 0.1,
                "vertical_uncertainty_m": 0.02,
                "horizontal_uncertainty_m": 0.03,
                "coverage_pct": 99.9,
                "bearing_strength_source": "field test report",
                "traction_evidence_source": "instrumented wheel-soil test",
            }],
        }]
        data["traverse_trials"] = [{
            "trial_id": "TR-01",
            "date_utc": "2026-01-01T00:00:00Z",
            "route_id": "R-01",
            "vehicle_configuration": "loaded test configuration",
            "instrumentation": ["wheel odometry", "IMU"],
            "raw_log_reference": "https://example.org/test-log",
            "result": "pass",
            "failure_or_deviation_notes": "No deviations recorded.",
        }]
        data["engineering_review"] = {
            "reviewer_name": "Independent engineer",
            "affiliation": "Test organization",
            "qualification": "Mobility engineer",
            "review_date_utc": "2026-01-02T00:00:00Z",
            "evidence_reviewed": ["vehicle specification", "route map", "trial log"],
            "decision": "approved_for_defined_test_scope",
            "limitations": "Only the named test configuration and route.",
        }
        return data

    def test_empty_template_remains_not_established(self):
        result = validate_assessment(self.empty_assessment())
        self.assertEqual(result["status"], "not_established")
        self.assertFalse(result["evidence_package_complete"])
        self.assertGreaterEqual(len(result["blockers"]), 5)

    def test_documented_evidence_package_passes_completeness_gate_only(self):
        result = validate_assessment(self.complete_fixture())
        self.assertEqual(result["status"], "evidence_package_complete_pending_mission_authority")
        self.assertTrue(result["evidence_package_complete"])
        self.assertIn("not a finding of safety", result["interpretation"])

    def test_route_segment_missing_bearing_evidence_blocks_package(self):
        data = self.complete_fixture()
        del data["routes"][0]["segments"][0]["bearing_strength_source"]
        result = validate_assessment(data)
        self.assertFalse(result["route_assessment_complete"])
        self.assertEqual(result["status"], "not_established")
        self.assertTrue(any("bearing_strength_source" in item for item in result["blockers"]))

    def test_unapproved_review_does_not_pass(self):
        data = self.complete_fixture()
        data["engineering_review"]["decision"] = "inconclusive"
        result = validate_assessment(data)
        self.assertFalse(result["independent_engineering_review_complete"])
        self.assertEqual(result["status"], "not_established")


if __name__ == "__main__":
    unittest.main()
