#!/usr/bin/env python3
"""Audit monotonic feature dependence in the retained Moon/Mars terrain shortlists.

This is a shortlist-only descriptive diagnostic. It is not a global-population
correlation estimate, a validation test, or a change to the scoring model.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Sequence

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data/global_discovery/global_discovery.json"
DEFAULT_OUTPUT = ROOT / "data/validation/candidate_feature_correlation_audit.json"
FEATURES = (
    "median_slope_deg",
    "p90_slope_deg",
    "p95_slope_deg",
    "p90_local_relief_m",
    "elevation_iqr_m",
    "detrended_roughness_rms_m",
    "slope_under_5_deg_pct",
    "slope_over_20_deg_pct",
)
HIGH_DEPENDENCE_REVIEW_THRESHOLD = 0.70


def finite_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def average_ranks(values: Sequence[float]) -> list[float]:
    """Return one-based average ranks, preserving ties."""
    order = sorted(range(len(values)), key=lambda index: (float(values[index]), index))
    ranks = [0.0] * len(values)
    cursor = 0
    while cursor < len(order):
        end = cursor + 1
        current = float(values[order[cursor]])
        while end < len(order) and float(values[order[end]]) == current:
            end += 1
        average_rank = ((cursor + 1) + end) / 2.0
        for position in range(cursor, end):
            ranks[order[position]] = average_rank
        cursor = end
    return ranks


def pearson_correlation(left: Sequence[float], right: Sequence[float]) -> float | None:
    if len(left) != len(right) or len(left) < 3:
        return None
    mean_left = sum(left) / len(left)
    mean_right = sum(right) / len(right)
    numerator = sum(
        (x - mean_left) * (y - mean_right) for x, y in zip(left, right)
    )
    sum_left = sum((x - mean_left) ** 2 for x in left)
    sum_right = sum((y - mean_right) ** 2 for y in right)
    denominator = math.sqrt(sum_left * sum_right)
    if denominator <= 0:
        return None
    return numerator / denominator


def spearman_pair(left: Sequence[Any], right: Sequence[Any]) -> dict[str, Any]:
    pairs = [
        (float(x), float(y))
        for x, y in zip(left, right)
        if finite_number(x) and finite_number(y)
    ]
    count = len(pairs)
    if count < 3:
        return {
            "complete_pair_count": count,
            "spearman_rho": None,
            "status": "insufficient_complete_pairs",
        }
    ranked_left = average_ranks([pair[0] for pair in pairs])
    ranked_right = average_ranks([pair[1] for pair in pairs])
    rho = pearson_correlation(ranked_left, ranked_right)
    return {
        "complete_pair_count": count,
        "spearman_rho": round(rho, 3) if rho is not None else None,
        "status": (
            "computed"
            if rho is not None
            else "constant_feature_or_zero_rank_variance"
        ),
    }


def build_report(input_path: Path = DEFAULT_INPUT) -> dict[str, Any]:
    payload = json.loads(input_path.read_text(encoding="utf-8"))
    targets = payload.get("targets")
    if not isinstance(targets, dict):
        raise ValueError("Global discovery input is missing its targets mapping")

    target_reports: dict[str, Any] = {}
    for target in ("moon", "mars"):
        rows = (targets.get(target) or {}).get("candidate_windows")
        if not isinstance(rows, list) or not rows:
            raise ValueError(f"Global discovery input has no {target} candidate_windows")
        if len(rows) != 1200:
            raise ValueError(
                f"Expected 1,200 {target} shortlist windows, found {len(rows)}"
            )

        values: dict[str, list[Any]] = {feature: [] for feature in FEATURES}
        for row in rows:
            terrain = row.get("terrain") or {}
            for feature in FEATURES:
                values[feature].append(terrain.get(feature))

        feature_coverage: dict[str, Any] = {}
        constant_features: list[dict[str, Any]] = []
        for feature, series in values.items():
            valid = [float(value) for value in series if finite_number(value)]
            unique = sorted(set(valid))
            entry = {
                "valid_count": len(valid),
                "missing_or_nonfinite_count": len(series) - len(valid),
                "unique_value_count": len(unique),
                "constant_in_shortlist": len(unique) == 1,
            }
            if len(unique) == 1:
                entry["constant_value"] = round(unique[0], 6)
                constant_features.append(
                    {"feature": feature, "value": round(unique[0], 6)}
                )
            feature_coverage[feature] = entry

        pairs: list[dict[str, Any]] = []
        matrix: dict[str, dict[str, Any]] = {
            feature: {other: None for other in FEATURES} for feature in FEATURES
        }
        for left_index, left in enumerate(FEATURES):
            matrix[left][left] = (
                1.0 if feature_coverage[left]["unique_value_count"] > 1 else None
            )
            for right in FEATURES[left_index + 1 :]:
                stats = spearman_pair(values[left], values[right])
                pairs.append(
                    {"feature_a": left, "feature_b": right, **stats}
                )
                matrix[left][right] = stats["spearman_rho"]
                matrix[right][left] = stats["spearman_rho"]

        computed_pairs = [
            pair for pair in pairs if pair["spearman_rho"] is not None
        ]
        largest_pairs = sorted(
            computed_pairs,
            key=lambda pair: abs(pair["spearman_rho"]),
            reverse=True,
        )[:8]
        high_pairs = [
            pair
            for pair in computed_pairs
            if abs(pair["spearman_rho"]) >= HIGH_DEPENDENCE_REVIEW_THRESHOLD
        ]
        target_reports[target] = {
            "shortlist_window_count": len(rows),
            "feature_coverage": feature_coverage,
            "constant_features": constant_features,
            "pair_count": len(pairs),
            "computed_pair_count": len(computed_pairs),
            "matrix_spearman_rho": matrix,
            "largest_absolute_pairs": largest_pairs,
            "pairs_at_or_above_review_threshold": high_pairs,
            "review_threshold_absolute_spearman_rho": (
                HIGH_DEPENDENCE_REVIEW_THRESHOLD
            ),
            "maximum_absolute_spearman_rho": (
                max(abs(pair["spearman_rho"]) for pair in computed_pairs)
                if computed_pairs
                else None
            ),
        }

    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X",
        "status": "descriptive_shortlist_feature_dependency_audit",
        "input_path": input_path.relative_to(ROOT).as_posix(),
        "method": {
            "statistic": "Pairwise-complete Spearman rank correlation with average ranks for ties.",
            "features": list(FEATURES),
            "sample": (
                "The 1,200 retained Moon and 1,200 retained Mars terrain "
                "shortlist windows, not all 5,852,396 globally evaluated windows."
            ),
            "selection_bias": (
                "The shortlists were selected by the existing candidate-ranking "
                "pipeline. Conditioning on selection can alter feature relationships; "
                "results must not be generalized to the full global scan."
            ),
            "threshold": (
                "Absolute rho >= 0.70 is used only to flag pairs for manual "
                "redundancy review; it is not a significance threshold or a validated "
                "decision boundary."
            ),
            "inference": (
                "No p-values or confidence intervals are reported because spatial "
                "dependence and shortlist selection violate a simple "
                "independent-observation interpretation."
            ),
            "usage": (
                "Diagnostic only. It does not modify candidate scores, feature "
                "weights, labels or rankings. A full-population and independent "
                "spatial-holdout audit is still needed before any scoring-model change."
            ),
        },
        "targets": target_reports,
        "interpretation_limits": [
            "This audit covers only the retained 1,200-window shortlists per target; it is not a global 5.85-million-window feature-dependence estimate.",
            "Candidate windows may be spatially dependent and the shortlist is conditioned on prior selection/ranking.",
            "A constant feature in a target shortlist has no within-shortlist ranking information and should not be counted as independent evidence for that target.",
            "Pairwise Spearman correlation detects monotonic association, not all nonlinear dependence or causal relationships.",
            "No analogue labels, expert decisions, field observations, accuracy, AUC or independent validation are created.",
            "No Mahalanobis transform or score reweighting is applied on the basis of this diagnostic.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    input_path = args.input.expanduser().resolve()
    output_path = args.output.expanduser().resolve()
    report = build_report(input_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "status": report["status"],
                "targets": {
                    key: {
                        "shortlist_window_count": value["shortlist_window_count"],
                        "maximum_absolute_spearman_rho": value[
                            "maximum_absolute_spearman_rho"
                        ],
                        "constant_features": value["constant_features"],
                        "pairs_at_or_above_review_threshold": len(
                            value["pairs_at_or_above_review_threshold"]
                        ),
                    }
                    for key, value in report["targets"].items()
                },
                "output": output_path.relative_to(ROOT).as_posix(),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
