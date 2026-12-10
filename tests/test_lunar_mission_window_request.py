import unittest
from copy import deepcopy
from datetime import datetime, timezone

from scripts.validate_lunar_mission_window_request import validate_request


TEMPLATE = {
    "schema_version": "1.0.0",
    "status": "awaiting_operator_declared_window",
    "mission_window": {
        "mission_or_campaign_id": None,
        "start_utc": None,
        "end_utc": None,
        "sampling_step_minutes": None,
        "window_source_or_plan_reference": None,
    },
    "operator_confirmation": {
        "confirmed": False,
        "confirmed_by_role": None,
        "confirmed_at_utc": None,
        "confirmation_reference": None,
    },
}


class LunarMissionWindowRequestTests(unittest.TestCase):
    def test_template_fails_closed_until_operator_supplies_all_fields(self):
        result = validate_request(TEMPLATE)
        self.assertFalse(result["ready"])
        self.assertEqual(result["status"], "awaiting_operator_declared_window")
        self.assertIn("start_utc must be an explicit ISO-8601 UTC timestamp ending in Z", result["errors"])
        self.assertIn("operator_confirmation.confirmed must be true", result["errors"])
        self.assertIn("An exploratory calendar-year baseline", result["must_not_substitute"])

    def test_valid_operator_declared_window_passes_structural_preflight(self):
        request = deepcopy(TEMPLATE)
        request["mission_window"] = {
            "mission_or_campaign_id": "MISSION-OPS-01",
            "start_utc": "2030-01-01T00:00:00Z",
            "end_utc": "2030-01-08T00:00:00Z",
            "sampling_step_minutes": 30,
            "window_source_or_plan_reference": "Approved operations plan reference OPS-01",
        }
        request["operator_confirmation"] = {
            "confirmed": True,
            "confirmed_by_role": "Mission planning lead",
            "confirmed_at_utc": "2026-12-10T12:00:00Z",
            "confirmation_reference": "Owner-confirmed planning record",
        }
        result = validate_request(request)
        self.assertTrue(result["ready"])
        self.assertEqual(result["status"], "ready_for_operator_supplied_spice_run")
        self.assertEqual(result["mission_or_campaign_id"], "MISSION-OPS-01")

    def test_rejects_non_utc_time_and_invalid_order(self):
        request = deepcopy(TEMPLATE)
        request["mission_window"] = {
            "mission_or_campaign_id": "MISSION-OPS-01",
            "start_utc": "2030-01-01T05:00:00+05:00",
            "end_utc": "2029-12-31T00:00:00Z",
            "sampling_step_minutes": 30,
            "window_source_or_plan_reference": "OPS-01",
        }
        request["operator_confirmation"] = {
            "confirmed": True,
            "confirmed_by_role": "Mission planning lead",
            "confirmed_at_utc": "2026-12-10T12:00:00Z",
            "confirmation_reference": "OPS-01",
        }
        errors = validate_request(request)["errors"]
        self.assertTrue(any("start_utc must be an explicit" in item for item in errors))
        self.assertIn("end_utc must be later than start_utc", errors)

    def test_rejects_invalid_step_and_missing_confirmation_source(self):
        request = deepcopy(TEMPLATE)
        request["mission_window"] = {
            "mission_or_campaign_id": "MISSION-OPS-01",
            "start_utc": "2030-01-01T00:00:00Z",
            "end_utc": "2030-01-02T00:00:00Z",
            "sampling_step_minutes": 1,
            "window_source_or_plan_reference": "OPS-01",
        }
        request["operator_confirmation"] = {
            "confirmed": True,
            "confirmed_by_role": "Mission planning lead",
            "confirmed_at_utc": "2026-12-10T12:00:00Z",
            "confirmation_reference": "",
        }
        errors = validate_request(request)["errors"]
        self.assertIn("sampling_step_minutes must be an integer from 5 to 120", errors)
        self.assertIn("operator_confirmation.confirmation_reference is required", errors)

    def test_committed_mission_window_template_remains_unset(self):
        import json
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        request = json.loads((root / "data/moon/mission_window_request.template.json").read_text(encoding="utf-8"))
        self.assertEqual(request["status"], "awaiting_operator_declared_window")
        self.assertFalse(validate_request(request)["ready"])


if __name__ == "__main__":
    unittest.main()
