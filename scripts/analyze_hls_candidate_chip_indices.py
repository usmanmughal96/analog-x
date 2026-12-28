#!/usr/bin/env python3
"""Compute QA-screened descriptive spectral indices from the bounded HLS chip pilot.

This is a small, reproducible evidence product, not a land-cover classifier,
mineral mapper, field observation or planetary-analogue validation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "data/pakistan/hls_candidate_chip_manifest.json"
DEFAULT_NPZ = ROOT / "data/pakistan/hls_candidate_chip_sample.npz"
DEFAULT_OUTPUT = ROOT / "data/pakistan/hls_candidate_chip_spectral_summary.json"
DEFAULT_REGISTRY = ROOT / "data/source_registry.json"
DEFAULT_MIN_PIXELS = 4096
EPSILON = 1e-6


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def safe_normalized_difference(
    first: np.ndarray,
    second: np.ndarray,
    mask: np.ndarray,
    epsilon: float = EPSILON,
) -> tuple[np.ndarray, np.ndarray]:
    """Return (index, valid_mask) without dividing by zero or using masked pixels."""
    first = np.asarray(first, dtype=np.float32)
    second = np.asarray(second, dtype=np.float32)
    mask = np.asarray(mask, dtype=bool)
    if first.shape != second.shape or first.shape != mask.shape:
        raise ValueError("Index operands and mask must have identical shapes")
    denominator = first + second
    valid = mask & np.isfinite(first) & np.isfinite(second) & np.isfinite(denominator)
    valid &= np.abs(denominator) > epsilon
    values = np.full(first.shape, np.nan, dtype=np.float32)
    np.divide(first - second, denominator, out=values, where=valid)
    valid &= np.isfinite(values)
    values[~valid] = np.nan
    return values, valid


def summarize(values: np.ndarray, valid: np.ndarray, min_pixels: int) -> dict[str, Any]:
    values = np.asarray(values)
    valid = np.asarray(valid, dtype=bool) & np.isfinite(values)
    sample = values[valid]
    count = int(sample.size)
    eligible = count >= min_pixels
    return {
        "valid_pixel_count": count,
        "valid_pixel_percent_of_chip": round(100.0 * count / max(1, values.size), 2),
        "median": round(float(np.median(sample)), 6) if count else None,
        "q25": round(float(np.quantile(sample, 0.25)), 6) if count else None,
        "q75": round(float(np.quantile(sample, 0.75)), 6) if count else None,
        "minimum_pixels_for_descriptive_screen": min_pixels,
        "eligible_for_descriptive_screen": eligible,
        "status": (
            "descriptive_only_not_a_classification"
            if eligible
            else "insufficient_valid_pixels_do_not_interpret"
        ),
    }


def analyze_chip(
    reflectance: np.ndarray,
    clear_observation: np.ndarray,
    clear_land: np.ndarray,
    water: np.ndarray,
    snow_ice: np.ndarray,
    high_aerosol: np.ndarray,
    min_pixels: int = DEFAULT_MIN_PIXELS,
) -> dict[str, Any]:
    """Calculate indices in canonical [blue, green, red, nir, swir1, swir2] order."""
    reflectance = np.asarray(reflectance, dtype=np.float32)
    if reflectance.ndim != 3 or reflectance.shape[0] != 6:
        raise ValueError("Reflectance must have shape [6, height, width]")
    blue, green, red, nir, swir1, _swir2 = reflectance
    expected = reflectance.shape[1:]
    masks = [clear_observation, clear_land, water, snow_ice, high_aerosol]
    if any(np.asarray(mask).shape != expected for mask in masks):
        raise ValueError("All QA masks must match the reflectance spatial shape")

    clear_observation = np.asarray(clear_observation, dtype=bool)
    clear_land = np.asarray(clear_land, dtype=bool)
    water = np.asarray(water, dtype=bool)
    snow_ice = np.asarray(snow_ice, dtype=bool)
    high_aerosol = np.asarray(high_aerosol, dtype=bool)

    # High-aerosol observations are excluded from the primary descriptive indices.
    # Medium/low/climatology observations remain visible in the mask accounting.
    accepted_clear = clear_observation & ~high_aerosol
    accepted_land = clear_land & ~high_aerosol

    ndvi, ndvi_valid = safe_normalized_difference(nir, red, accepted_land)
    bsi, bsi_valid = safe_normalized_difference(
        swir1 + red, nir + blue, accepted_land
    )
    ndwi, ndwi_valid = safe_normalized_difference(green, nir, accepted_clear)
    ndsi, ndsi_valid = safe_normalized_difference(green, swir1, accepted_clear)

    ndwi_water, ndwi_water_valid = safe_normalized_difference(
        green, nir, accepted_clear & water
    )
    ndwi_nonwater, ndwi_nonwater_valid = safe_normalized_difference(
        green, nir, accepted_clear & ~water
    )
    ndsi_snow, ndsi_snow_valid = safe_normalized_difference(
        green, swir1, accepted_clear & snow_ice
    )
    ndsi_non_snow, ndsi_non_snow_valid = safe_normalized_difference(
        green, swir1, accepted_clear & ~snow_ice
    )

    total = int(np.prod(expected))
    return {
        "chip_pixel_count": total,
        "accepted_clear_after_high_aerosol_exclusion": int(accepted_clear.sum()),
        "accepted_land_after_high_aerosol_exclusion": int(accepted_land.sum()),
        "indices": {
            "NDVI": {
                "formula": "(NIR - Red) / (NIR + Red)",
                "mask": "clear land; excludes invalid, cloud, cloud-adjacency, cloud-shadow, snow/ice, water and high-aerosol pixels",
                **summarize(ndvi, ndvi_valid, min_pixels),
            },
            "BSI": {
                "formula": "((SWIR1 + Red) - (NIR + Blue)) / ((SWIR1 + Red) + (NIR + Blue))",
                "mask": "clear land; excludes invalid, cloud, cloud-adjacency, cloud-shadow, snow/ice, water and high-aerosol pixels",
                **summarize(bsi, bsi_valid, min_pixels),
            },
            "NDWI": {
                "formula": "(Green - NIR) / (Green + NIR)",
                "mask": "clear observations; excludes invalid, cloud, cloud-adjacency, cloud-shadow and high-aerosol pixels; water remains a separate QA class",
                **summarize(ndwi, ndwi_valid, min_pixels),
                "fmask_water_subset": summarize(ndwi_water, ndwi_water_valid, min_pixels),
                "fmask_nonwater_subset": summarize(ndwi_nonwater, ndwi_nonwater_valid, min_pixels),
            },
            "NDSI": {
                "formula": "(Green - SWIR1) / (Green + SWIR1)",
                "mask": "clear observations; excludes invalid, cloud, cloud-adjacency, cloud-shadow and high-aerosol pixels; snow/ice remains a separate QA class",
                **summarize(ndsi, ndsi_valid, min_pixels),
                "fmask_snow_ice_subset": summarize(ndsi_snow, ndsi_snow_valid, min_pixels),
                "fmask_non_snow_subset": summarize(ndsi_non_snow, ndsi_non_snow_valid, min_pixels),
            },
        },
    }


def update_registry(registry_path: Path, report: dict[str, Any]) -> None:
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    sources = registry.get("sources")
    if not isinstance(sources, list):
        raise ValueError("Source registry has no sources array")
    source_id = "analogx_hls_v2_quality_screened_spectral_index_pilot"
    source = next((row for row in sources if row.get("id") == source_id), None)
    if source is None:
        source = {
            "id": source_id,
            "name": "ANALOG-X quality-screened descriptive HLS spectral-index pilot",
            "provider": "NASA LP DAAC HLS v2.0 via Microsoft Planetary Computer Azure COG mirror",
            "state": "partially_processed",
            "data_type": "Per-chip descriptive NDVI, NDWI, NDSI and BSI summaries from QA-screened HLS reflectance arrays",
            "resolution": "30 m pixels; 128x128 chips; 3.84 km chip support",
            "coverage": "Four Pakistan reference-coordinate windows; 16 HLS seasonal scene chips",
            "artifacts": [],
            "url": "https://hls.gsfc.nasa.gov/data-access-and-tools/",
            "limitations": [],
        }
        sources.append(source)
    source["state"] = "partially_processed"
    source["last_retrieved_utc"] = report["generated_at_utc"]
    source["chip_count"] = report["summary"]["chip_count"]
    source["indices"] = ["NDVI", "NDWI", "NDSI", "BSI"]
    source["quality_rule"] = "High-aerosol Fmask pixels excluded from primary indices; low sample counts are explicitly withheld from descriptive screening."
    source["artifacts"] = sorted(set(source.get("artifacts", [])) | {
        "scripts/analyze_hls_candidate_chip_indices.py",
        "tests/test_hls_candidate_chip_indices.py",
        ".github/workflows/hls-candidate-chip-pilot.yml",
        "data/pakistan/hls_candidate_chip_manifest.json",
        "data/pakistan/hls_candidate_chip_sample.npz",
        "data/pakistan/hls_candidate_chip_spectral_summary.json",
        "docs/HLS_TEMPORAL_INVENTORY.md",
    })
    source["limitations"] = [
        "Only 16 bounded 128x128 chips from one season-year are represented; this is not a representative multi-year time series.",
        "Chips are centred on representative reference coordinates, not surveyed field boundaries or instrument footprints.",
        "Five scene substitutions are logged same-site/tile/collection/season mirror-availability fallbacks; selected acquisition dates are not necessarily identical to the original CMR request.",
        "High-aerosol Fmask pixels are excluded from primary indices; remaining medium/low aerosol and atmospheric-correction uncertainty remain.",
        "Indices are descriptive surface-reflectance proxies, not mineralogy, soil chemistry, moisture ground truth, snow-depth estimates or analogue classifications.",
        "No JEPA/Prithvi inference, task-specific labels, field measurements, expert decisions or analogue-accuracy claims are produced.",
        "The 25% chip-pixel screen is a conservative reporting gate for this pilot, not a validated scientific threshold.",
    ]
    registry_path.write_text(
        json.dumps(registry, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def run(
    manifest_path: Path = DEFAULT_MANIFEST,
    npz_path: Path = DEFAULT_NPZ,
    output_path: Path = DEFAULT_OUTPUT,
    registry_path: Path = DEFAULT_REGISTRY,
    min_pixels: int = DEFAULT_MIN_PIXELS,
) -> dict[str, Any]:
    for path in (manifest_path, npz_path, registry_path):
        if not path.is_file():
            raise FileNotFoundError(f"Required HLS pilot input is missing: {path}")
    if min_pixels < 1:
        raise ValueError("min_pixels must be positive")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("status") != "partially_processed":
        raise ValueError("HLS chip manifest is not in partially_processed state")
    if manifest.get("processing", {}).get("chip_count") != 16:
        raise ValueError("Expected exactly 16 bounded HLS chips in the pilot")
    if manifest.get("processing", {}).get("unique_scene_ids") != 16:
        raise ValueError("Expected 16 unique HLS scene IDs")
    expected_sha = manifest.get("output", {}).get("npz_sha256")
    actual_sha = sha256_file(npz_path)
    if not expected_sha or actual_sha != expected_sha:
        raise ValueError("NPZ SHA-256 does not match the HLS chip manifest")

    rows: list[dict[str, Any]] = []
    with np.load(npz_path, allow_pickle=False) as archive:
        for chip in manifest.get("chips", []):
            prefix = chip.get("chip_key_prefix")
            if not isinstance(prefix, str) or not prefix:
                raise ValueError("Manifest chip is missing chip_key_prefix")
            key = prefix + "__"
            required = [
                key + name for name in (
                    "reflectance", "clear_observation", "clear_land",
                    "water", "snow_ice", "high_aerosol",
                )
            ]
            missing = [name for name in required if name not in archive.files]
            if missing:
                raise ValueError(f"NPZ is missing required arrays for {prefix}: {missing}")
            analysis = analyze_chip(
                archive[key + "reflectance"],
                archive[key + "clear_observation"],
                archive[key + "clear_land"],
                archive[key + "water"],
                archive[key + "snow_ice"],
                archive[key + "high_aerosol"],
                min_pixels=min_pixels,
            )
            quality = chip.get("pixel_quality", {})
            rows.append({
                "site_id": chip.get("site_id"),
                "season": chip.get("season"),
                "date": chip.get("date"),
                "season_year": chip.get("season_year"),
                "collection": chip.get("collection"),
                "scene_id": chip.get("scene_id"),
                "requested_scene_id": chip.get("requested_scene_id"),
                "mirror_fallback_applied": bool(chip.get("mirror_fallback_applied")),
                "crs": chip.get("grid", {}).get("crs"),
                "pixel_size_m": chip.get("grid", {}).get("pixel_size_m"),
                "spatial_support_m": int(round(
                    chip.get("grid", {}).get("pixel_size_m", 30) * analysis["chip_pixel_count"] ** 0.5
                )),
                "fmask_quality": {
                    "clear_observation_fraction": quality.get("clear_observation_fraction"),
                    "clear_land_fraction": quality.get("clear_land_fraction"),
                    "water_fraction": quality.get("water_fraction"),
                    "snow_ice_fraction": quality.get("snow_ice_fraction"),
                    "high_aerosol_fraction": quality.get("high_aerosol_fraction"),
                },
                **analysis,
            })
    if len(rows) != 16:
        raise ValueError(f"Expected 16 spectral rows, found {len(rows)}")

    report = {
        "schema_version": "1.0.0",
        "project": "ANALOG-X",
        "status": "partially_processed_descriptive_spectral_index_pilot",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "source": {
            "dataset": "NASA Harmonized Landsat and Sentinel-2 v2.0 surface reflectance",
            "catalogue": "NASA LP DAAC / Earthdata CMR-STAC",
            "asset_host": "Microsoft Planetary Computer Azure COG mirror",
            "citation": "Ju et al. (2025), Remote Sensing of Environment, 324, 114723, https://doi.org/10.1016/j.rse.2025.114723",
            "manifest_path": manifest_path.relative_to(ROOT).as_posix(),
            "manifest_sha256": sha256_file(manifest_path),
            "npz_path": npz_path.relative_to(ROOT).as_posix(),
            "npz_sha256": actual_sha,
            "spatial_resolution_m": 30,
            "chip_shape": [6, 128, 128],
            "band_order": ["blue", "green", "red", "nir", "swir1", "swir2"],
        },
        "method": {
            "high_aerosol_policy": "Fmask high-aerosol pixels are excluded from the primary indices; lower aerosol classes remain and are disclosed.",
            "ndvi_mask": "clear_land AND NOT high_aerosol",
            "bsi_mask": "clear_land AND NOT high_aerosol",
            "ndwi_mask": "clear_observation AND NOT high_aerosol",
            "ndsi_mask": "clear_observation AND NOT high_aerosol; Fmask snow/ice and non-snow subsets reported separately.",
            "minimum_pixels_for_descriptive_screen": min_pixels,
            "minimum_fraction_of_128x128_chip": round(min_pixels / (128 * 128), 4),
            "missing_or_invalid_values": "Excluded per index; denominator magnitude must exceed 1e-6; no imputation.",
            "aggregation": "Per-scene median and interquartile range only. No pooled site ranking or seasonal trend is inferred from four scenes.",
        },
        "summary": {
            "chip_count": len(rows),
            "unique_scene_ids": len({row["scene_id"] for row in rows}),
            "site_count": len({row["site_id"] for row in rows}),
            "season_years": sorted({row["season_year"] for row in rows if row["season_year"] is not None}),
            "mirror_fallback_count": sum(row["mirror_fallback_applied"] for row in rows),
            "reflectance_pixels": 16 * 6 * 128 * 128,
            "fmask_pixels": 16 * 128 * 128,
            "minimum_pixels_for_descriptive_screen": min_pixels,
            "chips_with_at_least_one_index_eligible": sum(
                any(v.get("eligible_for_descriptive_screen") for v in row["indices"].values())
                for row in rows
            ),
        },
        "results": rows,
        "interpretation_limits": [
            "This is a bounded, single-season-year, four-site pilot; it is not a calibrated regional time series or representative site survey.",
            "The candidate windows are centred on reference coordinates, not surveyed boundaries. A 3.84 km chip can mix landforms and materials.",
            "High-aerosol masking reduces one known QA concern but does not remove all atmospheric-correction or sensor harmonization uncertainty.",
            "NDVI/NDWI/NDSI/BSI are spectral indices, not mineral identification, brine detection, soil chemistry, subsurface ice or planetary-equivalence evidence.",
            "No index threshold is used to classify analogues; no candidate is promoted or rejected by this report.",
            "A 25% valid-pixel gate is an operational reporting convention for this small pilot, not a validated accuracy threshold.",
            "No JEPA/Prithvi inference, expert labels, independent review, field observations or ground-truth validation are included.",
        ],
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    update_registry(registry_path, report)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--npz", type=Path, default=DEFAULT_NPZ)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    parser.add_argument("--min-pixels", type=int, default=DEFAULT_MIN_PIXELS)
    args = parser.parse_args()
    for name in ("manifest", "npz", "output", "registry"):
        setattr(args, name, getattr(args, name).expanduser().resolve())
    try:
        report = run(args.manifest, args.npz, args.output, args.registry, args.min_pixels)
    except Exception as exc:
        raise SystemExit(f"HLS spectral-index analysis failed closed: {type(exc).__name__}: {exc}") from exc
    print(json.dumps({
        "status": report["status"],
        "summary": report["summary"],
        "output": args.output.relative_to(ROOT).as_posix(),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
