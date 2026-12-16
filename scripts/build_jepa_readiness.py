#!/usr/bin/env python3
"""Build a fail-closed inventory of JEPA data/model/quantum readiness."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SOURCE_REGISTRY = ROOT / "data/source_registry.json"
IMAGERY_INDEX = ROOT / "data/pakistan/imagery/index.json"
FEATURE_PACK = ROOT / "data/geoai/feature_pack.json"
RESEARCH_REGISTRY = ROOT / "data/ai/jepa_research_registry.json"
LABELS = ROOT / "data/validation/independent_analog_labels.json"
OUTPUT = ROOT / "data/ai/jepa_readiness.json"


def read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Required input is missing: {path.relative_to(ROOT)}")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object: {path.relative_to(ROOT)}")
    return value


def label_count(payload: dict[str, Any]) -> int:
    labels = payload.get("labels", [])
    if isinstance(labels, list):
        return len(labels)
    if isinstance(labels, dict):
        return int(labels.get("count", 0))
    raise ValueError("Unsupported independent-label inventory schema")


def build_report() -> dict[str, Any]:
    source_registry = read_json(SOURCE_REGISTRY)
    imagery = read_json(IMAGERY_INDEX)
    feature_pack = read_json(FEATURE_PACK)
    research = read_json(RESEARCH_REGISTRY)
    labels = read_json(LABELS)

    sources = source_registry.get("sources", [])
    s1_sources = [
        item for item in sources
        if "sentinel1" in str(item.get("id", "")).lower()
        or "sentinel-1" in str(item.get("name", "")).lower()
        or "sar" in str(item.get("name", "")).lower()
    ]
    s2_sources = [item for item in sources if "sentinel2" in str(item.get("id", "")).lower()]
    dem_sources = [
        item for item in sources
        if "copernicus_glo30" in str(item.get("id", "")) or "copernicus_glo90" in str(item.get("id", ""))
    ]
    sites = feature_pack.get("sites", [])
    if not isinstance(sites, list) or not sites:
        raise ValueError("GeoAI feature pack has no site profiles")
    image_sites = imagery.get("sites", {})
    hls_paths = sorted(
        path.relative_to(ROOT).as_posix()
        for path in ROOT.glob("data/hls/**/*") if path.is_file()
    )
    s1_paths = sorted(
        path.relative_to(ROOT).as_posix()
        for path in ROOT.glob("data/sentinel1/**/*") if path.is_file()
    )
    pair_manifest = ROOT / "data/jepa/paired_observation_manifest.json"
    temporal_manifest = ROOT / "data/jepa/temporal_observation_manifest.json"
    checkpoint_paths = sorted(
        str(path.relative_to(ROOT).as_posix())
        for folder in (ROOT / "models/jepa", ROOT / "data/ai/model_artifacts/jepa")
        if folder.exists()
        for path in folder.rglob("*") if path.is_file()
    )
    raw_label_count = label_count(labels)
    s2_single_scene_count = sum(
        1 for site in sites
        if site.get("scene", {}).get("item_id") and site.get("scene", {}).get("acquired_at_utc")
    )
    existing_sites = [
        {
            "site_id": item.get("site_id"),
            "scene_id": item.get("scene", {}).get("item_id"),
            "acquired_at_utc": item.get("scene", {}).get("acquired_at_utc"),
            "representation": "Single-scene Sentinel-2 L2A percentile features only",
            "label_status": item.get("label_status")
        }
        for item in sites
    ]

    paired = pair_manifest.is_file()
    temporal = temporal_manifest.is_file()
    has_quantum_bridge = (ROOT / "quantum/jepa_observation_bridge.py").is_file()
    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X JEPA Space-Observation Readiness",
        "generated_by": "scripts/build_jepa_readiness.py",
        "status": "research_design_ready_data_model_and_prediction_gates_block_inference",
        "recommended_use_case": {
            "name": "Uncertainty-aware cross-modal / temporal Earth-observation retrieval and next-observation planning",
            "primary_modalities": ["Sentinel-1 SAR", "Sentinel-2 optical multispectral"],
            "optional_context": ["Copernicus DEM terrain descriptors", "acquisition geometry and QA metadata"],
            "target_scope": "Earth-observation and Earth-side experiment planning only; no Moon/Mars classifier.",
            "downstream_planner": "Use calibrated expected information gain as an optional QUBO reward; exact enumeration and hard-constrained MILP remain mandatory matched baselines before QAOA."
        },
        "current_inventory": {
            "sentinel2_registry_records": len(s2_sources),
            "sentinel1_or_sar_registry_records": len(s1_sources),
            "dem_registry_records": len(dem_sources),
            "existing_single_scene_sentinel2_profiles": s2_single_scene_count,
            "existing_site_profiles": existing_sites,
            "sentinel1_repository_files": s1_paths,
            "hls_related_repository_files": hls_paths,
            "paired_observation_manifest": {"path": "data/jepa/paired_observation_manifest.json", "present": paired},
            "temporal_observation_manifest": {"path": "data/jepa/temporal_observation_manifest.json", "present": temporal},
            "model_checkpoint_paths": checkpoint_paths,
            "independent_analog_label_count": raw_label_count,
            "imagery_index_site_count": len(image_sites) if isinstance(image_sites, dict) else 0,
            "research_paper_count": len(research.get("papers", []))
        },
        "readiness_gates": {
            "paired_sar_optical_raw_chips_present": bool(s1_paths) and paired,
            "four_date_temporal_stack_manifest_present": bool(hls_paths) and temporal,
            "common_crs_grid_and_coregistration_qa_passed": False,
            "per_modality_mask_and_radiometric_contract_passed": False,
            "rights_review_for_training_manifest_passed": False,
            "pinned_jepa_model_revision_and_weights_sha256_present": bool(checkpoint_paths),
            "jepa_training_completed": False,
            "jepa_inference_completed": False,
            "geographic_holdout_report_passed": False,
            "temporal_holdout_report_passed": False,
            "predictive_uncertainty_calibration_passed": False,
            "out_of_distribution_review_passed": False,
            "independent_model_review_approved": False,
            "task_specific_expert_labels_for_downstream_tasks_present": raw_label_count > 0,
            "ready_to_publish_jepa_predictions": False
        },
        "quantum_integration": {
            "jepa_to_qubo_bridge_implemented": has_quantum_bridge,
            "qaoa_observation_selection_enabled": False,
            "validated_prediction_bundle_present": False,
            "required_prediction_fields": [
                "candidate_id", "expected_information_gain_nats", "predictive_uncertainty_nats",
                "uncertainty_interval_nats", "ood_status", "source_observation_ids"
            ],
            "required_approval_gates": [
                "model and input manifest SHA-256 provenance",
                "passed spatial and temporal holdouts",
                "passed uncertainty calibration and OOD review",
                "independent model review approved",
                "every QUBO candidate has exactly one in-domain prediction"
            ],
            "current_state": "Bridge accepts only independently reviewed, calibrated, in-domain model predictions. No such bundle currently exists; therefore no JEPA-derived coefficient is active in the Pakistan QUBO example."
        },
        "research_registry": research.get("papers", []),
        "hard_boundaries": [
            "The current four Pakistan Sentinel-2 profiles are single-scene percentile summaries, not raw raster chips or temporal sequences.",
            "Four different site scenes do not constitute a four-frame time series for one location.",
            "No Sentinel-1/Sentinel-2 paired chip inventory is registered or present in the repository.",
            "No JEPA checkpoint, inference runner, embeddings, predictive uncertainty or expected-information-gain outputs exist.",
            "A retrieval embedding is not an analog score, mineral map, brine/ice detection, or planetary truth label.",
            "The QUBO bridge does not train JEPA. QAOA optimizes only the finite, externally validated objective supplied to it.",
            "HQ-JEPA and Quantum-JEPA remain separate research hypotheses and must be compared to matched classical baselines."
        ],
        "recommended_sequence": [
            "Create co-registered Sentinel-1 / Sentinel-2 pairs over the four AOIs with source, radiometry, QA, CRS, overlap, timing, license and SHA-256 provenance.",
            "Add four-or-more chronological observations per AOI; retain real time gaps and do not duplicate or synthesize missing scenes.",
            "Benchmark X-JEPA / CR-JEPA / RS-JEPA retrieval against matched non-JEPA remote-sensing baselines.",
            "Add a probabilistic uncertainty head and calibrate it on held-out regions and dates; report OOD slices.",
            "Estimate target-specific expected information gain for proposed next acquisitions and evaluate realised uncertainty reduction.",
            "Only then create an independently reviewed prediction bundle and pass it to the fail-closed QUBO bridge.",
            "Compare exact enumeration and hard-constrained MILP before local QAOA; consider HQ-JEPA / Quantum-JEPA QPU experiments as separate later ablations."
        ],
        "interpretation": "This report is a readiness inventory. It does not claim training, inference, retrieval performance, calibrated uncertainty, independent validation, quantum advantage or planetary transfer."
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    payload = json.dumps(build_report(), ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != payload:
            raise SystemExit("JEPA readiness report is stale; run python scripts/build_jepa_readiness.py")
        print("JEPA readiness report is current.")
        return 0
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(payload, encoding="utf-8")
    print(json.dumps({"status": json.loads(payload)["status"], "output": str(OUTPUT.relative_to(ROOT))}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
