#!/usr/bin/env python3
"""Independently verify the cached original PGDA Site04 5 m LOLA rasters.

This verification intentionally does not use GDAL /vsicurl range reads. The
five originals were acquired as complete HTTP GETs by rebuild_shackleton_lola_5m.py;
this workflow restores those exact bytes from the Actions cache, hashes them,
reads every raster locally, and recomputes the published summaries.
"""
from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import rasterio
from scipy.ndimage import maximum_filter, minimum_filter

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/lola_site04_5m"
SCIENCE = ROOT / "data/moon/shackleton_rim_lola.json"
REPRO = ROOT / "data/moon/lola_5m_reproducibility.json"
OUTPUT = ROOT / "data/moon/lola_access_diagnostic.json"

FILES = {
    "elevation": "Site04_final_adj_5mpp_surf.tif",
    "counts": "Site04_final_adj_5mpp_ldec.tif",
    "slope": "Site04_final_adj_5mpp_slp.tif",
    "elevation_uncertainty": "Site04_final_adj_5mpp_toterr.tif",
    "slope_uncertainty": "Site04_final_adj_5mpp_slperr.tif",
}
METRICS = {
    "elevation": "elevation_m_moon_me_de421",
    "slope": "slope_deg_source_lola_product",
    "elevation_uncertainty": "elevation_rms_uncertainty_m",
    "slope_uncertainty": "slope_rms_uncertainty_deg",
    "local_relief": "3x3_local_relief_m_15m_footprint",
}
EXPECTED_PIXELS = 10_240_000
MIN_BYTES = 1_000_000
TIFF_MAGICS = (b"II*\\x00", b"MM\\x00*", b"II+\\x00", b"MM\\x00+")


def utc_now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def summarize(values, valid):
    x = np.asarray(values[valid], dtype=np.float64)
    if x.size == 0:
        raise ValueError("No valid pixels available for summary")
    return {
        "count": int(x.size),
        "min": float(np.min(x)),
        "p10": float(np.percentile(x, 10)),
        "median": float(np.median(x)),
        "p90": float(np.percentile(x, 90)),
        "p95": float(np.percentile(x, 95)),
        "max": float(np.max(x)),
    }


def metric_comparison(actual: dict, expected: dict, label: str) -> dict:
    checks = {}
    for key, expected_value in expected.items():
        if key not in actual:
            checks[key] = {"passed": False, "reason": "missing actual value"}
            continue
        actual_value = actual[key]
        if isinstance(expected_value, (int, float)) and isinstance(actual_value, (int, float)):
            if key == "count":
                passed = int(actual_value) == int(expected_value)
            else:
                passed = math.isclose(float(actual_value), float(expected_value),
                                      rel_tol=1e-7, abs_tol=1e-7)
            checks[key] = {
                "passed": passed,
                "actual": actual_value,
                "expected": expected_value,
                "difference": float(actual_value) - float(expected_value),
            }
        else:
            passed = actual_value == expected_value
            checks[key] = {"passed": passed, "actual": actual_value, "expected": expected_value}
    return {"label": label, "status": "passed" if all(v["passed"] for v in checks.values()) else "failed",
            "checks": checks}


def main() -> int:
    result = {
        "generated_at_utc": utc_now(),
        "provider": "NASA GSFC PGDA LRO LOLA Site04, full-file source rebuild",
        "verification_method": "local full-raster reads and SHA-256 validation; no remote byte-range access",
    }
    try:
        science = json.loads(SCIENCE.read_text(encoding="utf-8"))
        repro = json.loads(REPRO.read_text(encoding="utf-8"))
        expected_hashes = repro.get("source_sha256", {})
        source_assets = repro.get("source_assets", {})
        source_products = science.get("source_products", {})
        if repro.get("status") != "recomputed_from_original_source_geotiffs":
            raise ValueError("Reproducibility report does not indicate a completed raw-source rebuild")
        if repro.get("grid_check", {}).get("status") != "passed":
            raise ValueError("The original rebuild did not pass the common-grid check")

        arrays = {}
        masks = {}
        geometries = {}
        input_checks = {}
        for key, filename in FILES.items():
            path = RAW / filename
            if not path.exists() or path.stat().st_size < MIN_BYTES:
                raise FileNotFoundError(f"Missing/undersized original source raster: {path}")
            with path.open("rb") as stream:
                if stream.read(4) not in TIFF_MAGICS:
                    raise ValueError(f"{filename}: invalid TIFF signature")
            observed_hash = sha256_file(path)
            expected_hash = expected_hashes.get(key)
            if not expected_hash or observed_hash != expected_hash:
                raise ValueError(f"{filename}: SHA-256 mismatch (raw={observed_hash}, report={expected_hash})")
            if source_products.get(key, {}).get("sha256") != observed_hash:
                raise ValueError(f"{filename}: science manifest SHA-256 differs")
            if source_assets.get(key, {}).get("sha256") != observed_hash:
                raise ValueError(f"{filename}: acquisition manifest SHA-256 differs")

            with rasterio.open(path) as ds:
                if ds.driver != "GTiff" or ds.count != 1:
                    raise ValueError(f"{filename}: expected single-band GeoTIFF")
                if (ds.width, ds.height) != (3200, 3200):
                    raise ValueError(f"{filename}: unexpected dimensions {ds.width}x{ds.height}")
                if ds.crs is None:
                    raise ValueError(f"{filename}: missing CRS")
                data = ds.read(1, masked=True)
                arr = np.asarray(data.data, dtype=np.float32)
                valid = (~np.ma.getmaskarray(data)) & np.isfinite(arr)
                arr = arr.copy()
                arr[~valid] = np.nan
                arrays[key] = arr
                masks[key] = valid
                if int(valid.sum()) != EXPECTED_PIXELS:
                    raise ValueError(f"{filename}: expected {EXPECTED_PIXELS} valid pixels, got {int(valid.sum())}")
                geometries[key] = {
                    "width": ds.width, "height": ds.height,
                    "crs_wkt": ds.crs.to_wkt(),
                    "transform": [float(v) for v in ds.transform[:6]],
                    "bounds": [float(ds.bounds.left), float(ds.bounds.bottom),
                               float(ds.bounds.right), float(ds.bounds.top)],
                    "pixel_size": [float(ds.transform.a), float(ds.transform.e)],
                    "dtype": ds.dtypes[0],
                    "nodata": "NaN" if ds.nodata is not None and not math.isfinite(ds.nodata) else ds.nodata,
                }
            recorded = source_products[key]
            if int(recorded.get("valid_pixels", -1)) != int(masks[key].sum()):
                raise ValueError(f"{filename}: valid-pixel count differs from source manifest")
            input_checks[key] = {
                "filename": filename,
                "size_bytes": path.stat().st_size,
                "sha256": observed_hash,
                "sha256_matches_rebuild_and_science_manifests": True,
                "valid_pixels_read_locally": int(masks[key].sum()),
                "total_pixels": int(arrays[key].size),
                "geotiff": geometries[key],
            }

        reference = geometries["elevation"]
        grid_checks = {}
        for key, meta in geometries.items():
            passed = (
                meta["width"] == 3200 and meta["height"] == 3200
                and meta["crs_wkt"] == reference["crs_wkt"]
                and np.allclose(meta["transform"], reference["transform"], rtol=0, atol=1e-9)
                and np.allclose([abs(meta["pixel_size"][0]), abs(meta["pixel_size"][1])],
                                [5.0, 5.0], rtol=0, atol=1e-9)
            )
            grid_checks[key] = passed
        if not all(grid_checks.values()):
            raise ValueError(f"Source rasters are not on one common 5 m grid: {grid_checks}")

        elevation = arrays["elevation"]
        counts = arrays["counts"]
        slope = arrays["slope"]
        zerr = arrays["elevation_uncertainty"]
        serr = arrays["slope_uncertainty"]
        for key in ("counts", "slope", "elevation_uncertainty", "slope_uncertainty"):
            if np.any(arrays[key][masks[key]] < 0):
                raise ValueError(f"{key} contains negative valid pixels")
        if np.any(slope[masks["slope"]] > 90):
            raise ValueError("Slope raster contains values above 90 degrees")
        if np.any(np.abs(counts[masks["counts"]] - np.rint(counts[masks["counts"]])) > 1e-4):
            raise ValueError("LOLA counts raster contains non-integral values")

        complete = minimum_filter(masks["elevation"].astype(np.uint8), size=3,
                                  mode="constant", cval=0) == 1
        relief = (maximum_filter(np.nan_to_num(elevation, nan=0.0), size=3, mode="nearest")
                  - minimum_filter(np.nan_to_num(elevation, nan=0.0), size=3, mode="nearest"))
        recomputed_metrics = {
            METRICS["elevation"]: summarize(elevation, masks["elevation"]),
            METRICS["slope"]: summarize(slope, masks["slope"]),
            METRICS["elevation_uncertainty"]: summarize(zerr, masks["elevation_uncertainty"]),
            METRICS["slope_uncertainty"]: summarize(serr, masks["slope_uncertainty"]),
            METRICS["local_relief"]: summarize(relief, complete),
        }
        metric_checks = {
            key: metric_comparison(value, science["terrain_metrics"][key], key)
            for key, value in recomputed_metrics.items()
        }

        n_valid = int(masks["counts"].sum())
        positive = masks["counts"] & (counts > 0)
        count_coverage = {
            "valid_count_pixels": n_valid,
            "positive_direct_return_pixels": int(positive.sum()),
            "positive_direct_return_coverage_percent": float(positive.sum() / n_valid * 100),
            "mean_returns_per_valid_count_pixel": float(np.mean(counts[masks["counts"]])),
            "median_returns_per_valid_count_pixel": float(np.median(counts[masks["counts"]])),
        }
        old_coverage = science["grid_coverage"]
        coverage_checks = metric_comparison(
            count_coverage, {
                "valid_count_pixels": old_coverage["valid_count_map_pixels"],
                "positive_direct_return_pixels": old_coverage["positive_lola_return_pixels"],
                "positive_direct_return_coverage_percent": old_coverage["positive_return_coverage_percent"],
                "mean_returns_per_valid_count_pixel": old_coverage["mean_lola_returns_per_valid_count_pixel"],
                "median_returns_per_valid_count_pixel": old_coverage["median_lola_returns_per_valid_count_pixel"],
            }, "LOLA direct-return coverage",
        )

        # Independent algorithmic cross-check of NASA's slope raster from the DEM.
        py, px = abs(reference["pixel_size"][1]), abs(reference["pixel_size"][0])
        gy, gx = np.gradient(elevation.astype(np.float64), py, px)
        derived = np.degrees(np.arctan(np.hypot(gx, gy)))
        cmp_mask = masks["elevation"] & masks["slope"] & np.isfinite(derived)
        diff = derived[cmp_mask] - slope[cmp_mask]
        source_values = slope[cmp_mask].astype(np.float64)
        derived_values = derived[cmp_mask].astype(np.float64)
        corr = float(np.corrcoef(source_values, derived_values)[0, 1])
        crosscheck_actual = {
            "valid_comparison_pixels": int(diff.size),
            "median_difference_deg": float(np.median(diff)),
            "mean_difference_deg": float(np.mean(diff)),
            "mae_deg": float(np.mean(np.abs(diff))),
            "rmse_deg": float(np.sqrt(np.mean(diff * diff))),
            "p95_absolute_difference_deg": float(np.percentile(np.abs(diff), 95)),
            "correlation": corr,
        }
        crosscheck_expected = repro["slope_crosscheck"]["difference_derived_minus_source_deg"]
        crosscheck_check = metric_comparison(
            crosscheck_actual,
            {
                "median_difference_deg": crosscheck_expected["median"],
                "mean_difference_deg": crosscheck_expected["mean"],
                "mae_deg": crosscheck_expected["mae"],
                "rmse_deg": crosscheck_expected["rmse"],
                "p95_absolute_difference_deg": crosscheck_expected["p95_absolute"],
                "correlation": crosscheck_expected["correlation"],
            },
            "Independent DEM-gradient slope cross-check",
        )
        if int(repro["slope_crosscheck"]["valid_comparison_pixels"]) != crosscheck_actual["valid_comparison_pixels"]:
            raise ValueError("Slope cross-check valid pixel count differs from the saved reproducibility report")

        all_metrics_pass = all(v["status"] == "passed" for v in metric_checks.values())
        verified = all_metrics_pass and coverage_checks["status"] == "passed" and crosscheck_check["status"] == "passed"
        result.update({
            "overall_status": "verified_full_file_sources_and_independent_recomputation" if verified else "verification_mismatch",
            "source_status": "all_five_original_source_geotiffs_present_hashed_and_read",
            "range_request_status": "not_used_full_file_transport_is_the_verified_ingestion_method",
            "source_grid_check": {
                "status": "passed",
                "all_five_rasters_aligned": True,
                "dimensions_px": [3200, 3200],
                "pixel_size_m": [5, 5],
                "crs": reference["crs_wkt"],
                "per_raster": grid_checks,
            },
            "files": input_checks,
            "recomputed_terrain_metrics": recomputed_metrics,
            "metric_comparisons": metric_checks,
            "count_map_support": count_coverage,
            "count_map_comparison": coverage_checks,
            "slope_crosscheck_recomputed": crosscheck_actual,
            "slope_crosscheck_comparison": crosscheck_check,
            "important_interpretation": [
                "The LDEM is an interpolated surface; a zero LDEC count means no direct laser return in that map cell, not a missing elevation pixel.",
                "100% valid interpolated elevation coverage is not 100% direct LOLA observation coverage.",
                "The NASA uncertainty layers are RMS error products, not probabilities of failure or stand-alone engineering safety limits.",
                "Terrain-only evidence does not establish rover traversability, landing safety, PSR status, illumination conditions or water-ice abundance.",
            ],
        })
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        print(json.dumps({
            "overall_status": result["overall_status"],
            "source_grid_check": result["source_grid_check"]["status"],
            "metric_comparisons": {k: v["status"] for k, v in metric_checks.items()},
            "count_map_comparison": coverage_checks["status"],
            "slope_crosscheck": crosscheck_check["status"],
            "source_sha256": {k: v["sha256"] for k, v in input_checks.items()},
        }, indent=2, allow_nan=False), flush=True)
        return 0 if verified else 2

    except Exception as exc:
        result.update({
            "overall_status": "verification_failed",
            "error": repr(exc),
            "note": "Do not treat the committed summary as independently verified until this workflow passes.",
        })
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(json.dumps(result, indent=2, allow_nan=False, default=str) + "\n",
                          encoding="utf-8")
        print(json.dumps(result, indent=2, allow_nan=False, default=str), flush=True)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
