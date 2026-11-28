#!/usr/bin/env python3
"""Rebuild the Shackleton Rim 5 m LOLA evidence from original NASA PGDA rasters.

Downloads are deliberately full-file HTTP GETs (no Range header). PGDA has
historically returned small error documents with misleading partial-content
responses to some range requests. Every file is size/signature/GeoTIFF checked,
SHA-256 hashed, and aligned against the other four inputs before metrics update.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import rasterio
import requests
from scipy.ndimage import maximum_filter, minimum_filter

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/lola_site04_5m"
REPORT = ROOT / "data/moon/shackleton_rim_lola.json"
QA_REPORT = ROOT / "data/moon/lola_5m_reproducibility.json"
MIN_REAL_BYTES = 1_000_000
EXPECTED_SHAPE = (3200, 3200)
EXPECTED_PIXEL_SIZE = (5.0, 5.0)

BASES = (
    "https://pgda.gsfc.nasa.gov/data/LOLA_5mpp/Site04/",
    "https://core2.gsfc.nasa.gov/PGDA/LOLA_5mpp/Site04/",
)
FILES = {
    "elevation": "Site04_final_adj_5mpp_surf.tif",
    "counts": "Site04_final_adj_5mpp_ldec.tif",
    "slope": "Site04_final_adj_5mpp_slp.tif",
    "elevation_uncertainty": "Site04_final_adj_5mpp_toterr.tif",
    "slope_uncertainty": "Site04_final_adj_5mpp_slperr.tif",
}
TIFF_MAGICS = (b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+")


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def json_safe(value):
    """Convert NumPy scalars and non-finite metadata into strict JSON values."""
    if isinstance(value, dict):
        return {str(k): json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(v) for v in value]
    if isinstance(value, np.generic):
        return json_safe(value.item())
    if isinstance(value, float) and not math.isfinite(value):
        return "NaN" if math.isnan(value) else ("Infinity" if value > 0 else "-Infinity")
    return value


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def is_real_tiff(path: Path) -> bool:
    if not path.exists() or path.stat().st_size < MIN_REAL_BYTES:
        return False
    with path.open("rb") as stream:
        return stream.read(4) in TIFF_MAGICS


def inspect_geotiff(path: Path) -> dict:
    if not is_real_tiff(path):
        raise ValueError(f"{path.name}: not a complete GeoTIFF (size/signature check failed)")
    with rasterio.open(path) as ds:
        if ds.driver != "GTiff" or ds.count < 1:
            raise ValueError(f"{path.name}: unexpected raster driver/band count")
        if ds.width <= 0 or ds.height <= 0 or ds.crs is None:
            raise ValueError(f"{path.name}: missing dimensions or CRS")
        if not np.all(np.isfinite(np.asarray(ds.transform)[:6])):
            raise ValueError(f"{path.name}: invalid affine transform")
        nodata = ds.nodata
        if nodata is not None and not math.isfinite(float(nodata)):
            nodata = "NaN"
        return {
            "width": int(ds.width),
            "height": int(ds.height),
            "crs": ds.crs,
            "crs_wkt": ds.crs.to_wkt(),
            "transform": ds.transform,
            "bounds": [float(ds.bounds.left), float(ds.bounds.bottom),
                       float(ds.bounds.right), float(ds.bounds.top)],
            "dtype": ds.dtypes[0],
            "nodata": nodata,
            "driver": ds.driver,
            "block_shapes": [list(v) for v in ds.block_shapes],
        }


def download_source(key: str, filename: str, session: requests.Session,
                    attempts: list[dict]) -> tuple[Path, dict]:
    RAW.mkdir(parents=True, exist_ok=True)
    dest = RAW / filename
    if is_real_tiff(dest):
        try:
            meta = inspect_geotiff(dest)
            return dest, {
                "status": "reused_verified_cache",
                "final_url": None,
                "http_status": None,
                "content_length": dest.stat().st_size,
                "sha256": sha256_file(dest),
                "cache_used": True,
                "metadata": meta,
            }
        except Exception:
            dest.unlink(missing_ok=True)

    headers_to_try = (
        {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/125.0 Safari/537.36",
            "Referer": "https://pgda.gsfc.nasa.gov/products/78",
            "Accept": "image/tiff,application/octet-stream,*/*;q=0.8",
        },
        {
            "User-Agent": "ANALOG-X/1.2 (reproducible lunar science data processing)",
            "Accept": "*/*",
        },
    )
    errors = []
    for base in BASES:
        url = base + filename
        for header_set in headers_to_try:
            temp = dest.with_suffix(dest.suffix + ".part")
            try:
                with session.get(url, headers=header_set, stream=True,
                                 timeout=(30, 300), allow_redirects=True) as response:
                    status = int(response.status_code)
                    if status not in (200, 206):
                        raise requests.HTTPError(f"HTTP {status}", response=response)
                    content_range = response.headers.get("Content-Range")
                    expected_length = response.headers.get("Content-Length")
                    written = 0
                    with temp.open("wb") as out:
                        for chunk in response.iter_content(chunk_size=1024 * 1024):
                            if chunk:
                                out.write(chunk)
                                written += len(chunk)
                    if written < MIN_REAL_BYTES:
                        raise ValueError(f"only {written} bytes returned; likely an error page")
                    if expected_length and int(expected_length) != written:
                        raise ValueError(
                            f"incomplete response: Content-Length={expected_length}, received={written}"
                        )
                    if status == 206 and content_range:
                        match = re.fullmatch(r"bytes\s+(\d+)-(\d+)/(\d+)", content_range.strip())
                        if not match:
                            raise ValueError(f"unusable partial response Content-Range={content_range!r}")
                        start, end, total = map(int, match.groups())
                        if start != 0 or end + 1 != total or written != total:
                            raise ValueError(
                                f"partial response is not the complete file: {content_range}, bytes={written}"
                            )
                    if not is_real_tiff(temp):
                        raise ValueError("response is not a TIFF file (signature/minimum-size guard)")
                    # Rasterio's local-file reader validates the actual TIFF directories,
                    # blocks and geospatial metadata, not just its first four bytes.
                    meta = inspect_geotiff(temp)
                    temp.replace(dest)
                    rec = {
                        "status": "downloaded_and_verified",
                        "requested_url": url,
                        "final_url": response.url,
                        "http_status": status,
                        "content_type": response.headers.get("Content-Type"),
                        "content_length": written,
                        "content_range": content_range,
                        "cache_used": False,
                        "sha256": sha256_file(dest),
                        "metadata": meta,
                    }
                    attempts.append({"asset": key, **rec})
                    return dest, rec
            except Exception as exc:
                temp.unlink(missing_ok=True)
                note = {"asset": key, "url": url, "error": repr(exc)}
                errors.append(note)
                attempts.append(note)
    raise RuntimeError(f"Could not download {key} from either official PGDA host: {errors}")


def grid_signature(meta: dict) -> tuple:
    return (
        meta["width"], meta["height"], str(meta["crs"]),
        tuple(float(v) for v in meta["transform"][:6]),
    )


def assert_common_grid(metas: dict[str, dict]) -> dict:
    ref_key = "elevation"
    ref = metas[ref_key]
    problems = []
    for key, meta in metas.items():
        if meta["width"] != EXPECTED_SHAPE[1] or meta["height"] != EXPECTED_SHAPE[0]:
            problems.append(f"{key}: expected 3200x3200, got {meta['width']}x{meta['height']}")
        if meta["crs"] != ref["crs"]:
            problems.append(f"{key}: CRS differs from elevation")
        if not np.allclose(meta["transform"][:6], ref["transform"][:6], rtol=0, atol=1e-9):
            problems.append(f"{key}: affine transform differs from elevation")
    px = (abs(float(ref["transform"].a)), abs(float(ref["transform"].e)))
    if not np.allclose(px, EXPECTED_PIXEL_SIZE, rtol=0, atol=1e-9):
        problems.append(f"elevation pixel size expected 5 m x 5 m, got {px}")
    if problems:
        raise ValueError("Raster grid integrity checks failed: " + "; ".join(problems))
    return {
        "status": "passed",
        "reference_raster": ref_key,
        "width_px": ref["width"],
        "height_px": ref["height"],
        "pixel_size_map_units": [float(ref["transform"].a), float(ref["transform"].e)],
        "bounds_map_units": ref["bounds"],
        "crs": str(ref["crs"]),
        "all_five_rasters_same_crs_transform_dimensions": True,
    }


def read_values(path: Path) -> tuple[np.ndarray, np.ndarray]:
    with rasterio.open(path) as ds:
        masked = ds.read(1, masked=True)
    data = np.asarray(masked.data, dtype=np.float32)
    valid = (~np.ma.getmaskarray(masked)) & np.isfinite(data)
    values = data.copy()
    values[~valid] = np.nan
    return values, valid


def summarize(values: np.ndarray, valid: np.ndarray) -> dict:
    v = np.asarray(values[valid], dtype=np.float64)
    if v.size == 0:
        raise ValueError("Cannot summarize an array with zero valid pixels")
    return {
        "count": int(v.size),
        "min": float(np.min(v)),
        "p10": float(np.percentile(v, 10)),
        "median": float(np.median(v)),
        "p90": float(np.percentile(v, 90)),
        "p95": float(np.percentile(v, 95)),
        "max": float(np.max(v)),
    }


def build_report(paths: dict[str, Path], download_info: dict[str, dict],
                 old_report: dict | None) -> tuple[dict, dict]:
    arrays: dict[str, np.ndarray] = {}
    masks: dict[str, np.ndarray] = {}
    metadata: dict[str, dict] = {}
    for key, path in paths.items():
        arrays[key], masks[key] = read_values(path)
        metadata[key] = inspect_geotiff(path)

    grid = assert_common_grid(metadata)
    elev = arrays["elevation"]
    count = arrays["counts"]
    slope = arrays["slope"]
    zerr = arrays["elevation_uncertainty"]
    serr = arrays["slope_uncertainty"]
    for key in ("counts", "slope", "elevation_uncertainty", "slope_uncertainty"):
        vals = arrays[key][masks[key]]
        if np.any(vals < 0):
            raise ValueError(f"{key} contains negative valid values")
    if np.any(slope[masks["slope"]] > 90):
        raise ValueError("slope product contains values above 90 degrees")
    if np.any(np.abs(count[masks["counts"]] - np.rint(count[masks["counts"]])) > 1e-4):
        raise ValueError("LOLA count product contains non-integral valid pixel values")

    terrain = {
        "elevation_m_moon_me_de421": summarize(elev, masks["elevation"]),
        "slope_deg_source_lola_product": summarize(slope, masks["slope"]),
        "elevation_rms_uncertainty_m": summarize(zerr, masks["elevation_uncertainty"]),
        "slope_rms_uncertainty_deg": summarize(serr, masks["slope_uncertainty"]),
    }
    complete = minimum_filter(masks["elevation"].astype(np.uint8), size=3,
                              mode="constant", cval=0) == 1
    relief = (maximum_filter(np.nan_to_num(elev, nan=0.0), size=3, mode="nearest")
              - minimum_filter(np.nan_to_num(elev, nan=0.0), size=3, mode="nearest"))
    terrain["3x3_local_relief_m_15m_footprint"] = summarize(relief, complete)
    count_valid = masks["counts"]
    count_values = count[count_valid]
    positive = count_valid & (count > 0)
    positive_count = int(positive.sum())
    n_valid = int(count_valid.sum())
    slope_values = slope[masks["slope"]]
    terrain["slope_fraction"] = {
        "under_5_deg_percent": float(np.mean(slope_values < 5) * 100),
        "under_10_deg_percent": float(np.mean(slope_values < 10) * 100),
        "over_20_deg_percent": float(np.mean(slope_values > 20) * 100),
    }

    # Independent method cross-check: derive a slope surface from elevation
    # using central finite differences in the source map-plane pixel units.
    pixel_x = abs(float(metadata["elevation"]["transform"].a))
    pixel_y = abs(float(metadata["elevation"]["transform"].e))
    gy, gx = np.gradient(elev.astype(np.float64), pixel_y, pixel_x)
    derived_slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    compare_mask = masks["elevation"] & masks["slope"] & np.isfinite(derived_slope)
    diff = derived_slope[compare_mask] - slope[compare_mask]
    s1 = slope[compare_mask].astype(np.float64)
    s2 = derived_slope[compare_mask].astype(np.float64)
    corr = float(np.corrcoef(s1, s2)[0, 1]) if s1.size > 1 else None
    slope_crosscheck = {
        "method": "numpy central finite differences from the LDEM using 5 m projected pixel spacing",
        "valid_comparison_pixels": int(diff.size),
        "derived_slope_deg": summarize(derived_slope, compare_mask),
        "source_slope_deg": summarize(slope, compare_mask),
        "difference_derived_minus_source_deg": {
            "median": float(np.median(diff)),
            "mean": float(np.mean(diff)),
            "mae": float(np.mean(np.abs(diff))),
            "rmse": float(np.sqrt(np.mean(diff * diff))),
            "p95_absolute": float(np.percentile(np.abs(diff), 95)),
            "correlation": corr,
        },
        "interpretation": (
            "Independent algorithmic cross-check, not expected to match the NASA slope "
            "product pixel-for-pixel because gradient kernels and map-scale treatment may differ."
        ),
    }

    source_products = {}
    for key, info in download_info.items():
        meta = metadata[key]
        nodata = meta["nodata"]
        if isinstance(nodata, float) and not math.isfinite(nodata):
            nodata = "NaN"
        source_products[key] = {
            "filename": FILES[key],
            "url": info.get("final_url") or info.get("requested_url")
                  or BASES[0] + FILES[key],
            "requested_url": info.get("requested_url"),
            "final_url": info.get("final_url"),
            "http_status": info.get("http_status"),
            "file_size_bytes": int((RAW / FILES[key]).stat().st_size),
            "sha256": info["sha256"],
            "driver": meta["driver"],
            "width_px": meta["width"],
            "height_px": meta["height"],
            "crs": meta["crs_wkt"],
            "bounds": meta["bounds"],
            "transform": [float(v) for v in meta["transform"][:6]],
            "pixel_size_crs_units": [float(meta["transform"].a), float(meta["transform"].e)],
            "dtype": meta["dtype"],
            "nodata": nodata,
            "valid_pixels": int(masks[key].sum()),
            "nodata_or_invalid_pixels": int((~masks[key]).sum()),
            "block_shapes": meta["block_shapes"],
            "download_status": info["status"],
        }

    current = old_report or {}
    report = dict(current)
    report.update({
        "generated_at_utc": utc_now(),
        "provider": "NASA GSFC Planetary Geosciences Data Archive (PGDA), LRO LOLA",
        "product": "High-Resolution LOLA Topography for Lunar South Pole Sites (PGDA product 78)",
        "source_products": source_products,
        "native_pixel_scale_m": 5,
        "grid": grid,
        "grid_coverage": {
            "valid_interpolated_terrain_pixels": int(masks["elevation"].sum()),
            "total_pixels": int(elev.size),
            "terrain_coverage_percent": float(masks["elevation"].mean() * 100),
            "complete_3x3_terrain_neighborhoods": int(complete.sum()),
            "valid_count_map_pixels": n_valid,
            "positive_lola_return_pixels": positive_count,
            "positive_return_coverage_percent": float(positive_count / n_valid * 100),
            "mean_lola_returns_per_valid_count_pixel": float(np.mean(count_values)),
            "median_lola_returns_per_valid_count_pixel": float(np.median(count_values)),
            "valid_elevation_rms_uncertainty_pixels": int(masks["elevation_uncertainty"].sum()),
            "valid_slope_rms_uncertainty_pixels": int(masks["slope_uncertainty"].sum()),
        },
        "terrain_metrics": terrain,
        "reproducibility": {
            "status": "recomputed_from_original_source_geotiffs",
            "generated_at_utc": utc_now(),
            "inputs": {key: {
                "filename": FILES[key],
                "size_bytes": source_products[key]["file_size_bytes"],
                "sha256": source_products[key]["sha256"],
            } for key in FILES},
            "grid_integrity": grid,
            "slope_independent_crosscheck": slope_crosscheck,
            "method": [
                "Download original PGDA GeoTIFFs using full HTTP GET without a Range header.",
                "Reject small error pages, invalid TIFF signatures, incomplete responses and unreadable TIFFs.",
                "Require all five rasters to share dimensions, CRS and affine transform at 5 m/pixel.",
                "Use raster masks and finite-value checks; zero count-map values remain valid observations of no direct laser return.",
                "Calculate percentiles from valid source pixels and 3x3 local relief only where the full neighbourhood is valid.",
                "Compute an independent DEM-gradient slope cross-check; retain NASA source slope as the reported science product.",
            ],
            "reference_report_comparison": compare_to_prior(current.get("terrain_metrics", {}), terrain),
        },
        "interpretation": (
            "Recomputed 5 m south-polar terrain context for a named Shackleton Rim candidate site. "
            "LDEM elevations are interpolated surface values; LDEC zero values mean no direct LOLA "
            "spot in that pixel, not missing elevation. The NASA source uncertainty layers are RMS "
            "error products, not probabilities of failure or stand-alone safety limits. These "
            "descriptors do not establish illumination, PSR status, water-ice abundance, landing "
            "suitability, rover traversability or engineering safety."
        ),
    })
    return report, {
        "status": "recomputed_from_original_source_geotiffs",
        "generated_at_utc": utc_now(),
        "raw_inputs_location": "data/raw/lola_site04_5m/ (ignored by Git; cached in Actions)",
        "grid_check": grid,
        "slope_crosscheck": slope_crosscheck,
        "source_sha256": {key: info["sha256"] for key, info in download_info.items()},
    }


def compare_to_prior(prior: dict, rebuilt: dict) -> dict:
    comparisons = {}
    for key in (
        "elevation_m_moon_me_de421",
        "slope_deg_source_lola_product",
        "elevation_rms_uncertainty_m",
        "slope_rms_uncertainty_deg",
        "3x3_local_relief_m_15m_footprint",
    ):
        if key not in prior or key not in rebuilt:
            comparisons[key] = {"status": "not_comparable"}
            continue
        fields = ("count", "min", "p10", "median", "p90", "p95", "max")
        deltas = {}
        for field in fields:
            if field in prior[key] and field in rebuilt[key]:
                deltas[field] = float(rebuilt[key][field]) - float(prior[key][field])
        comparisons[key] = {"status": "compared", "rebuilt_minus_previous": deltas}
    return comparisons


def main() -> int:
    attempts: list[dict] = []
    result: dict = {"generated_at_utc": utc_now(), "provider": "NASA PGDA product 78 Site04"}
    try:
        session = requests.Session()
        paths: dict[str, Path] = {}
        info: dict[str, dict] = {}
        for key, filename in FILES.items():
            path, record = download_source(key, filename, session, attempts)
            paths[key] = path
            info[key] = record
        old = json.loads(REPORT.read_text(encoding="utf-8")) if REPORT.exists() else {}
        report, qa = build_report(paths, info, old)
        QA_REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        qa["download_attempts"] = attempts
        qa["source_assets"] = {key: info[key] for key in FILES}
        QA_REPORT.write_text(json.dumps(qa, indent=2, allow_nan=False, default=str) + "\n",
                             encoding="utf-8")
        print(json.dumps({
            "status": "success",
            "grid": report["grid"],
            "terrain_metrics": report["terrain_metrics"],
            "source_sha256": qa["source_sha256"],
            "slope_crosscheck": qa["slope_crosscheck"],
        }, indent=2, allow_nan=False), flush=True)
        return 0
    except Exception as exc:
        result.update({
            "status": "blocked_or_failed",
            "error": repr(exc),
            "download_attempts": attempts,
            "note": "No 5 m science report was overwritten because all source rasters did not pass integrity checks.",
        })
        QA_REPORT.parent.mkdir(parents=True, exist_ok=True)
        QA_REPORT.write_text(json.dumps(result, indent=2, allow_nan=False, default=str) + "\n",
                             encoding="utf-8")
        print(json.dumps(result, indent=2, allow_nan=False, default=str), flush=True)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
