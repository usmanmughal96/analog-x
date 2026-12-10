#!/usr/bin/env python3
"""Build a provenance-preserving GeoAI feature pack from existing Sentinel profiles."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "geoai" / "feature_pack.json"
SITES = (
    ("chagai_small_playas", "data/pakistan/imagery/chagai_small_playas_spectral_profile.json"),
    ("hamun_i_mashkel", "data/pakistan/imagery/hamun_i_mashkel_spectral_profile.json"),
    ("koh_i_sultan", "data/pakistan/imagery/koh_i_sultan_spectral_profile.json"),
    ("hispar_glacier", "data/pakistan/imagery/hispar_glacier_spectral_profile.json"),
)
QUANTILES = ("p02", "p25", "median", "p75", "p98")
METRICS = ("NDVI", "NDSI", "BSI", "SWIR1_SWIR2_ratio", "Red_Blue_ratio", "NDMI")


def git_blob_sha1(raw: bytes) -> str:
    header = f"blob {len(raw)}".encode("ascii") + bytes([0])
    return hashlib.sha1(header + raw).hexdigest()


def require_number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be numeric")
    if not float("-inf") < float(value) < float("inf"):
        raise ValueError(f"{label} must be finite")
    return float(value)


def build_pack() -> dict[str, Any]:
    sites: list[dict[str, Any]] = []
    for expected_id, relative in SITES:
        path = ROOT / relative
        raw = path.read_bytes()
        profile = json.loads(raw)
        site_id = profile.get("site", {}).get("id")
        if site_id != expected_id:
            raise ValueError(f"{relative}: site id {site_id!r} does not match {expected_id!r}")
        indices = profile.get("indices", {})
        features: dict[str, float] = {}
        for metric in METRICS:
            if metric not in indices:
                raise ValueError(f"{relative}: missing index {metric}")
            values = indices[metric]
            for quantile in QUANTILES:
                key = f"{metric}__{quantile}"
                features[key] = require_number(values.get(quantile), f"{relative}:{key}")

        processing = profile.get("processing", {})
        for key in (
            "analysis_grid_m",
            "rows",
            "columns",
            "masked_pixel_percent",
            "valid_pixel_count",
            "snow_ice_scl_class_11_percent_of_all_pixels",
            "ndsi_gt_0_4_percent_of_valid_pixels",
        ):
            if key not in processing:
                raise ValueError(f"{relative}: missing processing QA field {key}")
        sites.append({
            "site_id": site_id,
            "site_name": profile["site"]["name"],
            "site_role": profile["site"]["role"],
            "target_scope": ["Earth"],
            "scene": {
                "provider": profile["scene"]["provider"],
                "collection": profile["scene"]["collection"],
                "item_id": profile["scene"]["item_id"],
                "acquired_at_utc": profile["scene"]["datetime"],
                "platform": profile["scene"]["platform"],
                "mgrs_tile": profile["scene"]["mgrs_tile"],
                "cloud_cover_percent_catalogue": profile["scene"]["cloud_cover_percent"],
                "stac_item_url": profile["scene"]["stac_item_url"],
                "processing_baseline": profile["scene"]["processing_baseline"],
            },
            "spatial_support": {
                "analysis_grid_m": processing["analysis_grid_m"],
                "grid_crs": processing["grid_crs"],
                "rows": processing["rows"],
                "columns": processing["columns"],
                "valid_pixel_count": processing["valid_pixel_count"],
            },
            "quality_context": {
                "masked_pixel_percent": processing["masked_pixel_percent"],
                "snow_ice_scl_class_11_percent_of_all_pixels": processing["snow_ice_scl_class_11_percent_of_all_pixels"],
                "ndsi_gt_0_4_percent_of_valid_pixels": processing["ndsi_gt_0_4_percent_of_valid_pixels"],
                "mask_classes": processing["cloud_shadow_mask_scl_classes"],
            },
            "features": features,
            "source": {
                "path": relative,
                "url": f"https://github.com/usmanmughal96/analog-x/blob/main/{relative}",
                "git_blob_sha1": git_blob_sha1(raw),
                "source_generated_at_utc": profile.get("generated_at_utc"),
                "attribution": profile.get("attribution"),
            },
            "interpretation_note": profile.get("interpretation_note"),
            "label_status": "no_independent_expert_labels",
            "model_training_status": "not_training_ready",
            "model_inference_status": "not_run",
        })

    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X GeoAI feature pack",
        "generated_by": "scripts/build_geoai_feature_pack.py",
        "status": "reproducible_earth_observation_features_only_no_model_inference",
        "source_count": len(sites),
        "feature_definition": {
            "provider": "Copernicus Sentinel-2 L2A via Microsoft Planetary Computer",
            "analysis_grid_m": 20,
            "metrics": list(METRICS),
            "quantiles": list(QUANTILES),
            "semantics": "Scene-level spectral-index distribution summaries and QA context. These are screening descriptors, not calibrated abundances, mineral labels, glacier boundaries or independent observations.",
            "comparability": "Acquisition dates, platforms, processing baselines, footprints, masks and site environments differ. Do not compare these rows as if they were one controlled time-series experiment.",
        },
        "foundation_model_candidate": {
            "name": "Prithvi-EO-2.0-100M-TL",
            "publisher": "IBM / NASA / Jülich Supercomputing Centre",
            "repository": "https://github.com/NASA-IMPACT/Prithvi-EO-2.0",
            "model_card": "https://huggingface.co/ibm-nasa-geospatial/Prithvi-EO-2.0-100M-TL",
            "license_reported_by_model_card": "Apache-2.0 reported on tiny-TL and 100M-TL model cards; verify pinned revisions before download",
            "pretraining_input": "NASA HLS multi-temporal six-band inputs: Blue, Green, Red, Narrow NIR, SWIR, SWIR 2 at 30 m granularity.",
            "published_input_config": {"frames": 4, "bands_per_frame": 6, "image_size_px": [224, 224], "band_ids": ["B02", "B03", "B04", "B05", "B06", "B07"]},
            "inference_stack": ["torch", "torchvision", "timm", "einops", "TerraTorch"],
            "model_selection": {
                "pipeline_smoke_test_candidate": {
                    "id": "prithvi-eo-2.0-tiny-tl",
                    "model_card": "https://huggingface.co/ibm-nasa-geospatial/Prithvi-EO-2.0-tiny-TL",
                    "parameters": "5M",
                    "checkpoint_size_approx": "129 MB",
                    "role": "Input-pipeline compatibility smoke test only; not a task classifier."
                },
                "first_substantive_backbone_candidate": {
                    "id": "prithvi-eo-2.0-100m-tl",
                    "model_card": "https://huggingface.co/ibm-nasa-geospatial/Prithvi-EO-2.0-100M-TL",
                    "parameters": "100M",
                    "role": "Compare only after approved HLS stacks, independent task labels, geographic/temporal holdouts and classical baselines exist."
                }
            },
            "compatibility_status": "not_input_compatible_yet",
            "compatibility_reasons": [
                "The current pack contains scene-level index summaries, not six-band raster chips.",
                "The existing profiles use Sentinel-2 L2A and a 20 m common grid; they are not HLS 30 m input stacks.",
                "The current profiles are single-scene summaries rather than four-frame model-ready multi-temporal tensors.",
                "No independent training labels or expert-adjudicated image annotations are available.",
            ],
            "weights_downloaded": False,
            "inference_run": False,
            "fine_tuning_run": False,
            "quantitative_performance_claimed": False,
        },
        "training_readiness": {
            "approved_raster_chip_manifest_present": False,
            "six_band_hls_time_series_present": False,
            "rights_and_reuse_review_complete_for_training_set": False,
            "independent_expert_labels_present": False,
            "spatially_blocked_train_validation_test_split": False,
            "baseline_metrics_available": False,
            "ready_to_train": False,
        },
        "sites": sites,
        "limitations": [
            "No model weights were downloaded and no inference or training was performed.",
            "The feature pack preserves existing index summaries; it does not regenerate pixels or invent labels.",
            "The four site profiles are not a balanced or spatially independent training dataset.",
            "Sentinel-2 indices do not identify mineralogy, brine chemistry, subsurface ice or planetary equivalence.",
            "An Earth-observation model must not be described as a lunar or Martian classifier.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Check the committed feature pack for staleness.")
    args = parser.parse_args()
    payload = json.dumps(build_pack(), ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != payload:
            raise SystemExit("GeoAI feature pack is stale; run python scripts/build_geoai_feature_pack.py")
        print("GeoAI feature pack is current.")
        return 0
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(payload, encoding="utf-8")
    print(json.dumps({"output": str(OUTPUT.relative_to(ROOT)), "sources": len(SITES), "features_per_site": len(METRICS) * len(QUANTILES)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
