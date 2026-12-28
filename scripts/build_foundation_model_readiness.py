#!/usr/bin/env python3
"""Build a fail-closed inventory of Prithvi input and evaluation readiness."""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MODEL_REGISTRY = ROOT / "data/ai/foundation_model_registry.json"
SOURCE_REGISTRY = ROOT / "data/source_registry.json"
IMAGERY_INDEX = ROOT / "data/pakistan/imagery/index.json"
LABELS = ROOT / "data/validation/independent_analog_labels.json"
OUTPUT = ROOT / "data/ai/foundation_model_readiness.json"
HLS_METADATA_INVENTORY = ROOT / "data/pakistan/hls_temporal_inventory.json"
HLS_CHIP_PILOT_MANIFEST = ROOT / "data/pakistan/hls_candidate_chip_manifest.json"
HLS_SPECTRAL_SUMMARY = ROOT / "data/pakistan/hls_candidate_chip_spectral_summary.json"


def load_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Required source is missing: {path.relative_to(ROOT)}")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object: {path.relative_to(ROOT)}")
    return value


def git_blob_sha1(path: Path) -> str:
    relative = path.relative_to(ROOT).as_posix()
    # Hash the file as it exists in the current checkout, not the previous
    # HEAD blob. Data-publication workflows update source_registry.json before
    # committing it; rev-parse HEAD:path would therefore publish a stale
    # fingerprint whenever the registry and readiness report are regenerated
    # in the same job.
    return subprocess.run(
        ["git", "hash-object", "--", relative],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def repository_paths() -> set[str]:
    result: set[str] = set()
    for path in ROOT.rglob("*"):
        if path.is_file() and ".git" not in path.parts and "__pycache__" not in path.parts:
            result.add(path.relative_to(ROOT).as_posix())
    return result


def build_readiness(
    model_registry: dict[str, Any],
    source_registry: dict[str, Any],
    imagery_index: dict[str, Any],
    labels: dict[str, Any],
    paths: set[str],
) -> dict[str, Any]:
    sites = imagery_index.get("sites", {})
    if not isinstance(sites, dict) or not sites:
        raise ValueError("Sentinel-2 site inventory is missing or empty")

    merra = next((s for s in source_registry.get("sources", []) if s.get("id") == "nasa_cmr_modis_merra"), None)
    if merra is None:
        raise ValueError("NASA MERRA-2 source record is missing")
    hls_inventory = load_json(HLS_METADATA_INVENTORY) if HLS_METADATA_INVENTORY.is_file() else {}
    hls_chip_pilot = load_json(HLS_CHIP_PILOT_MANIFEST) if HLS_CHIP_PILOT_MANIFEST.is_file() else {}
    hls_spectral_summary = load_json(HLS_SPECTRAL_SUMMARY) if HLS_SPECTRAL_SUMMARY.is_file() else {}
    label_rows = labels.get("labels", [])
    if isinstance(label_rows, dict):
        label_count = int(label_rows.get("count", 0))
    elif isinstance(label_rows, list):
        label_count = len(label_rows)
    else:
        raise ValueError("Independent analog label section has an unsupported schema")

    hls_manifest = "data/hls/chips/manifest.json"
    hls_paths = sorted(p for p in paths if p.startswith("data/hls/"))
    merra_tensor_paths = sorted(p for p in paths if p.startswith("data/merra2/") or p.startswith("data/wxc/"))
    model_files = sorted(p for p in paths if p.startswith("models/prithvi/") or p.startswith("data/ai/model_artifacts/"))
    runner_paths = sorted(
        p for p in paths
        if any(token in p.lower() for token in ("prithvi_runner", "prithvi_inference", "foundation_model_runner"))
    )

    scene_records = []
    for site_id, site in sorted(sites.items()):
        scene = site.get("scene", {})
        processing = site.get("processing", {})
        scene_records.append({
            "site_id": site_id,
            "provider": scene.get("provider"),
            "collection": scene.get("collection"),
            "item_id": scene.get("item_id"),
            "acquired_at_utc": scene.get("datetime"),
            "analysis_grid_m": processing.get("analysis_grid_m"),
            "valid_pixel_count": processing.get("valid_pixel_count"),
            "masked_pixel_percent": processing.get("masked_pixel_percent"),
            "snow_ice_scl_class_11_percent_of_all_pixels": processing.get("snow_ice_scl_class_11_percent_of_all_pixels"),
            "representation": "single-scene derived Sentinel-2 L2A index profile",
        })

    model_families = model_registry.get("families", [])
    eo_family = next((x for x in model_families if x.get("family_id") == "prithvi_eo_2"), {})
    wx_family = next((x for x in model_families if x.get("family_id") == "prithvi_wxc_1"), {})
    eo_models = eo_family.get("models", [])
    wx_models = wx_family.get("models", [])

    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X Foundation Model Readiness",
        "generated_by": "scripts/build_foundation_model_readiness.py",
        "status": "model_catalogue_ready_input_and_evaluation_gates_block_inference",
        "source_fingerprints": {
            "model_registry_git_blob_sha1": git_blob_sha1(MODEL_REGISTRY),
            "source_registry_git_blob_sha1": git_blob_sha1(SOURCE_REGISTRY),
            "sentinel2_inventory_git_blob_sha1": git_blob_sha1(IMAGERY_INDEX),
            "independent_label_inventory_git_blob_sha1": git_blob_sha1(LABELS),
        },
        "earth_observation_inventory": {
            "provider": imagery_index.get("provider"),
            "site_count": len(scene_records),
            "sites": scene_records,
            "hls_candidate_chip_pilot": {
                "path": HLS_CHIP_PILOT_MANIFEST.relative_to(ROOT).as_posix(),
                "present": bool(hls_chip_pilot),
                "status": hls_chip_pilot.get("status"),
                "chip_count": hls_chip_pilot.get("processing", {}).get("chip_count", 0),
                "unique_scene_ids": hls_chip_pilot.get("processing", {}).get("unique_scene_ids", 0),
                "chip_shape": hls_chip_pilot.get("processing", {}).get("chip_shape"),
                "band_names": hls_chip_pilot.get("processing", {}).get("band_names", []),
                "processed_reflectance_pixels": hls_chip_pilot.get("processing", {}).get("processed_reflectance_pixels", 0),
                "processed_fmask_pixels": hls_chip_pilot.get("processing", {}).get("processed_fmask_pixels", 0),
                "fmask_decoded": hls_chip_pilot.get("processing", {}).get("fmask_decoded", False),
                "jepa_or_prithvi_inference_runs": hls_chip_pilot.get("processing", {}).get("jepa_or_prithvi_inference_runs", 0),
                "interpretation": "Separate bounded pixel-processing pilot; not a validated seasonal time series, field observation, task-specific expert label or model-performance result."
            },
            "hls_spectral_index_pilot": {
                "path": HLS_SPECTRAL_SUMMARY.relative_to(ROOT).as_posix(),
                "present": bool(hls_spectral_summary),
                "status": hls_spectral_summary.get("status"),
                "chip_count": hls_spectral_summary.get("summary", {}).get("chip_count", 0),
                "unique_scene_ids": hls_spectral_summary.get("summary", {}).get("unique_scene_ids", 0),
                "indices": ["NDVI", "NDWI", "NDSI", "BSI"] if hls_spectral_summary else [],
                "chips_with_at_least_one_index_eligible": hls_spectral_summary.get("summary", {}).get("chips_with_at_least_one_index_eligible", 0),
                "interpretation": "Per-scene descriptive indices with high-aerosol exclusion and minimum valid-pixel reporting gate; not a classifier, mineral map, field validation or analogue verdict."
            },
            "hls_temporal_metadata_inventory": {
                "path": HLS_METADATA_INVENTORY.relative_to(ROOT).as_posix(),
                "present": bool(hls_inventory),
                "evidence_state": hls_inventory.get("evidence_state"),
                "site_count": hls_inventory.get("scope", {}).get("site_count", 0),
                "scene_records_across_site_searches": hls_inventory.get("scope", {}).get("total_scene_records_across_site_searches", 0),
                "unique_scene_ids_across_sites": hls_inventory.get("scope", {}).get("unique_scene_ids_across_sites", 0),
                "reflectance_pixels_downloaded": hls_inventory.get("scope", {}).get("reflectance_pixels_downloaded", 0),
                "qa_pixels_decoded": hls_inventory.get("scope", {}).get("qa_pixels_decoded", 0),
                "metadata_only_seasonal_candidate_frames": hls_inventory.get("scope", {}).get("metadata_only_seasonal_candidate_frames", 0),
                "sites_with_four_season_metadata_candidates": hls_inventory.get("scope", {}).get("sites_with_four_season_metadata_candidates", 0),
                "sites_with_four_low_scene_cloud_candidates": hls_inventory.get("scope", {}).get("sites_with_four_low_scene_cloud_candidates", 0),
                "seasonal_candidate_frame_slots": hls_inventory.get("scope", {}).get("seasonal_candidate_frames", 0),
                "seasonal_candidate_unique_scene_ids": hls_inventory.get("scope", {}).get("seasonal_candidate_unique_scene_ids", 0),
                "seasonal_candidate_duplicate_site_slots": hls_inventory.get("scope", {}).get("seasonal_candidate_duplicate_site_slots", 0),
                "site_pairs_with_shared_candidate_scenes": hls_inventory.get("scope", {}).get("site_pairs_with_shared_candidate_scenes", 0),
                "seasonal_candidate_overlap": hls_inventory.get("seasonal_candidate_overlap", {}),

                "interpretation": "Acquisition metadata only; not HLS chips, six-band raster inputs or a Prithvi-ready time series."
            },
            "hls_four_frame_chip_manifest": {
                "path": hls_manifest,
                "present": hls_manifest in paths,
                "hls_related_repository_paths": hls_paths,
                "interpretation": "Current Pakistan profiles are single-scene Sentinel-2 L2A summaries, not HLS V2 four-date, six-band raster inputs.",
            },
        },
        "prithvi_eo": {
            "family": eo_family.get("name"),
            "training_source": eo_family.get("training_source"),
            "common_input_contract": eo_family.get("common_input_contract"),
            "model_candidates": eo_models,
            "current_input_compatible": False,
            "task_specific_expert_label_count": label_count,
            "spatial_temporal_holdout_manifest_present": False,
            "model_artifact_paths": model_files,
            "checkpoint_downloaded": bool(model_files),
            "runner_paths": runner_paths,
            "inference_runner_present": bool(runner_paths),
            "inference_run": False,
            "fine_tuning_run": False,
            "quantitative_performance_claimed": False,
        },
        "prithvi_wxc": {
            "family": wx_family.get("name"),
            "training_source": wx_family.get("training_source"),
            "training_source_variable_count": wx_family.get("training_source_variable_count"),
            "model_candidates": wx_models,
            "merra2_source_state": merra.get("state"),
            "processed_merra2_tensor_paths": merra_tensor_paths,
            "processed_merra2_tensor_inputs_present": bool(merra_tensor_paths),
            "checkpoint_downloaded": False,
            "inference_run": False,
        },
        "readiness_gates": {
            "four_date_hls_stacks_present": bool(hls_paths),
            "six_band_reflectance_and_mask_contract_verified": False,
            "task_specific_expert_labels_present": label_count > 0,
            "geographic_temporal_holdout_manifest_present": False,
            "classical_baseline_metrics_present": False,
            "model_revision_and_license_recorded": True,
            "model_checkpoint_sha256_recorded": False,
            "pinned_local_gpu_runner_present": bool(runner_paths),
            "independent_model_review_received": False,
            "ready_for_substantive_fine_tuning": False,
        },
        "recommended_sequence": [
            "Create a provenance manifest of four chronological HLS V2 observations per approved Earth AOI on one consistent 30 m grid.",
            "Implement and test reflectance scaling, six-band ordering, cloud/shadow/snow QA, CRS, geolocation and timestamp metadata.",
            "Use the tiny-TL checkpoint only for a separately pinned model-loading/input-pipeline smoke test; do not report task accuracy from this smoke test.",
            "Create independent expert-reviewed, task-specific Earth labels and geographic/temporal holdouts.",
            "Compare transparent spectral-index rules and a classical baseline before testing the 100M-TL backbone.",
            "Report per-class precision/recall, F1, IoU where applicable, calibration and out-of-distribution errors.",
            "Treat WxC as a separate Earth-only MERRA-2 experiment; NASA POWER monthly summaries are not a substitute for its tensor inputs.",
        ],
        "hard_boundaries": [
            "No Moon/Mars classifier is present in the Prithvi registry.",
            "A model catalogue result is not a checkpoint download, inference, fine-tuning or performance result.",
            "No simulated prediction may be presented as a real model output.",
            "Do not infer mineralogy, brine, subsurface ice or planetary equivalence from a Prithvi Earth model.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail when the committed readiness report is stale.")
    args = parser.parse_args()
    report = build_readiness(
        load_json(MODEL_REGISTRY),
        load_json(SOURCE_REGISTRY),
        load_json(IMAGERY_INDEX),
        load_json(LABELS),
        repository_paths(),
    )
    payload = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != payload:
            raise SystemExit("Foundation model readiness is stale; run python scripts/build_foundation_model_readiness.py")
        print(json.dumps({"status": report["status"], "readiness_gates": report["readiness_gates"]}, indent=2))
        return 0
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(payload, encoding="utf-8")
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": report["status"],
        "eo_sites": report["earth_observation_inventory"]["site_count"],
        "hls_paths": len(report["earth_observation_inventory"]["hls_four_frame_chip_manifest"]["hls_related_repository_paths"]),
        "merra2_paths": len(report["prithvi_wxc"]["processed_merra2_tensor_paths"]),
        "readiness_gates": report["readiness_gates"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
