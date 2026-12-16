#!/usr/bin/env python3
"""Validate a JEPA prediction bundle before adding expected information gain to a QUBO input.

This bridge does not train or execute JEPA. It rejects unreviewed, uncalibrated,
out-of-domain, incomplete or synthetic predictions. The EIG weight remains an
explicit human planning preference.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import re
from pathlib import Path
from typing import Any

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _require_sha256(value: Any, label: str) -> str:
    if not isinstance(value, str) or not SHA256_RE.fullmatch(value):
        raise ValueError(f"{label} must be a lowercase 64-character SHA-256 hex digest")
    return value


def _require_nonempty(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} is required")
    return value.strip()


def _finite_nonnegative(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be a finite non-negative number")
    result = float(value)
    if not math.isfinite(result) or result < 0:
        raise ValueError(f"{label} must be a finite non-negative number")
    return result


def validate_prediction_bundle(
    bundle: dict[str, Any],
    candidate_ids: set[str],
) -> dict[str, dict[str, Any]]:
    """Validate a completed, reviewed prediction bundle for exactly these candidates."""
    if not isinstance(bundle, dict):
        raise ValueError("Prediction bundle must be a JSON object")
    if bundle.get("schema_version") != "1.0.0":
        raise ValueError("Unsupported JEPA prediction-bundle schema_version")
    if bundle.get("status") != "approved_for_observation_planning":
        raise ValueError(
            "Prediction bundle is not approved_for_observation_planning; "
            "draft, research, synthetic and unreviewed outputs are rejected"
        )
    if bundle.get("synthetic_test_fixture") is True or bundle.get("is_synthetic") is True:
        raise ValueError("Synthetic or test-fixture predictions cannot enter the QUBO planner")

    model = bundle.get("model")
    if not isinstance(model, dict):
        raise ValueError("model metadata is required")
    _require_nonempty(model.get("model_id"), "model.model_id")
    _require_nonempty(model.get("model_revision"), "model.model_revision")
    _require_nonempty(model.get("architecture"), "model.architecture")
    _require_sha256(model.get("weights_sha256"), "model.weights_sha256")
    if model.get("training_status") != "completed":
        raise ValueError("A completed model training record is required")

    provenance = bundle.get("provenance")
    if not isinstance(provenance, dict):
        raise ValueError("provenance metadata is required")
    _require_nonempty(provenance.get("prediction_run_id"), "provenance.prediction_run_id")
    _require_nonempty(provenance.get("generated_at_utc"), "provenance.generated_at_utc")
    _require_sha256(provenance.get("input_manifest_sha256"), "provenance.input_manifest_sha256")
    _require_sha256(provenance.get("calibration_report_sha256"), "provenance.calibration_report_sha256")
    _require_sha256(provenance.get("holdout_manifest_sha256"), "provenance.holdout_manifest_sha256")
    _require_nonempty(bundle.get("target_definition"), "target_definition")

    evaluation = bundle.get("evaluation")
    if not isinstance(evaluation, dict):
        raise ValueError("evaluation gate record is required")
    expected_states = {
        "spatial_holdout_status": "passed",
        "temporal_holdout_status": "passed",
        "uncertainty_calibration_status": "passed",
        "ood_evaluation_status": "passed",
        "independent_review_status": "approved",
        "data_rights_review_status": "approved",
    }
    for gate, expected in expected_states.items():
        if evaluation.get(gate) != expected:
            raise ValueError(f"JEPA prediction gate not passed: {gate} must be {expected}")

    rows = bundle.get("predictions")
    if not isinstance(rows, list) or not rows:
        raise ValueError("predictions must be a non-empty list")
    parsed: dict[str, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Every prediction record must be an object")
        candidate_id = _require_nonempty(row.get("candidate_id"), "prediction.candidate_id")
        if candidate_id in parsed:
            raise ValueError(f"Duplicate prediction for candidate {candidate_id}")
        if candidate_id not in candidate_ids:
            raise ValueError(f"Prediction candidate is not in the QUBO input: {candidate_id}")
        if row.get("ood_status") != "in_domain":
            raise ValueError(f"Out-of-domain prediction cannot enter QUBO: {candidate_id}")
        eig = _finite_nonnegative(row.get("expected_information_gain_nats"), f"{candidate_id}.expected_information_gain_nats")
        uncertainty = _finite_nonnegative(row.get("predictive_uncertainty_nats"), f"{candidate_id}.predictive_uncertainty_nats")
        interval = row.get("uncertainty_interval_nats")
        if not isinstance(interval, list) or len(interval) != 2:
            raise ValueError(f"{candidate_id}.uncertainty_interval_nats must have two bounds")
        low = _finite_nonnegative(interval[0], f"{candidate_id}.uncertainty_interval_nats[0]")
        high = _finite_nonnegative(interval[1], f"{candidate_id}.uncertainty_interval_nats[1]")
        if low > eig or eig > high:
            raise ValueError(f"{candidate_id} EIG must lie inside its reported uncertainty interval")
        if eig > uncertainty + 1e-9:
            raise ValueError(f"{candidate_id} EIG cannot exceed declared predictive uncertainty")
        observations = row.get("source_observation_ids")
        if not isinstance(observations, list) or not observations:
            raise ValueError(f"{candidate_id} must cite at least one source observation ID")
        if not all(isinstance(value, str) and value.strip() for value in observations):
            raise ValueError(f"{candidate_id} source observation IDs must be non-empty strings")
        parsed[candidate_id] = {
            "expected_information_gain_nats": eig,
            "predictive_uncertainty_nats": uncertainty,
            "uncertainty_interval_nats": [low, high],
            "ood_status": "in_domain",
            "source_observation_ids": sorted(set(observations)),
        }

    missing = candidate_ids - set(parsed)
    extra = set(parsed) - candidate_ids
    if missing or extra:
        raise ValueError(
            "Prediction bundle must cover every QUBO candidate exactly once; "
            f"missing={sorted(missing)}, extra={sorted(extra)}"
        )
    return parsed


def build_problem_with_jepa_information_gain(
    problem: dict[str, Any],
    bundle: dict[str, Any],
    information_gain_weight: float = 1.0,
) -> dict[str, Any]:
    """Return a copy of a QUBO problem enriched with approved per-site EIG."""
    weight = _finite_nonnegative(information_gain_weight, "information_gain_weight")
    if weight <= 0:
        raise ValueError("information_gain_weight must be greater than zero to apply JEPA EIG")
    sites = problem.get("sites")
    if not isinstance(sites, list) or not sites:
        raise ValueError("QUBO problem must contain a non-empty sites list")
    candidate_ids = {
        str(site.get("id", "")).strip() for site in sites if isinstance(site, dict)
    }
    if "" in candidate_ids or len(candidate_ids) != len(sites):
        raise ValueError("QUBO candidate IDs must be non-empty and unique")
    predictions = validate_prediction_bundle(bundle, candidate_ids)

    enriched = copy.deepcopy(problem)
    for site in enriched["sites"]:
        record = predictions[site["id"]]
        site["expected_information_gain_nats"] = record["expected_information_gain_nats"]
        site["jepa_predictive_uncertainty_nats"] = record["predictive_uncertainty_nats"]
        site["jepa_eig_interval_nats"] = record["uncertainty_interval_nats"]
        site["jepa_source_observation_ids"] = record["source_observation_ids"]
    enriched["information_gain_weight"] = weight
    enriched["jepa_prediction_provenance"] = {
        "model_id": bundle["model"]["model_id"],
        "model_revision": bundle["model"]["model_revision"],
        "model_weights_sha256": bundle["model"]["weights_sha256"],
        "prediction_run_id": bundle["provenance"]["prediction_run_id"],
        "input_manifest_sha256": bundle["provenance"]["input_manifest_sha256"],
        "calibration_report_sha256": bundle["provenance"]["calibration_report_sha256"],
        "holdout_manifest_sha256": bundle["provenance"]["holdout_manifest_sha256"],
        "independent_review_status": bundle["evaluation"]["independent_review_status"],
        "data_rights_review_status": bundle["evaluation"]["data_rights_review_status"],
        "target_definition": bundle["target_definition"],
        "interpretation": (
            "Externally reviewed expected information gain in nats is a planning reward only. "
            "It is not an analog-suitability score, physical observation, mission authorization "
            "or evidence that the candidate is safe or accessible."
        ),
    }
    return enriched


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Existing finite QUBO problem JSON")
    parser.add_argument("--predictions", required=True, help="Validated JEPA prediction bundle JSON")
    parser.add_argument("--information-gain-weight", type=float, default=1.0)
    parser.add_argument("--output", required=True, help="Output enriched QUBO problem JSON")
    args = parser.parse_args()

    problem = json.loads(Path(args.input).read_text(encoding="utf-8"))
    bundle = json.loads(Path(args.predictions).read_text(encoding="utf-8"))
    enriched = build_problem_with_jepa_information_gain(problem, bundle, args.information_gain_weight)
    Path(args.output).write_text(json.dumps(enriched, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": "validated_jepa_eig_added_to_qubo_input",
        "candidate_count": len(enriched["sites"]),
        "information_gain_weight": enriched["information_gain_weight"],
        "prediction_run_id": enriched["jepa_prediction_provenance"]["prediction_run_id"],
        "output": args.output,
        "quantum_advantage_claimed": False
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
