from __future__ import annotations

import copy
import json
import math
import unittest
from pathlib import Path

from quantum.field_campaign_qubo import build_model, portfolio_objective_coefficients, solve_exact
from quantum.jepa_observation_bridge import (
    build_problem_with_jepa_information_gain,
    validate_prediction_bundle,
)

ROOT = Path(__file__).resolve().parents[1]


def approved_test_bundle(candidate_ids: list[str]) -> dict:
    """In-memory contract fixture only; it is never written or represented as a model output."""
    predictions = []
    for index, candidate_id in enumerate(candidate_ids):
        eig = 0.20 + index * 0.01
        predictions.append({
            "candidate_id": candidate_id,
            "expected_information_gain_nats": eig,
            "predictive_uncertainty_nats": 0.60 + index * 0.01,
            "uncertainty_interval_nats": [eig - 0.05, eig + 0.05],
            "ood_status": "in_domain",
            "source_observation_ids": [f"test-observation-{index + 1}"],
        })
    return {
        "schema_version": "1.0.0",
        "status": "approved_for_observation_planning",
        "target_definition": "Test-only abstract latent target used to exercise the JSON contract.",
        "model": {
            "model_id": "unit-test-jepa-model",
            "model_revision": "fixture-revision",
            "architecture": "cross_modal_temporal_JEPA",
            "weights_sha256": "a" * 64,
            "training_status": "completed",
        },
        "provenance": {
            "prediction_run_id": "unit-test-run",
            "generated_at_utc": "2026-12-16T00:00:00Z",
            "input_manifest_sha256": "b" * 64,
            "calibration_report_sha256": "c" * 64,
            "holdout_manifest_sha256": "d" * 64,
        },
        "evaluation": {
            "spatial_holdout_status": "passed",
            "temporal_holdout_status": "passed",
            "uncertainty_calibration_status": "passed",
            "ood_evaluation_status": "passed",
            "independent_review_status": "approved",
            "data_rights_review_status": "approved",
        },
        "predictions": predictions,
    }


class JEPAObservationBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.problem = json.loads(
            (ROOT / "quantum/examples/pakistan_field_campaign.json").read_text(encoding="utf-8")
        )
        cls.candidate_ids = [site["id"] for site in cls.problem["sites"]]

    def test_approved_bundle_maps_exact_candidates_and_preserves_input(self):
        bundle = approved_test_bundle(self.candidate_ids)
        original_problem = copy.deepcopy(self.problem)
        original_bundle = copy.deepcopy(bundle)
        enriched = build_problem_with_jepa_information_gain(self.problem, bundle, 1.5)

        self.assertEqual(self.problem, original_problem)
        self.assertEqual(bundle, original_bundle)
        self.assertEqual(enriched["information_gain_weight"], 1.5)
        self.assertEqual(enriched["jepa_prediction_provenance"]["prediction_run_id"], "unit-test-run")
        self.assertEqual(
            {site["id"] for site in enriched["sites"]},
            set(self.candidate_ids),
        )
        for site in enriched["sites"]:
            self.assertGreater(site["expected_information_gain_nats"], 0)
            self.assertEqual(site["ood_status"] if "ood_status" in site else "in_domain", "in_domain")
            self.assertTrue(site["jepa_source_observation_ids"])

    def test_jepa_eig_changes_linear_objective_only_when_weight_is_nonzero(self):
        bundle = approved_test_bundle(self.candidate_ids)
        enriched = build_problem_with_jepa_information_gain(self.problem, bundle, 2.0)
        base_coeff = portfolio_objective_coefficients(self.problem)
        jepa_coeff = portfolio_objective_coefficients(enriched)
        eig_by_id = {
            row["candidate_id"]: row["expected_information_gain_nats"]
            for row in bundle["predictions"]
        }
        for index, site in enumerate(self.problem["sites"]):
            self.assertAlmostEqual(
                jepa_coeff["linear"][index],
                base_coeff["linear"][index] - 2.0 * eig_by_id[site["id"]],
                places=10,
            )

        zero_weight = copy.deepcopy(enriched)
        zero_weight["information_gain_weight"] = 0.0
        self.assertEqual(portfolio_objective_coefficients(zero_weight), base_coeff)

    def test_qUBO_exact_solution_retains_original_hard_constraints(self):
        bundle = approved_test_bundle(self.candidate_ids)
        enriched = build_problem_with_jepa_information_gain(self.problem, bundle, 0.75)
        model = build_model(enriched)
        result = solve_exact(model)
        self.assertEqual(result["selected_site_count"], enriched["selected_site_count"])
        self.assertLessEqual(result["selected_cost_units"], enriched["budget_units"])
        self.assertTrue(result["budget_feasible"])
        self.assertEqual(model["assumptions"]["information_gain_weight"], 0.75)

    def test_draft_or_synthetic_bundle_is_rejected(self):
        bundle = approved_test_bundle(self.candidate_ids)
        bundle["status"] = "research_candidate"
        with self.assertRaisesRegex(ValueError, "not approved_for_observation_planning"):
            validate_prediction_bundle(bundle, set(self.candidate_ids))

        bundle = approved_test_bundle(self.candidate_ids)
        bundle["synthetic_test_fixture"] = True
        with self.assertRaisesRegex(ValueError, "Synthetic or test-fixture"):
            validate_prediction_bundle(bundle, set(self.candidate_ids))

    def test_each_evaluation_gate_fails_closed(self):
        gates = (
            "spatial_holdout_status",
            "temporal_holdout_status",
            "uncertainty_calibration_status",
            "ood_evaluation_status",
            "independent_review_status",
            "data_rights_review_status",
        )
        for gate in gates:
            with self.subTest(gate=gate):
                bundle = approved_test_bundle(self.candidate_ids)
                bundle["evaluation"][gate] = "not_run"
                with self.assertRaisesRegex(ValueError, gate):
                    validate_prediction_bundle(bundle, set(self.candidate_ids))

    def test_missing_duplicate_and_unexpected_candidate_predictions_are_rejected(self):
        bundle = approved_test_bundle(self.candidate_ids)
        bundle["predictions"].pop()
        with self.assertRaisesRegex(ValueError, "missing="):
            validate_prediction_bundle(bundle, set(self.candidate_ids))

        bundle = approved_test_bundle(self.candidate_ids)
        bundle["predictions"][1]["candidate_id"] = bundle["predictions"][0]["candidate_id"]
        with self.assertRaisesRegex(ValueError, "Duplicate prediction"):
            validate_prediction_bundle(bundle, set(self.candidate_ids))

        bundle = approved_test_bundle(self.candidate_ids)
        bundle["predictions"][0]["candidate_id"] = "not-a-campaign-candidate"
        with self.assertRaisesRegex(ValueError, "not in the QUBO input"):
            validate_prediction_bundle(bundle, set(self.candidate_ids))

    def test_bad_provenance_and_ood_records_are_rejected(self):
        bundle = approved_test_bundle(self.candidate_ids)
        bundle["model"]["weights_sha256"] = "not-a-hash"
        with self.assertRaisesRegex(ValueError, "weights_sha256"):
            validate_prediction_bundle(bundle, set(self.candidate_ids))

        bundle = approved_test_bundle(self.candidate_ids)
        bundle["predictions"][0]["ood_status"] = "out_of_distribution"
        with self.assertRaisesRegex(ValueError, "Out-of-domain"):
            validate_prediction_bundle(bundle, set(self.candidate_ids))

    def test_invalid_information_gain_uncertainty_and_interval_are_rejected(self):
        cases = [
            ("expected_information_gain_nats", -0.1),
            ("expected_information_gain_nats", float("nan")),
            ("predictive_uncertainty_nats", float("inf")),
        ]
        for field, value in cases:
            with self.subTest(field=field, value=value):
                bundle = approved_test_bundle(self.candidate_ids)
                bundle["predictions"][0][field] = value
                with self.assertRaises(ValueError):
                    validate_prediction_bundle(bundle, set(self.candidate_ids))

        bundle = approved_test_bundle(self.candidate_ids)
        bundle["predictions"][0]["uncertainty_interval_nats"] = [0.5, 0.1]
        with self.assertRaisesRegex(ValueError, "inside its reported uncertainty interval"):
            validate_prediction_bundle(bundle, set(self.candidate_ids))

        bundle = approved_test_bundle(self.candidate_ids)
        bundle["predictions"][0]["expected_information_gain_nats"] = 10.0
        bundle["predictions"][0]["uncertainty_interval_nats"] = [9.0, 11.0]
        with self.assertRaisesRegex(ValueError, "cannot exceed declared predictive uncertainty"):
            validate_prediction_bundle(bundle, set(self.candidate_ids))

    def test_zero_or_invalid_weight_cannot_activate_jepa_reward(self):
        bundle = approved_test_bundle(self.candidate_ids)
        with self.assertRaisesRegex(ValueError, "greater than zero"):
            build_problem_with_jepa_information_gain(self.problem, bundle, 0.0)
        with self.assertRaises(ValueError):
            build_problem_with_jepa_information_gain(self.problem, bundle, -1.0)


if __name__ == "__main__":
    unittest.main()
