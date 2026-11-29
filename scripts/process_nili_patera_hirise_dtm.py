#!/usr/bin/env python3
"""Process a co-located HiRISE DTM + MOLA 64 ppd local terrain comparison.

This creates a separate Nili Patera moving-dune reference window. The DTM is
not inside ANALOG-X's original MOLA core AOI; it is never represented as such.
Raw planetary rasters are cached on CI runners and are not committed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
import requests
from rasterio.enums import Resampling
from rasterio.transform import Affine
from rasterio.warp import reproject, transform_bounds
from scipy.ndimage import maximum_filter, minimum_filter
from scipy.stats import pearsonr, spearmanr

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/mars/nili_hirise_mola"
OUTPUT = ROOT / "data/mars/nili_patera_hirise_local.json"

DTM_ID = "DTEEC_017762_1890_018039_1890_A01"
DTM_URL = (
    "https://www.uahirise.org/PDS/DTM/ESP/ORB_017700_017799/"
    "ESP_017762_1890_ESP_018039_1890/"
    f"{DTM_ID}.IMG"
)
DTM_EXPECTED_BYTES = 430_063_620
DTM_EXPECTED_ROWS = 15_282
DTM_EXPECTED_COLS = 7_035

MOLA_BASE = (
    "https://pds-geosciences.wustl.edu/mgs/"
    "mgs-m-mola-5-megdr-l3-v1/mgsl_300x/meg064"
)
MOLA_FILES = {
    "topography": {
        "img": "megt90n000gb.img",
        "lbl": "megt90n000gb.lbl",
        "expected_bytes": 132_710_400,
    },
    "counts": {
        "img": "megc90n000gb.img",
        "lbl": "megc90n000gb.lbl",
        "expected_bytes": 66_355_200,
    },
}
MOLA_ROWS = 5_760
MOLA_COLS = 11_520
MOLA_PPD = 64
MOLA_TILE_BOUNDS = {"north": 90.0, "south": 0.0, "west": 0.0, "east": 180.0}
MARS_A_RADIUS_KM = 3_396.04
DTM_ANALYSIS_RESOLUTION_M = 10.0
NODATA_FLOAT = -9999.0


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_file(url: str, path: Path, expected_bytes: int | None) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    def size_is_valid(size: int) -> bool:
        if expected_bytes is not None:
            return size == expected_bytes
        return 100 <= size <= 100_000

    if not path.exists() or not size_is_valid(path.stat().st_size):
        temporary = path.with_suffix(path.suffix + ".part")
        temporary.unlink(missing_ok=True)
        digest = hashlib.sha256()
        total = 0
        with requests.get(url, stream=True, timeout=(30, 300)) as response:
            response.raise_for_status()
            content_length = response.headers.get("Content-Length")
            with temporary.open("wb") as output:
                for chunk in response.iter_content(chunk_size=4 * 1024 * 1024):
                    if not chunk:
                        continue
                    total += len(chunk)
                    if expected_bytes is not None and total > expected_bytes:
                        raise RuntimeError(f"Download exceeded expected size: {url}")
                    digest.update(chunk)
                    output.write(chunk)
        if not size_is_valid(total):
            temporary.unlink(missing_ok=True)
            raise RuntimeError(
                f"Unexpected size for {url}: got {total}, expected "
                f"{expected_bytes if expected_bytes is not None else '100..100000 bytes'}"
            )
        temporary.replace(path)
        digest_hex = digest.hexdigest()
    else:
        digest_hex = sha256_file(path)
    try:
        display_path = str(path.resolve().relative_to(ROOT.resolve()))
    except ValueError:
        display_path = str(path.resolve())
    return {
        "url": url,
        "path": display_path,
        "file_size_bytes": path.stat().st_size,
        "sha256": digest_hex,
        "size_verified": size_is_valid(path.stat().st_size),
    }


def parse_pds3_label_text(text: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in text.splitlines():
        line = line.split("/*", 1)[0].strip()
        if "=" not in line or line.upper().startswith("OBJECT") or line.upper().startswith("END_OBJECT"):
            continue
        key, value = line.split("=", 1)
        key = key.strip().upper()
        value = value.strip().strip('"').strip()
        if key:
            values[key] = value
    return values


def read_attached_pds3_label(path: Path, maximum_bytes: int = 1_048_576) -> tuple[str, dict[str, str]]:
    with path.open("rb") as stream:
        raw = stream.read(maximum_bytes)
    marker = re.search(rb"(?m)^END\s*(?:\r?\n|$)", raw)
    if not marker:
        raise ValueError("Attached PDS3 label terminator END not found within the first MiB")
    text = raw[:marker.end()].decode("ascii", errors="strict")
    return text, parse_pds3_label_text(text)


def parse_pds3_number(value: str | None, fallback: float | None = None) -> float | None:
    if value is None:
        return fallback
    match = re.match(r"\s*([-+]?\d+(?:\.\d*)?(?:[Ee][-+]?\d+)?)", value)
    return float(match.group(1)) if match else fallback


def mola_dtype(label: dict[str, str]) -> np.dtype:
    bits = int(label["SAMPLE_BITS"])
    sample_type = label["SAMPLE_TYPE"].upper()
    if bits == 16 and sample_type in ("MSB_INTEGER", "SUN_INTEGER"):
        return np.dtype(">i2")
    if bits == 8 and sample_type == "MSB_INTEGER":
        return np.dtype("i1")
    if bits == 8 and sample_type in ("UNSIGNED_INTEGER", "UNSIGNED_BYTE"):
        return np.dtype("u1")
    if bits == 8 and sample_type == "MSB_UNSIGNED_INTEGER":
        return np.dtype("u1")
    raise ValueError(f"Unsupported MOLA sample type/bit size: {sample_type}/{bits}")


def parse_mola_label(path: Path, expected_lines: int, expected_samples: int) -> dict[str, Any]:
    _, label = read_attached_pds3_label(path)
    if "LINES" not in label or "LINE_SAMPLES" not in label:
        raise ValueError(f"Incomplete PDS3 label: {path}")
    lines = int(label["LINES"])
    samples = int(label["LINE_SAMPLES"])
    if (lines, samples) != (expected_lines, expected_samples):
        raise ValueError(
            f"Unexpected MOLA raster dimensions {lines}×{samples} in {path}; "
            f"expected {expected_lines}×{expected_samples}"
        )
    offset = 0
    pointer = label.get("^IMAGE")
    if pointer:
        integer = re.match(r"\s*(\d+)", pointer)
        if integer and "RECORD_BYTES" in label:
            offset = (int(integer.group(1)) - 1) * int(label["RECORD_BYTES"])
    dtype = mola_dtype(label)
    scaling = parse_pds3_number(label.get("SCALING_FACTOR"), 1.0)
    add_offset = parse_pds3_number(label.get("OFFSET"), 0.0)
    return {
        "label": label,
        "lines": lines,
        "samples": samples,
        "dtype": dtype,
        "data_offset_bytes": offset,
        "scaling_factor": float(scaling or 1.0),
        "offset": float(add_offset or 0.0),
        "sample_type": label["SAMPLE_TYPE"],
        "sample_bits": int(label["SAMPLE_BITS"]),
    }


def geographic_crs(radius_km: float):
    from rasterio.crs import CRS
    return CRS.from_proj4(
        f"+proj=longlat +R={radius_km * 1000:.3f} +no_defs +type=crs"
    )


def compute_metrics(reference: np.ndarray, comparison: np.ndarray) -> dict[str, Any]:
    mask = (
        np.isfinite(reference) & np.isfinite(comparison)
        & (np.abs(reference) < 100_000) & (np.abs(comparison) < 100_000)
        & (reference != NODATA_FLOAT) & (comparison != NODATA_FLOAT)
    )
    a = reference[mask].astype(np.float64)
    b = comparison[mask].astype(np.float64)
    if a.size == 0:
        return {
            "paired_cell_count": 0,
            "bias_dtm_minus_mola_m": None,
            "mae_m": None,
            "rmse_m": None,
            "pearson_r": None,
            "spearman_rho": None,
            "note": "No valid observed MOLA / HiRISE mean-elevation pairs.",
        }
    difference = b - a
    pearson = pearsonr(a, b) if a.size >= 3 and np.std(a) > 0 and np.std(b) > 0 else None
    spearman = spearmanr(a, b) if a.size >= 3 else None
    return {
        "paired_cell_count": int(a.size),
        "bias_dtm_minus_mola_m": round(float(np.mean(difference)), 4),
        "mae_m": round(float(np.mean(np.abs(difference))), 4),
        "rmse_m": round(float(np.sqrt(np.mean(difference ** 2))), 4),
        "pearson_r": round(float(pearson.statistic), 6) if pearson else None,
        "spearman_rho": round(float(spearman.statistic), 6) if spearman else None,
        "note": (
            "Coarse-grid comparison of 1.01 m HiRISE DTM area-mean elevation against "
            "observed MOLA 64 ppd cell elevation. It is not independent truth validation "
            "and is sensitive to datum, grid support, DTM/MOLA registration and MOLA sampling."
        ),
    }


def mola_count_threshold_sensitivity(
    mola_elevation: np.ndarray,
    dtm_elevation: np.ndarray,
    observation_counts: np.ndarray,
    paired_valid: np.ndarray,
    thresholds: tuple[int, ...] = (1, 2, 3, 5, 10),
) -> dict[str, Any]:
    """Check how paired elevation differences change as MOLA count support rises."""
    valid_counts = observation_counts[paired_valid].astype(np.int64)
    if valid_counts.size:
        unique, frequencies = np.unique(valid_counts, return_counts=True)
        histogram = {str(int(count)): int(freq) for count, freq in zip(unique, frequencies)}
        count_summary = {
            "minimum": int(np.min(valid_counts)),
            "median": float(np.median(valid_counts)),
            "maximum": int(np.max(valid_counts)),
        }
    else:
        histogram = {}
        count_summary = {"minimum": None, "median": None, "maximum": None}

    trials = []
    for threshold in thresholds:
        if threshold < 1:
            raise ValueError("MOLA count thresholds must be positive integers")
        selected = paired_valid & (observation_counts >= threshold)
        result = compute_metrics(
            np.where(selected, mola_elevation, np.nan),
            np.where(selected, dtm_elevation, np.nan),
        )
        trials.append({
            "minimum_mola_observation_count": int(threshold),
            **result,
        })
    return {
        "paired_mola_observation_count_distribution": histogram,
        "paired_mola_observation_count_summary": count_summary,
        "threshold_trials": trials,
        "interpretation": (
            "This is a support-sensitivity diagnostic, not a correction for MOLA sampling "
            "bias or a measurement-uncertainty model. Thresholding changes the spatial "
            "sample and can reduce coverage substantially."
        ),
    }


def summarize_hirise_local(dtm_path: Path) -> tuple[dict[str, Any], np.ndarray, Affine, Any, tuple[float, float, float, float]]:
    with rasterio.open(dtm_path) as ds:
        if ds.count != 1 or ds.width != DTM_EXPECTED_COLS or ds.height != DTM_EXPECTED_ROWS:
            raise ValueError(
                f"Unexpected HiRISE raster dimensions: {ds.width}×{ds.height} bands={ds.count}"
            )
        if ds.crs is None:
            raise ValueError("GDAL PDS driver did not expose a map projection for the attached label")
        bounds_geo = transform_bounds(
            ds.crs,
            geographic_crs(MARS_A_RADIUS_KM),
            *ds.bounds,
            densify_pts=21,
        )
        min_lon, min_lat, max_lon, max_lat = bounds_geo
        if min_lon < 0:
            min_lon, max_lon = min_lon % 360.0, max_lon % 360.0
        if not (0 <= min_lon < max_lon <= 180 and 0 < min_lat < max_lat < 90):
            raise ValueError(f"HiRISE DTM fell outside expected MOLA north/east tile: {bounds_geo}")

        x_res = abs(float(ds.res[0]))
        y_res = abs(float(ds.res[1]))
        if not (0.8 <= x_res <= 1.3 and 0.8 <= y_res <= 1.3):
            raise ValueError(f"Unexpected HiRISE native pixel scale: {ds.res}")

        out_width = max(1, int(math.ceil((ds.bounds.right - ds.bounds.left) / DTM_ANALYSIS_RESOLUTION_M)))
        out_height = max(1, int(math.ceil((ds.bounds.top - ds.bounds.bottom) / DTM_ANALYSIS_RESOLUTION_M)))
        coarse_transform = ds.transform * Affine.scale(ds.width / out_width, ds.height / out_height)
        coarse = np.full((out_height, out_width), NODATA_FLOAT, dtype=np.float32)
        source_nodata = ds.nodata
        if source_nodata is None:
            source_nodata = -3.4028227e38
        reproject(
            source=rasterio.band(ds, 1),
            destination=coarse,
            src_transform=ds.transform,
            src_crs=ds.crs,
            src_nodata=source_nodata,
            dst_transform=coarse_transform,
            dst_crs=ds.crs,
            dst_nodata=NODATA_FLOAT,
            resampling=Resampling.average,
            num_threads=2,
        )

    valid = np.isfinite(coarse) & (coarse != NODATA_FLOAT) & (np.abs(coarse) < 100_000)
    z = coarse.astype(np.float64)
    z[~valid] = np.nan
    dx = abs(float(coarse_transform.a))
    dy = abs(float(coarse_transform.e))
    gy, gx = np.gradient(z, dy, dx)
    slope = np.degrees(np.arctan(np.sqrt(gx * gx + gy * gy)))
    slope_values = slope[np.isfinite(slope)]
    max3 = maximum_filter(np.where(valid, z, -np.inf), size=3, mode="nearest")
    min3 = minimum_filter(np.where(valid, z, np.inf), size=3, mode="nearest")
    complete3 = minimum_filter(valid.astype(np.uint8), size=3, mode="constant", cval=0) == 1
    relief = (max3 - min3)[complete3]

    summary = {
        "native_raster": {
            "width_px": DTM_EXPECTED_COLS,
            "height_px": DTM_EXPECTED_ROWS,
            "native_pixel_scale_m": [round(x_res, 5), round(y_res, 5)],
            "bounds_source_crs": [float(x) for x in ds.bounds],
            "bounds_mars_east_lon_north_lat_deg": [float(x) for x in bounds_geo],
            "crs_wkt": ds.crs.to_wkt(),
            "nodata_value": ds.nodata,
        },
        "coarse_analysis": {
            "purpose": "regional morphology descriptors at ~10 m support, not sub-metre hazard certification",
            "pixel_size_m": [round(dx, 4), round(dy, 4)],
            "rows": out_height,
            "columns": out_width,
            "valid_coverage_pct": round(float(valid.mean() * 100.0), 4),
            "valid_cell_count": int(valid.sum()),
            "elevation_m": {
                "median": round(float(np.nanmedian(z)), 4),
                "p10": round(float(np.nanpercentile(z, 10)), 4),
                "p90": round(float(np.nanpercentile(z, 90)), 4),
                "minimum": round(float(np.nanmin(z)), 4),
                "maximum": round(float(np.nanmax(z)), 4),
            },
            "slope_deg": {
                "valid_gradient_cell_count": int(slope_values.size),
                "median": round(float(np.median(slope_values)), 4),
                "p90": round(float(np.percentile(slope_values, 90)), 4),
                "p95": round(float(np.percentile(slope_values, 95)), 4),
                "maximum": round(float(np.max(slope_values)), 4),
            },
            "local_relief_3x3": {
                "window_footprint_m_approx": round(3 * max(dx, dy), 3),
                "valid_window_count": int(relief.size),
                "median_m": round(float(np.median(relief)), 4) if relief.size else None,
                "p90_m": round(float(np.percentile(relief, 90)), 4) if relief.size else None,
                "p95_m": round(float(np.percentile(relief, 95)), 4) if relief.size else None,
            },
        },
    }
    return summary, coarse, coarse_transform, ds.crs, bounds_geo


def mola_window_indices(bounds_geo: tuple[float, float, float, float]) -> tuple[int, int, int, int]:
    min_lon, min_lat, max_lon, max_lat = bounds_geo
    row_start = max(0, int(math.floor((90.0 - max_lat) * MOLA_PPD)))
    row_end = min(MOLA_ROWS, int(math.ceil((90.0 - min_lat) * MOLA_PPD)))
    col_start = max(0, int(math.floor(min_lon * MOLA_PPD)))
    col_end = min(MOLA_COLS, int(math.ceil(max_lon * MOLA_PPD)))
    if row_end <= row_start or col_end <= col_start:
        raise ValueError(f"Invalid MOLA window for DTM bounds: {bounds_geo}")
    return row_start, row_end, col_start, col_end


def compare_with_mola(
    dtm_path: Path,
    bounds_geo: tuple[float, float, float, float],
    topography_path: Path,
    counts_path: Path,
    topography_info: dict[str, Any],
    counts_info: dict[str, Any],
) -> dict[str, Any]:
    row_start, row_end, col_start, col_end = mola_window_indices(bounds_geo)
    row_count = row_end - row_start
    col_count = col_end - col_start

    topography = np.memmap(
        topography_path,
        dtype=topography_info["dtype"],
        mode="r",
        offset=topography_info["data_offset_bytes"],
        shape=(MOLA_ROWS, MOLA_COLS),
    )
    counts = np.memmap(
        counts_path,
        dtype=counts_info["dtype"],
        mode="r",
        offset=counts_info["data_offset_bytes"],
        shape=(MOLA_ROWS, MOLA_COLS),
    )
    raw_z = np.asarray(topography[row_start:row_end, col_start:col_end], dtype=np.float64)
    raw_count = np.asarray(counts[row_start:row_end, col_start:col_end])
    mola_z = raw_z * topography_info["scaling_factor"] + topography_info["offset"]
    observed = raw_count > 0
    if topography_info["label"].get("MISSING_CONSTANT"):
        missing = parse_pds3_number(topography_info["label"]["MISSING_CONSTANT"])
        if missing is not None:
            observed &= raw_z != missing

    transform = Affine(
        1.0 / MOLA_PPD, 0, col_start / MOLA_PPD,
        0, -1.0 / MOLA_PPD, 90.0 - row_start / MOLA_PPD,
    )
    dst = np.full((row_count, col_count), NODATA_FLOAT, dtype=np.float32)
    with rasterio.open(dtm_path) as ds:
        reproject(
            source=rasterio.band(ds, 1),
            destination=dst,
            src_transform=ds.transform,
            src_crs=ds.crs,
            src_nodata=ds.nodata if ds.nodata is not None else -3.4028227e38,
            dst_transform=transform,
            dst_crs=geographic_crs(MARS_A_RADIUS_KM),
            dst_nodata=NODATA_FLOAT,
            resampling=Resampling.average,
            num_threads=2,
        )
    dtm_valid = np.isfinite(dst) & (dst != NODATA_FLOAT) & (np.abs(dst) < 100_000)
    mola_valid = observed & np.isfinite(mola_z) & (np.abs(mola_z) < 100_000)
    paired = dtm_valid & mola_valid
    metric = compute_metrics(
        np.where(paired, mola_z, np.nan),
        np.where(paired, dst, np.nan),
    )
    count_sensitivity = mola_count_threshold_sensitivity(
        mola_z, dst, raw_count, paired
    )

    return {
        "mola_product": {
            "product": "MGS MOLA MEGDR 64 pixels per degree",
            "topography_file": MOLA_FILES["topography"]["img"],
            "counts_file": MOLA_FILES["counts"]["img"],
            "grid_pixels_per_degree": MOLA_PPD,
            "equatorial_pixel_scale_km": 0.926,
            "grid_window": {
                "row_start": row_start,
                "row_end_exclusive": row_end,
                "column_start": col_start,
                "column_end_exclusive": col_end,
                "rows": row_count,
                "columns": col_count,
                "bounds_lon_lat_deg": [
                    col_start / MOLA_PPD,
                    90.0 - row_end / MOLA_PPD,
                    col_end / MOLA_PPD,
                    90.0 - row_start / MOLA_PPD,
                ],
            },
            "observed_count_cells": int(observed.sum()),
            "observed_count_coverage_pct": round(float(observed.mean() * 100.0), 4),
            "paired_DTM_MOLA_cells": int(paired.sum()),
            "paired_coverage_of_local_MOLA_window_pct": round(float(paired.mean() * 100.0), 4),
            "topography_sample_type": topography_info["sample_type"],
            "counts_sample_type": counts_info["sample_type"],
            "topography_scaling_factor": topography_info["scaling_factor"],
            "topography_offset": topography_info["offset"],
        },
        "paired_elevation_comparison": metric,
        "mola_observation_count_sensitivity": count_sensitivity,
        "paired_cell_table": [
            {
                "row": int(row_start + row),
                "column": int(col_start + col),
                "latitude_cell_center_deg": round(90.0 - (row_start + row + 0.5) / MOLA_PPD, 6),
                "longitude_cell_center_east_deg": round((col_start + col + 0.5) / MOLA_PPD, 6),
                "mola_elevation_m": round(float(mola_z[row, col]), 4),
                "hirise_mean_elevation_m": round(float(dst[row, col]), 4),
                "mola_observation_count": int(raw_count[row, col]),
                "paired_valid": bool(paired[row, col]),
            }
            for row in range(row_count)
            for col in range(col_count)
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force-download", action="store_true")
    args = parser.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)

    artifacts = {}
    dtm_path = RAW / f"{DTM_ID}.IMG"
    artifacts["hirise_dtm"] = download_file(DTM_URL, dtm_path, DTM_EXPECTED_BYTES)

    label_text, label = read_attached_pds3_label(dtm_path)
    for key, expected in {
        "PRODUCT_ID": DTM_ID,
        "LINE_SAMPLES": str(DTM_EXPECTED_COLS),
        "LINES": str(DTM_EXPECTED_ROWS),
        "SAMPLE_TYPE": "PC_REAL",
        "SAMPLE_BITS": "32",
    }.items():
        if label.get(key) != expected:
            raise ValueError(f"HiRISE attached PDS label mismatch for {key}: {label.get(key)}")
    artifacts["hirise_label"] = {
        "embedded_label_sha256": hashlib.sha256(label_text.encode("ascii")).hexdigest(),
        "product_id": label.get("PRODUCT_ID"),
        "map_projection_type": label.get("MAP_PROJECTION_TYPE"),
        "map_scale_m_per_pixel": parse_pds3_number(label.get("MAP_SCALE")),
        "map_resolution_pixels_per_degree": parse_pds3_number(label.get("MAP_RESOLUTION")),
        "center_latitude_deg": parse_pds3_number(label.get("CENTER_LATITUDE")),
        "center_longitude_east_deg": parse_pds3_number(label.get("CENTER_LONGITUDE")),
        "minimum_latitude_deg": parse_pds3_number(label.get("MINIMUM_LATITUDE")),
        "maximum_latitude_deg": parse_pds3_number(label.get("MAXIMUM_LATITUDE")),
        "westernmost_longitude_deg": parse_pds3_number(label.get("WESTERNMOST_LONGITUDE")),
        "easternmost_longitude_deg": parse_pds3_number(label.get("EASTERNMOST_LONGITUDE")),
        "sample_bits": int(label.get("SAMPLE_BITS", 0)),
        "sample_type": label.get("SAMPLE_TYPE"),
        "data_set_id": label.get("DATA_SET_ID"),
    }

    mola_paths = {}
    mola_infos = {}
    for kind, metadata in MOLA_FILES.items():
        for extension in ("lbl", "img"):
            name = metadata[extension]
            url = f"{MOLA_BASE}/{name}"
            expected = None if extension == "lbl" else metadata["expected_bytes"]
            path = RAW / name
            artifacts[f"mola_{kind}_{extension}"] = download_file(url, path, expected)
            mola_paths[f"{kind}_{extension}"] = path
        if kind == "topography":
            info = parse_mola_label(
                mola_paths["topography_lbl"], MOLA_ROWS, MOLA_COLS
            )
            expected_dtype_bytes = info["lines"] * info["samples"] * info["dtype"].itemsize
            if mola_paths["topography_img"].stat().st_size - info["data_offset_bytes"] != expected_dtype_bytes:
                raise ValueError("MOLA topography raster size does not match its PDS label")
            mola_infos["topography"] = info
        else:
            info = parse_mola_label(
                mola_paths["counts_lbl"], MOLA_ROWS, MOLA_COLS
            )
            expected_dtype_bytes = info["lines"] * info["samples"] * info["dtype"].itemsize
            if mola_paths["counts_img"].stat().st_size - info["data_offset_bytes"] != expected_dtype_bytes:
                raise ValueError("MOLA counts raster size does not match its PDS label")
            mola_infos["counts"] = info

    local_summary, coarse, coarse_transform, source_crs, bounds_geo = summarize_hirise_local(dtm_path)
    mola_pair = compare_with_mola(
        dtm_path,
        bounds_geo,
        mola_paths["topography_img"],
        mola_paths["counts_img"],
        mola_infos["topography"],
        mola_infos["counts"],
    )

    report = {
        "schema_version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "status": "processed_local_dtm_with_co_located_mola_context",
        "study_area": {
            "name": "Nili Patera moving-dune HiRISE DTM local footprint",
            "dtm_product_id": DTM_ID,
            "latitude_bounds_deg": [
                local_summary["native_raster"]["bounds_mars_east_lon_north_lat_deg"][1],
                local_summary["native_raster"]["bounds_mars_east_lon_north_lat_deg"][3],
            ],
            "longitude_east_bounds_deg": [
                local_summary["native_raster"]["bounds_mars_east_lon_north_lat_deg"][0],
                local_summary["native_raster"]["bounds_mars_east_lon_north_lat_deg"][2],
            ],
            "relationship_to_original_mola_aoi": (
                "This HiRISE DTM's PDS-label bounding box does not intersect the original MOLA comparison AOI. "
                "The MOLA values below are extracted from the matching DTM footprint as a separate local nested study."
            ),
        },
        "source_artifacts": artifacts,
        "hirise_dtm": local_summary,
        "mola_64ppd_co_located_context": mola_pair,
        "interpretation": {
            "scope": "A paired local-resolution morphology and coarse MOLA comparison for one HiRISE dune-field DTM; separate from the original MOLA core comparison AOI.",
            "not_independent_validation": "HiRISE and MOLA are distinct instruments/products, but elevation differences remain affected by vertical datum, temporal surface change, spatial support, interpolation, georeferencing and registration.",
            "not_rover_suitability": "The 10 m slope/relief descriptors are not a mobility assessment and do not include boulder hazards, strength, bearing, traction, wheel interaction or vehicle limits.",
            "no_global_inference": "This local dune-field sample cannot be extrapolated to all of Nili Patera, Mars, or the global analog candidate ranking.",
        },
        "limitations": [
            "The DTM covers only the moving-dune footprint and is adjacent to, not inside, the original MOLA comparison AOI.",
            "The co-located MOLA 64 ppd footprint is about 0.926 km at the equator; local east-west resolution is latitude-dependent.",
            "The MOLA count layer is used to distinguish observed from zero-observation cells; no-observation or interpolated values are excluded from paired metrics.",
            "DTM aggregation to MOLA cells uses area averaging; the source grid support is not identical to MOLA's binned laser-altimetry sampling.",
            "The DTM is processed at ~10 m for slope/relief summaries to control memory; reported statistics are not native 1 m hazards.",
            "Temporal changes in moving dunes can create real elevation differences between image acquisition epochs.",
            "No uncertainty propagation, stereo matching QA propagation or MOLA crossover-error propagation is included.",
            "The raster and label are checked for file size and dimensions, but no independent control-point registration has been performed.",
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": report["status"],
        "DTM_shape": [DTM_EXPECTED_ROWS, DTM_EXPECTED_COLS],
        "native_scale_m": local_summary["native_raster"]["native_pixel_scale_m"],
        "coarse_10m_slope_p90_deg": local_summary["coarse_analysis"]["slope_deg"]["p90"],
        "MOLA_paired_cells": mola_pair["paired_elevation_comparison"]["paired_cell_count"],
        "MOLA_bias_m": mola_pair["paired_elevation_comparison"]["bias_dtm_minus_mola_m"],
        "report_bytes": OUTPUT.stat().st_size,
    }, indent=2))


if __name__ == "__main__":
    main()
