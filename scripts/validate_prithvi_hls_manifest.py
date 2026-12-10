#!/usr/bin/env python3
"""Validate a Prithvi EO-2.0 HLS chip manifest without downloading model weights."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "data" / "geoai" / "prithvi_hls_stack_manifest.template.json"
BAND_ORDER = ("B02", "B03", "B04", "B05", "B06", "B07")
ALLOWED_COLLECTIONS = {"HLSL30", "HLSS30"}


def valid_utc(value: Any) -> bool:
    if not isinstance(value, str) or not value.endswith("Z"):
        return False
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() == timezone.utc.utcoffset(parsed)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_asset(asset: Any, root: Path, verify_files: bool, label: str, errors: list[str]) -> None:
    if not isinstance(asset, dict):
        errors.append(f"{label} must be an object")
        return
    path_value = asset.get("path")
    digest = asset.get("sha256")
    if not isinstance(path_value, str) or not path_value.strip():
        errors.append(f"{label}.path is required")
        return
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        errors.append(f"{label}.sha256 must be a lowercase 64-character SHA-256")
        return
    candidate = (root / path_value).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        errors.append(f"{label}.path must remain inside the repository")
        return
    if verify_files:
        if not candidate.is_file():
            errors.append(f"{label}.path does not exist: {path_value}")
        elif sha256_file(candidate) != digest:
            errors.append(f"{label}.sha256 does not match the local file: {path_value}")


def validate_manifest(payload: dict[str, Any], root: Path = ROOT, verify_files: bool = False) -> dict[str, Any]:
    errors: list[str] = []
    contract = payload.get("input_contract")
    if not isinstance(contract, dict):
        contract = {}
        errors.append("input_contract must be an object")
    if int(contract.get("temporal_frames", 0) or 0) != 4:
        errors.append("input_contract.temporal_frames must equal four")
    if tuple(contract.get("band_order", [])) != BAND_ORDER:
        errors.append("input_contract.band_order must be exactly B02,B03,B04,B05,B06,B07 in that order")
    if tuple(contract.get("chip_size_px", [])) != (224, 224):
        errors.append("input_contract.chip_size_px must be [224,224]")
    if float(contract.get("nominal_pixel_size_m", 0) or 0) != 30:
        errors.append("input_contract.nominal_pixel_size_m must equal 30")
    if contract.get("source_collection") != "NASA Harmonized Landsat Sentinel-2 (HLS)":
        errors.append("source_collection must identify NASA HLS")
    if not isinstance(contract.get("reflectance_scaling"), str) or not contract["reflectance_scaling"].strip():
        errors.append("reflectance_scaling declaration is required")
    if not isinstance(contract.get("nodata_and_qa"), str) or not contract["nodata_and_qa"].strip():
        errors.append("nodata_and_qa declaration is required")

    samples = payload.get("samples", [])
    if not isinstance(samples, list):
        errors.append("samples must be an array")
        samples = []
    seen_ids: set[str] = set()
    for sample_index, sample in enumerate(samples):
        tag = f"samples[{sample_index}]"
        if not isinstance(sample, dict):
            errors.append(f"{tag} must be an object")
            continue
        sample_id = sample.get("sample_id")
        if not isinstance(sample_id, str) or not sample_id.strip():
            errors.append(f"{tag}.sample_id is required")
        elif sample_id in seen_ids:
            errors.append(f"{tag}.sample_id is duplicated")
        else:
            seen_ids.add(sample_id)

        collection = sample.get("collection")
        if collection not in ALLOWED_COLLECTIONS:
            errors.append(f"{tag}.collection must be HLSL30 or HLSS30")
        if sample.get("spatial_group") in (None, ""):
            errors.append(f"{tag}.spatial_group is required for leakage-safe evaluation")
        frames = sample.get("frames")
        if not isinstance(frames, list) or len(frames) != 4:
            errors.append(f"{tag}.frames must contain exactly four chronological frames")
            continue
        times: list[str] = []
        for frame_index, frame in enumerate(frames):
            frame_tag = f"{tag}.frames[{frame_index}]"
            if not isinstance(frame, dict):
                errors.append(f"{frame_tag} must be an object")
                continue
            acquired = frame.get("acquired_at_utc")
            if not valid_utc(acquired):
                errors.append(f"{frame_tag}.acquired_at_utc must be ISO-8601 UTC ending in Z")
            elif isinstance(acquired, str):
                times.append(acquired)
            if not isinstance(frame.get("product_id"), str) or not frame["product_id"].strip():
                errors.append(f"{frame_tag}.product_id is required")
            bands = frame.get("bands")
            if not isinstance(bands, list) or len(bands) != 6:
                errors.append(f"{frame_tag}.bands must contain exactly six ordered band assets")
                continue
            actual_bands = [x.get("band_id") if isinstance(x, dict) else None for x in bands]
            if tuple(actual_bands) != BAND_ORDER:
                errors.append(f"{frame_tag}.bands must follow B02,B03,B04,B05,B06,B07 order")
            for band_index, asset in enumerate(bands):
                asset_tag = f"{frame_tag}.bands[{band_index}]"
                validate_asset(asset, root, verify_files, asset_tag, errors)
                if isinstance(asset, dict):
                    if tuple(asset.get("shape_px", [])) != (224, 224):
                        errors.append(f"{asset_tag}.shape_px must be [224,224]")
                    if float(asset.get("pixel_size_m", 0) or 0) != 30:
                        errors.append(f"{asset_tag}.pixel_size_m must equal 30")
                    if asset.get("crs") in (None, ""):
                        errors.append(f"{asset_tag}.crs is required")
            qa_asset = frame.get("qa_asset")
            validate_asset(qa_asset, root, verify_files, f"{frame_tag}.qa_asset", errors)
            valid_fraction = frame.get("valid_pixel_fraction")
            if isinstance(valid_fraction, bool) or not isinstance(valid_fraction, (int, float)) or not 0 <= valid_fraction <= 1:
                errors.append(f"{frame_tag}.valid_pixel_fraction must be between zero and one")
        if len(times) == 4 and times != sorted(times):
            errors.append(f"{tag}.frames must be sorted chronologically by acquired_at_utc")
        if len(times) != 4 or len(set(times)) != 4:
            errors.append(f"{tag}.frames must have four distinct acquisition timestamps")

    labels = payload.get("label_sets", [])
    if not isinstance(labels, list):
        errors.append("label_sets must be an array")
    license_review = payload.get("license_review", {})
    rights_complete = isinstance(license_review, dict) and license_review.get("status") == "approved" and bool(license_review.get("decision_reference"))
    preprocess = payload.get("preprocessing", {})
    preprocess_ready = isinstance(preprocess, dict) and all(preprocess.get(k) for k in ("code_revision", "config_sha256", "normalization_reference", "temporal_alignment_method"))
    chip_contract_present = len(samples) > 0 and not errors
    labels_reviewed = any(isinstance(x, dict) and x.get("independent_review_status") == "independently_reviewed" for x in labels) if isinstance(labels, list) else False
    has_spatial_splits = any(isinstance(x, dict) and x.get("spatial_group") and x.get("split") in {"train", "validation", "test"} for x in samples)
    ready_inference = chip_contract_present and rights_complete and preprocess_ready
    ready_finetune = ready_inference and labels_reviewed and has_spatial_splits

    return {
        "status": "contract_passed" if not errors and samples else "awaiting_hls_chips" if not samples else "contract_failed",
        "valid": not errors,
        "sample_count": len(samples),
        "errors": errors,
        "readiness": {
            "approved_hls_chips_present": len(samples) > 0 and not errors,
            "license_review_complete": rights_complete,
            "preprocessing_pinned": preprocess_ready,
            "independent_labels_reviewed": labels_reviewed,
            "spatial_split_metadata_present": has_spatial_splits,
            "ready_for_inference": ready_inference,
            "ready_for_fine_tuning": ready_finetune,
        },
        "guardrails": [
            "The manifest validator does not download model weights or run inference.",
            "The existing Sentinel-2 percentile feature pack is not a valid substitute for four-frame six-band HLS tensors.",
            "Training requires independent labels and spatial/temporal holdout; the validator does not create them.",
            "A successful manifest check is input-contract validation, not model accuracy or scientific validation.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("data/geoai/prithvi_hls_stack_manifest.template.json"))
    parser.add_argument("--verify-files", action="store_true", help="Check each local asset exists and matches its SHA-256.")
    parser.add_argument("--require-ready", action="store_true", help="Exit non-zero unless at least one valid chip is present.")
    args = parser.parse_args()
    path = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest
    payload = json.loads(path.read_text(encoding="utf-8"))
    report = validate_manifest(payload, ROOT, args.verify_files)
    print(json.dumps(report, indent=2))
    if args.require_ready and not report["readiness"]["ready_for_inference"]:
        return 2
    return 1 if not report["valid"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
