#!/usr/bin/env python3
"""Process selected USGS CTX DTM COGs over the original Nili Patera MOLA AOI.

The source DTMs are read remotely via GDAL /vsicurl windows. This script does
not persist or commit full COG rasters. It reports regional descriptors,
source QA/control metadata, and area-mean CTX-vs-observed-MOLA comparisons.
The CTX products are MOLA-controlled, so this is cross-product consistency,
not independent elevation truth or rover-safety validation.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
import rasterio
from rasterio import Affine
from rasterio.features import geometry_mask, geometry_window
from rasterio.warp import Resampling, reproject, transform_bounds, transform_geom
import requests

from scripts.process_nili_patera_hirise_dtm import (
    MOLA_BASE,
    MOLA_COLS,
    MOLA_FILES,
    MOLA_PPD,
    MOLA_ROWS,
    RAW as MOLA_RAW,
    MARS_A_RADIUS_KM,
    NODATA_FLOAT,
    compute_metrics,
    download_file,
    geographic_crs,
    mola_count_threshold_sensitivity,
    parse_mola_label,
)

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DISCOVERY = ROOT / "data/mars/nili_patera_ctx_dtm_discovery.json"
DEFAULT_OUTPUT = ROOT / "data/mars/nili_patera_ctx_dtm_processed.json"
CACHE = ROOT / "data/raw/mars/nili_ctx"
AOI = [66.74385693018546, 8.646940927128272, 67.25614306981454, 9.153059072871729]
AOI_NAME = "Original Nili Patera / Syrtis Major MOLA comparison window"
DEFAULT_PRODUCT_COUNT = 2
COARSE_SUPPORT_M = 80.0
ASSET_TEXT_LIMIT_BYTES = 50 * 1024 * 1024
CSV_ROW_LIMIT = 2_000_000
ALLOWED_ASSET_HOSTS = {"astrogeo-ard.s3-us-west-2.amazonaws.com"}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def overlap_fraction(bbox: list[float], aoi: list[float] = AOI) -> float:
    """Spherical-area approximation for a small Mars longitude/latitude box."""
    if len(bbox) != 4 or len(aoi) != 4:
        raise ValueError("bbox and AOI must be [west, south, east, north]")
    west = max(float(bbox[0]), float(aoi[0]))
    south = max(float(bbox[1]), float(aoi[1]))
    east = min(float(bbox[2]), float(aoi[2]))
    north = min(float(bbox[3]), float(aoi[3]))
    if east <= west or north <= south:
        return 0.0
    denom = (float(aoi[2]) - float(aoi[0])) * (
        math.sin(math.radians(float(aoi[3]))) - math.sin(math.radians(float(aoi[1])))
    )
    if denom <= 0:
        raise ValueError("AOI has non-positive spherical area")
    numer = (east - west) * (
        math.sin(math.radians(north)) - math.sin(math.radians(south))
    )
    return max(0.0, min(1.0, numer / denom))


def select_core_products(
    discovery: dict[str, Any],
    max_products: int = DEFAULT_PRODUCT_COUNT,
) -> list[dict[str, Any]]:
    if max_products < 1:
        raise ValueError("max_products must be positive")
    if discovery.get("interpretation", {}).get("status") != "catalogue_complete_for_both_queries":
        raise ValueError("CTX catalogue discovery is not complete for both query envelopes")
    items = discovery.get("items")
    if not isinstance(items, list):
        raise ValueError("CTX discovery report has no items array")
    candidates = []
    for item in items:
        if not isinstance(item, dict) or item.get("original_mola_aoi_stac_intersection") is not True:
            continue
        assets = item.get("assets")
        bbox = item.get("bbox")
        if not isinstance(assets, dict) or not isinstance(assets.get("dtm"), dict):
            continue
        if not isinstance(bbox, list) or len(bbox) != 4:
            continue
        candidates.append({
            **item,
            "aoi_bbox_overlap_fraction": overlap_fraction(bbox),
        })
    candidates.sort(key=lambda row: (-row["aoi_bbox_overlap_fraction"], str(row.get("id", ""))))
    return candidates[:max_products]


def trusted_asset_href(item: dict[str, Any], key: str) -> str:
    asset = item.get("assets", {}).get(key)
    if not isinstance(asset, dict) or not isinstance(asset.get("href"), str):
        raise ValueError(f"CTX item {item.get('id')} has no {key} asset href")
    href = asset["href"]
    parsed = urlparse(href)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_ASSET_HOSTS:
        raise ValueError(f"Refusing CTX asset outside verified USGS asset host: {href}")
    return href


def fetch_text_asset(
    session: requests.Session,
    href: str,
    *,
    limit_bytes: int = ASSET_TEXT_LIMIT_BYTES,
) -> dict[str, Any]:
    parsed = urlparse(href)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_ASSET_HOSTS:
        raise ValueError(f"Refusing text asset outside verified USGS host: {href}")
    response = session.get(href, stream=True, timeout=(20, 120))
    try:
        response.raise_for_status()
        content_length = response.headers.get("Content-Length")
        if content_length and int(content_length) > limit_bytes:
            raise ValueError(f"Text asset exceeds {limit_bytes} byte safety limit: {href}")
        buffer = bytearray()
        for chunk in response.iter_content(chunk_size=65536):
            if not chunk:
                continue
            buffer.extend(chunk)
            if len(buffer) > limit_bytes:
                raise ValueError(f"Text asset exceeded {limit_bytes} byte safety limit: {href}")
        raw = bytes(buffer)
        text = raw.decode("utf-8-sig", errors="replace")
        return {
            "url": href,
            "final_url": response.url,
            "http_status": response.status_code,
            "content_type": response.headers.get("Content-Type"),
            "content_length_header": content_length,
            "bytes_read": len(raw),
            "sha256": sha256_bytes(raw),
            "text": text,
        }
    finally:
        response.close()


def qa_numeric_summary(report: dict[str, Any]) -> dict[str, float | None]:
    """Extract published QA summary values while retaining their original text."""
    values = report.get("key_values", {})
    aliases = {
        "maximum_difference_m": ("Max difference", "Maximum difference"),
        "minimum_difference_m": ("Min difference", "Minimum difference"),
        "mean_difference_m": ("Mean difference",),
        "median_difference_m": ("Median difference",),
        "standard_deviation_difference_m": ("StdDev of difference", "Standard deviation of difference"),
    }
    output: dict[str, float | None] = {}
    for output_key, keys in aliases.items():
        raw = next((values.get(key) for key in keys if values.get(key) is not None), None)
        match = re.search(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][-+]?\d+)?", str(raw)) if raw is not None else None
        output[output_key] = float(match.group(0)) if match else None
    return output


PROJECT_QA_REVIEW_FLAG_M = 50.0


def classify_published_qa(summary: dict[str, Any]) -> dict[str, Any]:
    """Flag large published CTX–MOLA discrepancies for human review.

    USGS guidance is qualitative: a few-metre differences generally indicate
    good agreement, while many tens to hundreds of metres in mean/median/stddev
    can indicate a large-scale DTM quality issue. The 50 m flag below is an
    ANALOG-X triage threshold, not an official USGS acceptance criterion.
    """
    keys = (
        "mean_difference_m",
        "median_difference_m",
        "standard_deviation_difference_m",
    )
    values: dict[str, float] = {}
    missing = []
    for key in keys:
        value = summary.get(key)
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(float(value))
        ):
            missing.append(key)
        else:
            values[key] = float(value)

    if missing:
        return {
            "status": "not_assessable_missing_provider_qa_metrics",
            "project_triage_flag_m": PROJECT_QA_REVIEW_FLAG_M,
            "missing_metrics": missing,
            "reasons": [],
            "official_usgs_numeric_acceptance_threshold": None,
            "note": "Missing provider QA values prevent this triage screen; this is not a pass.",
        }

    reasons = []
    for key in ("mean_difference_m", "median_difference_m"):
        if abs(values[key]) >= PROJECT_QA_REVIEW_FLAG_M:
            reasons.append(
                f"absolute_{key}_at_or_above_{PROJECT_QA_REVIEW_FLAG_M:g}m"
            )
    if values["standard_deviation_difference_m"] >= PROJECT_QA_REVIEW_FLAG_M:
        reasons.append(
            f"standard_deviation_difference_at_or_above_{PROJECT_QA_REVIEW_FLAG_M:g}m"
        )

    flagged = bool(reasons)
    return {
        "status": (
            "large_difference_review_required"
            if flagged else "no_project_triage_flag_not_a_quality_pass"
        ),
        "project_triage_flag_m": PROJECT_QA_REVIEW_FLAG_M,
        "absolute_mean_difference_m": round(abs(values["mean_difference_m"]), 4),
        "absolute_median_difference_m": round(abs(values["median_difference_m"]), 4),
        "standard_deviation_difference_m": round(values["standard_deviation_difference_m"], 4),
        "reasons": reasons,
        "official_usgs_numeric_acceptance_threshold": None,
        "note": (
            "The 50 m threshold is an ANALOG-X triage flag informed by USGS qualitative "
            "guidance; it is not a USGS pass/fail threshold. A flag requires review of "
            "vertical reference, registration, control data and local artifacts. "
            "Absence of a flag is not product acceptance or independent validation."
        ),
    }


def summarize_bias_removed_residuals(
    reference: np.ndarray,
    candidate: np.ndarray,
) -> dict[str, Any]:
    """Separate a single constant mean offset from residual spread, descriptively."""
    ref = np.asarray(reference, dtype=np.float64)
    cand = np.asarray(candidate, dtype=np.float64)
    if ref.shape != cand.shape:
        raise ValueError("Reference and candidate arrays must have identical shapes")
    valid = np.isfinite(ref) & np.isfinite(cand)
    if not valid.any():
        return {
            "status": "no_paired_finite_values",
            "mean_bias_m": None,
            "rmse_after_mean_bias_removal_m": None,
            "paired_count": 0,
        }
    difference = cand[valid] - ref[valid]
    bias = float(np.mean(difference))
    residual = difference - bias
    return {
        "status": "descriptive_constant_bias_decomposition_only",
        "mean_bias_m": round(bias, 4),
        "rmse_after_mean_bias_removal_m": round(
            float(np.sqrt(np.mean(np.square(residual)))), 4
        ),
        "paired_count": int(difference.size),
        "interpretation": (
            "The residual spread is calculated after subtracting one sample-wide mean "
            "offset for diagnosis only. It is not a corrected DTM, datum transformation, "
            "uncertainty bound, independent validation or product acceptance."
        ),
    }


def summarize_spatial_block_residuals(
    reference: np.ndarray,
    candidate: np.ndarray,
    paired_mask: np.ndarray,
    *,
    block_rows: int = 3,
    block_columns: int = 3,
    minimum_pairs_per_block: int = 5,
) -> dict[str, Any]:
    """Summarize CTX-minus-MOLA residuals in fixed AOI grid blocks.

    Blocks partition the existing MOLA AOI grid and use only cells in the
    supplied paired mask. The output is a spatial diagnostic of the observed
    cross-product offset, not a correction, uncertainty estimate or validation.
    """
    ref = np.asarray(reference, dtype=np.float64)
    cand = np.asarray(candidate, dtype=np.float64)
    mask = np.asarray(paired_mask, dtype=bool)
    if ref.shape != cand.shape or ref.shape != mask.shape:
        raise ValueError("Reference, candidate and paired mask must have identical shapes")
    if block_rows < 1 or block_columns < 1:
        raise ValueError("Spatial block dimensions must be positive")
    if minimum_pairs_per_block < 1:
        raise ValueError("minimum_pairs_per_block must be positive")
    height, width = ref.shape
    if block_rows > height or block_columns > width:
        raise ValueError("Spatial block grid cannot exceed the AOI raster dimensions")

    valid = mask & np.isfinite(ref) & np.isfinite(cand)
    row_groups = np.array_split(np.arange(height), block_rows)
    col_groups = np.array_split(np.arange(width), block_columns)
    blocks: list[dict[str, Any]] = []
    for row_index, row_ids in enumerate(row_groups):
        for col_index, col_ids in enumerate(col_groups):
            r0, r1 = int(row_ids[0]), int(row_ids[-1]) + 1
            c0, c1 = int(col_ids[0]), int(col_ids[-1]) + 1
            local_mask = valid[r0:r1, c0:c1]
            count = int(local_mask.sum())
            block: dict[str, Any] = {
                "block_row": row_index,
                "block_column": col_index,
                "row_start_inclusive": r0,
                "row_end_exclusive": r1,
                "column_start_inclusive": c0,
                "column_end_exclusive": c1,
                "paired_cell_count": count,
                "grid_cell_count": int(local_mask.size),
                "paired_cell_coverage_pct": round(count / max(local_mask.size, 1) * 100.0, 4),
            }
            if count < minimum_pairs_per_block:
                block.update({
                    "status": "insufficient_paired_cells_for_block_summary",
                    "minimum_pairs_required": minimum_pairs_per_block,
                    "bias_dtm_minus_mola_m": None,
                    "median_difference_m": None,
                    "mae_m": None,
                    "rmse_m": None,
                    "difference_stddev_m": None,
                })
            else:
                difference = cand[r0:r1, c0:c1][local_mask] - ref[r0:r1, c0:c1][local_mask]
                block.update({
                    "status": "computed_descriptive_block_summary",
                    "bias_dtm_minus_mola_m": round(float(np.mean(difference)), 4),
                    "median_difference_m": round(float(np.median(difference)), 4),
                    "mae_m": round(float(np.mean(np.abs(difference))), 4),
                    "rmse_m": round(float(np.sqrt(np.mean(np.square(difference)))), 4),
                    "difference_stddev_m": round(float(np.std(difference)), 4),
                })
            blocks.append(block)

    usable = [row for row in blocks if row["status"] == "computed_descriptive_block_summary"]
    biases = [float(row["bias_dtm_minus_mola_m"]) for row in usable]
    return {
        "status": (
            "computed_spatial_block_bias_diagnostic_only"
            if usable else "insufficient_paired_support_for_spatial_block_diagnostic"
        ),
        "method": (
            "Partition the original MOLA AOI raster grid into a regular "
            f"{block_rows}x{block_columns} array of row/column blocks. Summarize "
            "CTX area-mean minus positive-count MOLA-cell differences only where "
            "the original paired mask is true."
        ),
        "block_grid": [block_rows, block_columns],
        "minimum_pairs_per_block": minimum_pairs_per_block,
        "total_paired_cells": int(valid.sum()),
        "blocks_total": len(blocks),
        "blocks_with_summaries": len(usable),
        "block_bias_range_m": (
            {
                "minimum": round(min(biases), 4),
                "maximum": round(max(biases), 4),
                "span": round(max(biases) - min(biases), 4),
            }
            if biases else None
        ),
        "blocks": blocks,
        "limitations": [
            "This describes spatial variation in the observed CTX–MOLA cross-product difference; it does not identify its cause.",
            "The selected CTX DTMs are MOLA-controlled. These block summaries are not independent validation.",
            "Block standard deviation is within-block sample spread, not a measurement uncertainty or vertical-accuracy bound.",
            "This is not a correction or datum transformation; do not apply block or global offsets to the source DTM without a documented transformation and independent validation.",
            "Blocks with fewer than the minimum paired cells are withheld, not imputed.",
        ],
    }


def build_catalogue_qa_inventory(
    session: requests.Session,
    discovery: dict[str, Any],
) -> list[dict[str, Any]]:
    """Retrieve each original-AOI CTX item's published MOLA comparison statistics."""
    rows: list[dict[str, Any]] = []
    for item in discovery.get("items", []):
        if not isinstance(item, dict) or item.get("original_mola_aoi_stac_intersection") is not True:
            continue
        row = {
            "product_id": item.get("id"),
            "catalogue_bbox_overlap_fraction": overlap_fraction(item.get("bbox", [])),
        }
        try:
            href = trusted_asset_href(item, "qa_metrics")
            asset = fetch_text_asset(session, href)
            parsed = parse_qa_metrics(asset["text"])
            numeric = qa_numeric_summary(parsed)
            row.update({
                "status": "retrieved",
                "qa_metrics_asset": {key: value for key, value in asset.items() if key != "text"},
                "published_qa_numeric_summary": numeric,
                "project_quality_screen": classify_published_qa(numeric),
                "qa_metrics": parsed,
            })
        except Exception as exc:
            row.update({"status": "retrieval_error", "error": str(exc)[:1000]})
        rows.append(row)
    def sort_key(row: dict[str, Any]) -> tuple[bool, float, float]:
        mean = row.get("published_qa_numeric_summary", {}).get("mean_difference_m")
        mean_abs = abs(float(mean)) if isinstance(mean, (int, float)) and math.isfinite(float(mean)) else float("inf")
        return (
            row.get("status") != "retrieved",
            mean_abs,
            -float(row.get("catalogue_bbox_overlap_fraction", 0)),
        )

    return sorted(rows, key=sort_key)


def parse_qa_metrics(text: str) -> dict[str, Any]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    key_values: dict[str, str] = {}
    for line in lines:
        match = re.match(r"^\s*([^:=]{2,100})\s*[:=]\s*(.*?)\s*$", line)
        if match:
            key = re.sub(r"\s+", " ", match.group(1)).strip()
            value = match.group(2).strip()
            if key and value:
                key_values[key] = value
    return {
        "line_count": len(lines),
        "key_value_count": len(key_values),
        "key_values": key_values,
        "text_excerpt": "\n".join(lines[:80])[:16000],
        "note": "QA text is preserved as source content; key-value parsing is best-effort and does not reinterpret provider metrics.",
    }


def parse_mola_csv(text: str, aoi: list[float] = AOI) -> dict[str, Any]:
    stream = io.StringIO(text)
    reader = csv.DictReader(stream)
    headers = reader.fieldnames or []
    normalized = {str(name).strip().lower(): name for name in headers if name}
    lat_col = next((normalized[k] for k in ("latitude", "lat", "lat_deg", "latitude_deg") if k in normalized), None)
    lon_col = next((normalized[k] for k in ("longitude", "lon", "longitude_east", "lon_east", "longitude_deg") if k in normalized), None)
    rows = 0
    points_inside = 0
    valid_coordinate_rows = 0
    sample = None
    for row in reader:
        rows += 1
        if rows > CSV_ROW_LIMIT:
            raise ValueError(f"MOLA control CSV exceeded {CSV_ROW_LIMIT} row safety limit")
        if sample is None:
            sample = {key: row.get(key) for key in headers[:20]}
        if lat_col and lon_col:
            try:
                lat = float(row.get(lat_col, ""))
                lon = float(row.get(lon_col, ""))
            except (TypeError, ValueError):
                continue
            if not (math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90):
                continue
            lon = lon % 360.0
            valid_coordinate_rows += 1
            if aoi[0] <= lon <= aoi[2] and aoi[1] <= lat <= aoi[3]:
                points_inside += 1
    return {
        "row_count": rows,
        "column_count": len(headers),
        "columns": headers,
        "latitude_column": lat_col,
        "longitude_column": lon_col,
        "rows_with_valid_coordinates": valid_coordinate_rows,
        "coordinate_rows_inside_original_aoi": points_inside if lat_col and lon_col else None,
        "first_row_sample": sample,
        "interpretation": (
            "MOLA shot/control points supplied to the CTX DTM alignment workflow. "
            "These are processing control inputs, not an independent withheld validation set."
        ),
    }


def mola_aoi_window(aoi: list[float] = AOI) -> tuple[int, int, int, int]:
    west, south, east, north = aoi
    row_start = max(0, int(math.floor((90.0 - north) * MOLA_PPD)))
    row_end = min(MOLA_ROWS, int(math.ceil((90.0 - south) * MOLA_PPD)))
    col_start = max(0, int(math.floor(west * MOLA_PPD)))
    col_end = min(MOLA_COLS, int(math.ceil(east * MOLA_PPD)))
    if row_end <= row_start or col_end <= col_start:
        raise ValueError("Invalid original MOLA AOI MOLA-grid window")
    return row_start, row_end, col_start, col_end


def select_products_by_qa(
    discovery: dict[str, Any],
    qa_inventory: list[dict[str, Any]],
    max_products: int = DEFAULT_PRODUCT_COUNT,
    *,
    minimum_bbox_overlap: float = 0.5,
) -> tuple[list[dict[str, Any]], str]:
    """Prioritize original-AOI products by published CTX–MOLA QA, not just footprint."""
    if max_products < 1:
        raise ValueError("max_products must be positive")
    if not 0 <= minimum_bbox_overlap <= 1:
        raise ValueError("minimum_bbox_overlap must be in [0, 1]")
    items = {
        item.get("id"): item
        for item in discovery.get("items", [])
        if isinstance(item, dict) and item.get("original_mola_aoi_stac_intersection") is True
    }
    ranked = []
    for row in qa_inventory:
        item = items.get(row.get("product_id"))
        summary = row.get("published_qa_numeric_summary", {})
        mean = summary.get("mean_difference_m")
        stddev = summary.get("standard_deviation_difference_m")
        overlap = row.get("catalogue_bbox_overlap_fraction")
        if (
            item is None
            or row.get("status") != "retrieved"
            or not isinstance(mean, (int, float))
            or not math.isfinite(float(mean))
            or not isinstance(stddev, (int, float))
            or not math.isfinite(float(stddev))
            or not isinstance(overlap, (int, float))
            or float(overlap) < minimum_bbox_overlap
            or not isinstance(item.get("assets", {}).get("dtm"), dict)
        ):
            continue
        selected_item = {**item, "aoi_bbox_overlap_fraction": float(overlap)}
        ranked.append((abs(float(mean)), float(stddev), -float(overlap), str(item["id"]), selected_item))
    if ranked:
        ranked.sort(key=lambda row: row[:4])
        return [row[4] for row in ranked[:max_products]], (
            "Among original-AOI catalogue matches with at least "
            f"{minimum_bbox_overlap:.0%} bounding-box overlap and a parsed provider QA report, "
            "select the products with the smallest absolute published CTX–MOLA mean difference, "
            "then the smallest standard deviation, then the largest AOI overlap. These QA values "
            "are product screening metadata, not independent validation."
        )
    fallback = select_core_products(discovery, max_products)
    return fallback, (
        "No products met the QA completeness and overlap thresholds; fallback to largest "
        "STAC bounding-box overlap. The selection is provisional and not quality-ranked."
    )


def _finite_values(values: np.ndarray) -> np.ndarray:
    arr = np.asarray(values, dtype=np.float64)
    return arr[np.isfinite(arr) & (np.abs(arr) < 100_000) & (arr != NODATA_FLOAT)]


def summarize_error_raster(
    href: str,
    *,
    target_transform: Affine,
    target_crs: Any,
    target_shape: tuple[int, int],
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "url": href,
        "status": "not_read",
        "source_pixels_downloaded": False,
    }
    try:
        with rasterio.open("/vsicurl/" + href) as ds:
            if ds.crs is None:
                raise ValueError("Intersection-error COG has no CRS")
            out = np.full(target_shape, NODATA_FLOAT, dtype=np.float32)
            reproject(
                source=rasterio.band(ds, 1),
                destination=out,
                src_transform=ds.transform,
                src_crs=ds.crs,
                src_nodata=ds.nodata,
                dst_transform=target_transform,
                dst_crs=target_crs,
                dst_nodata=NODATA_FLOAT,
                resampling=Resampling.average,
                num_threads=2,
            )
            valid = _finite_values(out)
            tags = ds.tags()
            result.update({
                "status": "summarized_over_original_mola_aoi",
                "crs": ds.crs.to_string(),
                "source_resolution": [float(ds.res[0]), float(ds.res[1])],
                "source_nodata": ds.nodata,
                "source_tags": tags,
                "valid_aoi_grid_cells": int(valid.size),
                "valid_aoi_grid_coverage_pct": round(float(valid.size / out.size * 100.0), 4),
                "distribution": {
                    "minimum": round(float(np.min(valid)), 4) if valid.size else None,
                    "median": round(float(np.median(valid)), 4) if valid.size else None,
                    "p90": round(float(np.percentile(valid, 90)), 4) if valid.size else None,
                    "maximum": round(float(np.max(valid)), 4) if valid.size else None,
                },
                "interpretation": "Provider intersection-error values are reported in source units and have not been converted into a calibrated vertical-accuracy bound.",
            })
    except Exception as exc:
        result.update({"status": "read_error", "error": str(exc)[:1200]})
    return result


def _download_mola() -> tuple[dict[str, Path], dict[str, dict[str, Any]], dict[str, Any]]:
    MOLA_RAW.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    infos: dict[str, dict[str, Any]] = {}
    artifacts: dict[str, Any] = {}
    for kind, metadata in MOLA_FILES.items():
        for ext in ("lbl", "img"):
            name = metadata[ext]
            url = f"{MOLA_BASE}/{name}"
            expected = None if ext == "lbl" else metadata["expected_bytes"]
            path = MOLA_RAW / name
            artifacts[f"mola_{kind}_{ext}"] = download_file(url, path, expected)
            paths[f"{kind}_{ext}"] = path
        info = parse_mola_label(paths[f"{kind}_lbl"], MOLA_ROWS, MOLA_COLS)
        expected_bytes = info["lines"] * info["samples"] * info["dtype"].itemsize
        if paths[f"{kind}_img"].stat().st_size - info["data_offset_bytes"] != expected_bytes:
            raise ValueError(f"MOLA {kind} raster size does not match its PDS label")
        infos[kind] = info
    return paths, infos, artifacts


def summarize_mola_vertical_reference(label_info: dict[str, Any]) -> dict[str, Any]:
    """Preserve MOLA PDS label semantics beside the derived elevation metrics."""
    label = label_info.get("label")
    if not isinstance(label, dict):
        raise ValueError("MOLA topography PDS label metadata is missing")
    description = str(label.get("DESCRIPTION", "")).strip()
    return {
        "dataset_id": label.get("DATA_SET_ID"),
        "product_id": label.get("PRODUCT_ID"),
        "product_version_id": label.get("PRODUCT_VERSION_ID"),
        "product_creation_time": label.get("PRODUCT_CREATION_TIME"),
        "instrument_id": label.get("INSTRUMENT_ID"),
        "target_name": label.get("TARGET_NAME"),
        "coordinate_system_type": label.get("COORDINATE_SYSTEM_TYPE"),
        "coordinate_system_name": label.get("COORDINATE_SYSTEM_NAME"),
        "map_resolution_pixels_per_degree": label.get("MAP_RESOLUTION"),
        "map_scale_km_per_pixel": label.get("MAP_SCALE"),
        "sample_unit": label.get("UNIT"),
        "sample_type": label.get("SAMPLE_TYPE"),
        "sample_bits": label.get("SAMPLE_BITS"),
        "scaling_factor": label_info.get("scaling_factor"),
        "offset": label_info.get("offset"),
        "coordinate_reference_description": description,
        "topography_cell_semantics": (
            "Median observed topography within a 0.015625° by 0.015625° cell; "
            "interpolated values are supplied where no observations lie in a cell."
        ),
        "reference_system": (
            "IAU2000; GMM3 areoid, degree/order 50, according to the PDS label."
        ),
        "topography_definition": (
            "Planetary radius minus areoid radius at each longitude and latitude."
        ),
        "observation_epoch": {
            "start": label.get("START_TIME"),
            "stop": label.get("STOP_TIME"),
        },
        "interpretation_limits": [
            "ANALOG-X retains only cells with positive observation counts for paired CTX/MOLA comparison.",
            "Positive-count cells still contain median shot topography, not an area-average terrain value.",
            "The MOLA MEGDR product is not a withheld independent validation set for CTX DTMs controlled using MOLA.",
        ],
    }


def _read_mola_aoi(
    paths: dict[str, Path],
    infos: dict[str, dict[str, Any]],
) -> tuple[np.ndarray, np.ndarray, np.ndarray, Affine, dict[str, Any]]:
    row_start, row_end, col_start, col_end = mola_aoi_window()
    rows, cols = row_end - row_start, col_end - col_start
    topography = np.memmap(
        paths["topography_img"], dtype=infos["topography"]["dtype"], mode="r",
        offset=infos["topography"]["data_offset_bytes"], shape=(MOLA_ROWS, MOLA_COLS),
    )
    counts = np.memmap(
        paths["counts_img"], dtype=infos["counts"]["dtype"], mode="r",
        offset=infos["counts"]["data_offset_bytes"], shape=(MOLA_ROWS, MOLA_COLS),
    )
    raw_z = np.asarray(topography[row_start:row_end, col_start:col_end], dtype=np.float64)
    raw_count = np.asarray(counts[row_start:row_end, col_start:col_end], dtype=np.int32)
    info = infos["topography"]
    elevation = raw_z * info["scaling_factor"] + info["offset"]
    observed = raw_count > 0
    missing = parse_pds3_missing(info["label"].get("MISSING_CONSTANT"))
    if missing is not None:
        observed &= raw_z != missing
    transform = Affine(
        1.0 / MOLA_PPD, 0.0, col_start / MOLA_PPD,
        0.0, -1.0 / MOLA_PPD, 90.0 - row_start / MOLA_PPD,
    )
    coverage = {
        "rows": rows,
        "columns": cols,
        "total_cells": rows * cols,
        "observed_cells": int(observed.sum()),
        "observed_cell_coverage_pct": round(float(observed.mean() * 100.0), 4),
        "mola_window_bounds_lon_lat": [
            col_start / MOLA_PPD,
            90.0 - row_end / MOLA_PPD,
            col_end / MOLA_PPD,
            90.0 - row_start / MOLA_PPD,
        ],
        "counts_distribution": {
            "minimum_positive": int(raw_count[observed].min()) if np.any(observed) else None,
            "median_positive": float(np.median(raw_count[observed])) if np.any(observed) else None,
            "maximum_positive": int(raw_count[observed].max()) if np.any(observed) else None,
        },
        "vertical_reference": summarize_mola_vertical_reference(info),
    }
    return elevation, raw_count, observed, transform, coverage


def parse_pds3_missing(value: Any) -> float | None:
    if value is None:
        return None
    match = re.match(r"\s*([-+]?\d+(?:\.\d*)?(?:[Ee][-+]?\d+)?)", str(value))
    return float(match.group(1)) if match else None


def _coarse_aoi_morphology(
    dataset: rasterio.io.DatasetReader,
    *,
    aoi_polygon: dict[str, Any],
    geog_crs: Any,
) -> dict[str, Any]:
    projected_geometry = transform_geom(geog_crs, dataset.crs, aoi_polygon, precision=6)
    win = geometry_window(dataset, [projected_geometry]).intersection(
        rasterio.windows.Window(0, 0, dataset.width, dataset.height)
    )
    win = win.round_offsets().round_lengths()
    if win.width < 2 or win.height < 2:
        raise ValueError("CTX DTM AOI clip has insufficient raster pixels")
    arr = dataset.read(1, window=win, masked=False).astype(np.float32)
    src_transform = dataset.window_transform(win)
    inside = geometry_mask(
        [projected_geometry],
        out_shape=arr.shape,
        transform=src_transform,
        invert=True,
        all_touched=False,
    )
    scale = float(dataset.scales[0] if dataset.scales else 1.0)
    offset = float(dataset.offsets[0] if dataset.offsets else 0.0)
    arr = arr * scale + offset
    nodata = dataset.nodata
    valid = inside & np.isfinite(arr)
    if nodata is not None:
        valid &= arr != nodata
    valid &= np.abs(arr) < 100_000
    if not np.any(valid):
        raise ValueError("CTX DTM has no valid samples within the original MOLA AOI")
    arr[~valid] = NODATA_FLOAT
    dx, dy = abs(float(dataset.res[0])), abs(float(dataset.res[1]))
    out_w = max(1, int(math.ceil(arr.shape[1] * dx / COARSE_SUPPORT_M)))
    out_h = max(1, int(math.ceil(arr.shape[0] * dy / COARSE_SUPPORT_M)))
    coarse_transform = src_transform * Affine.scale(arr.shape[1] / out_w, arr.shape[0] / out_h)
    coarse = np.full((out_h, out_w), NODATA_FLOAT, dtype=np.float32)
    reproject(
        source=arr,
        destination=coarse,
        src_transform=src_transform,
        src_crs=dataset.crs,
        src_nodata=NODATA_FLOAT,
        dst_transform=coarse_transform,
        dst_crs=dataset.crs,
        dst_nodata=NODATA_FLOAT,
        resampling=Resampling.average,
        num_threads=2,
    )
    z = coarse.astype(np.float64)
    good = np.isfinite(z) & (z != NODATA_FLOAT) & (np.abs(z) < 100_000)
    values = z[good]
    if values.size < 9:
        raise ValueError("Too few valid 80 m CTX DTM samples for regional morphology descriptors")
    z[~good] = np.nan
    coarse_dx = abs(float(coarse_transform.a))
    coarse_dy = abs(float(coarse_transform.e))
    gy, gx = np.gradient(z, coarse_dy, coarse_dx)
    slopes = np.degrees(np.arctan(np.sqrt(gx * gx + gy * gy)))
    valid_slope = slopes[np.isfinite(slopes)]
    max3 = __import__("scipy.ndimage", fromlist=["maximum_filter"]).maximum_filter(
        np.where(good, z, -np.inf), size=3, mode="nearest"
    )
    min3 = __import__("scipy.ndimage", fromlist=["minimum_filter"]).minimum_filter(
        np.where(good, z, np.inf), size=3, mode="nearest"
    )
    from scipy.ndimage import minimum_filter
    complete = minimum_filter(good.astype(np.uint8), size=3, mode="constant", cval=0) == 1
    relief = (max3 - min3)[complete]
    inside_pixels = int(inside.sum())
    return {
        "native_raster": {
            "width_px": int(dataset.width),
            "height_px": int(dataset.height),
            "band_count": int(dataset.count),
            "crs_wkt": dataset.crs.to_wkt(),
            "bounds_source_crs": [float(x) for x in dataset.bounds],
            "native_pixel_size_source_units": [float(dataset.res[0]), float(dataset.res[1])],
            "scale": scale,
            "offset": offset,
            "nodata": nodata,
            "data_type": dataset.dtypes[0],
            "tags": dataset.tags(),
        },
        "original_mola_aoi_clip": {
            "window": [float(win.col_off), float(win.row_off), float(win.width), float(win.height)],
            "native_pixels_inside_aoi": inside_pixels,
            "native_valid_pixels_inside_aoi": int(valid.sum()),
            "native_valid_coverage_pct_of_aoi_pixels": round(float(valid.sum() / max(inside_pixels, 1) * 100), 4),
            "aoi_wgs84_east_positive": AOI,
        },
        "regional_morphology_at_80m_support": {
            "support_definition": "Source CTX DTM is aggregated with area averaging to approximately 80 m cells before slope/relief derivation; this is a regional descriptor scale, not hazard-resolution certification.",
            "pixel_size_source_units": [round(coarse_dx, 4), round(coarse_dy, 4)],
            "rows": int(out_h),
            "columns": int(out_w),
            "valid_cells": int(values.size),
            "coverage_pct_of_coarse_aoi_grid": round(float(values.size / good.size * 100), 4),
            "elevation_m_relative_to_product_datum": {
                "p10": round(float(np.percentile(values, 10)), 4),
                "median": round(float(np.median(values)), 4),
                "p90": round(float(np.percentile(values, 90)), 4),
                "minimum": round(float(np.min(values)), 4),
                "maximum": round(float(np.max(values)), 4),
            },
            "slope_deg": {
                "valid_cells": int(valid_slope.size),
                "median": round(float(np.median(valid_slope)), 4),
                "p90": round(float(np.percentile(valid_slope, 90)), 4),
                "p95": round(float(np.percentile(valid_slope, 95)), 4),
                "maximum": round(float(np.max(valid_slope)), 4),
            },
            "local_relief_3x3": {
                "window_footprint_m_approx": round(3 * max(coarse_dx, coarse_dy), 3),
                "valid_windows": int(relief.size),
                "median_m": round(float(np.median(relief)), 4) if relief.size else None,
                "p90_m": round(float(np.percentile(relief, 90)), 4) if relief.size else None,
                "p95_m": round(float(np.percentile(relief, 95)), 4) if relief.size else None,
            },
        },
    }


def _product_metrics(
    session: requests.Session,
    item: dict[str, Any],
    *,
    qa_asset: dict[str, Any] | None = None,
    mola_elevation: np.ndarray,
    mola_counts: np.ndarray,
    mola_observed: np.ndarray,
    mola_transform: Affine,
    mola_crs: Any,
    mola_coverage: dict[str, Any],
) -> dict[str, Any]:
    product_id = str(item.get("id"))
    assets = item.get("assets", {})
    hrefs = {name: trusted_asset_href(item, name) for name in ("dtm", "qa_metrics", "mola_csv", "intersection_error")}
    qa = qa_asset if isinstance(qa_asset, dict) else fetch_text_asset(session, hrefs["qa_metrics"])
    mola_csv = fetch_text_asset(session, hrefs["mola_csv"])
    QA_INFO = parse_qa_metrics(qa["text"])
    MOLA_CSV_INFO = parse_mola_csv(mola_csv["text"])
    dtm_url = hrefs["dtm"]
    vsicurl_url = "/vsicurl/" + dtm_url
    result: dict[str, Any] = {
        "product_id": product_id,
        "catalogue_title": item.get("properties", {}).get("title"),
        "catalogue_description": item.get("properties", {}).get("description"),
        "catalogue_datetime": item.get("properties", {}).get("datetime"),
        "catalogue_created": item.get("properties", {}).get("created"),
        "catalogue_bbox_wsen": item.get("bbox"),
        "catalogue_reported_gsd_m": item.get("properties", {}).get("gsd"),
        "catalogue_bbox_overlap_fraction_of_original_aoi": item.get("aoi_bbox_overlap_fraction"),
        "source_assets": {
            name: {"url": href, "type": assets.get(name, {}).get("type"), "title": assets.get(name, {}).get("title")}
            for name, href in hrefs.items()
        },
        "qa_metrics_asset": {key: value for key, value in qa.items() if key != "text"},
        "qa_metrics": QA_INFO,
        "project_quality_screen": classify_published_qa(qa_numeric_summary(QA_INFO)),
        "mola_control_csv_asset": {key: value for key, value in mola_csv.items() if key != "text"},
        "mola_control_csv": MOLA_CSV_INFO,
        "remote_cog_access": {
            "method": "GDAL /vsicurl COG windowed reads",
            "full_dtm_raster_downloaded": False,
        },
    }
    with rasterio.Env(
        GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
        CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
        GDAL_HTTP_MULTIRANGE="YES",
        GDAL_HTTP_VERSION="2",
        VSI_CACHE="TRUE",
    ):
        with rasterio.open(vsicurl_url) as ds:
            if ds.count != 1:
                raise ValueError(f"CTX DTM {product_id} has {ds.count} bands; expected 1")
            if ds.crs is None:
                raise ValueError(f"CTX DTM {product_id} has no declared CRS")
            bounds_geo = transform_bounds(
                ds.crs, mola_crs, *ds.bounds, densify_pts=41
            )
            min_lon, min_lat, max_lon, max_lat = map(float, bounds_geo)
            if min_lon < 0:
                min_lon, max_lon = min_lon % 360.0, max_lon % 360.0
            intersects = (
                max(min_lon, AOI[0]) < min(max_lon, AOI[2])
                and max(min_lat, AOI[1]) < min(max_lat, AOI[3])
            )
            if not intersects:
                raise ValueError(
                    f"Product {product_id} STAC match but raster metadata bounds do not intersect AOI: {bounds_geo}"
                )
            morphology = _coarse_aoi_morphology(
                ds,
                aoi_polygon={
                    "type": "Polygon",
                    "coordinates": [[
                        [AOI[0], AOI[1]], [AOI[2], AOI[1]], [AOI[2], AOI[3]],
                        [AOI[0], AOI[3]], [AOI[0], AOI[1]],
                    ]],
                },
                geog_crs=mola_crs,
            )
            destination = np.full(mola_elevation.shape, NODATA_FLOAT, dtype=np.float32)
            reproject(
                source=rasterio.band(ds, 1),
                destination=destination,
                src_transform=ds.transform,
                src_crs=ds.crs,
                src_nodata=ds.nodata,
                dst_transform=mola_transform,
                dst_crs=mola_crs,
                dst_nodata=NODATA_FLOAT,
                resampling=Resampling.average,
                num_threads=2,
            )
            result["remote_cog_access"].update({
                "status": "windowed_reads_succeeded",
                "source_crs": ds.crs.to_string(),
                "source_bounds_projected": [float(x) for x in ds.bounds],
                "source_bounds_mars_east_lon_north_lat_deg": [min_lon, min_lat, max_lon, max_lat],
                "source_pixel_size": [float(ds.res[0]), float(ds.res[1])],
                "source_width_px": int(ds.width),
                "source_height_px": int(ds.height),
                "source_nodata": ds.nodata,
                "source_tags": ds.tags(),
                "full_dtm_downloaded": False,
            })
    dtm_valid = np.isfinite(destination) & (destination != NODATA_FLOAT) & (np.abs(destination) < 100_000)
    paired = dtm_valid & mola_observed
    comparison = compute_metrics(
        np.where(paired, mola_elevation, np.nan),
        np.where(paired, destination, np.nan),
    )
    comparison["note"] = (
        "Area-mean CTX 20 m-posting DTM elevations reprojected to MOLA 64 ppd grid "
        "cells, compared only where MOLA counts are positive and CTX data are valid. "
        "This is a controlled cross-product consistency check, not independent validation; "
        "the USGS QA file also documents CTX–MOLA differences for the product."
    )
    comparison["constant_bias_decomposition"] = summarize_bias_removed_residuals(
        np.where(paired, mola_elevation, np.nan),
        np.where(paired, destination, np.nan),
    )
    count_sensitivity = mola_count_threshold_sensitivity(
        mola_elevation, destination, mola_counts, paired
    )
    for trial in count_sensitivity.get("threshold_trials", []):
        trial["note"] = comparison["note"]
    result["spatial_block_residual_diagnostic"] = summarize_spatial_block_residuals(
        mola_elevation, destination, paired,
        block_rows=3, block_columns=3, minimum_pairs_per_block=5,
    )
    result["original_mola_aoi_comparison"] = {
        "mola_grid": mola_coverage,
        "ctx_valid_cells_on_mola_grid": int(dtm_valid.sum()),
        "ctx_valid_coverage_pct_of_original_aoi_mola_grid": round(float(dtm_valid.mean() * 100), 4),
        "paired_observed_ctx_mola_cells": int(paired.sum()),
        "paired_coverage_pct_of_original_aoi_mola_grid": round(float(paired.sum() / paired.size * 100), 4),
        "paired_coverage_pct_of_observed_mola_cells": round(float(paired.sum() / max(int(mola_observed.sum()), 1) * 100), 4),
        "paired_elevation_comparison_m": comparison,
        "mola_observation_count_sensitivity": count_sensitivity,
        "mola_sample_semantics": "Only MOLA cells with count >0 and a valid CTX area-mean cell are included; zero-return cells are excluded from paired metrics.",
    }
    try:
        error_raster = summarize_error_raster(
            hrefs["intersection_error"],
            target_transform=mola_transform,
            target_crs=mola_crs,
            target_shape=mola_elevation.shape,
        )
    except Exception as exc:
        error_raster = {"status": "read_error", "error": str(exc)[:1200]}
    result["intersection_error_raster"] = error_raster
    result["interpretation"] = {
        "source_control": "The USGS collection description states these CTX DTMs are absolutely aligned to MOLA, and the MOLA shot CSV contains control points used for initial pc_align. This comparison is therefore a controlled cross-product consistency check, not independent withheld validation.",
        "not_rover_safety": "The ~80 m regional slope/relief summaries are not rover-scale hazards, vehicle mobility analysis or route safety.",
        "not_global_analog_verdict": "A co-located Mars DTM does not itself establish Earth-to-Mars analog transferability or validate the global ranking.",
    }
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--discovery-json", type=Path, default=DEFAULT_DISCOVERY)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--max-products", type=int, default=DEFAULT_PRODUCT_COUNT)
    args = parser.parse_args()
    discovery = json.loads(args.discovery_json.read_text(encoding="utf-8"))
    session = requests.Session()
    session.headers.update({
        "User-Agent": "ANALOG-X/1.0 (USGS CTX DTM processing; research prototype)",
        "Accept": "*/*",
    })
    catalogue_qa_inventory = build_catalogue_qa_inventory(session, discovery)
    selected, selection_method = select_products_by_qa(
        discovery, catalogue_qa_inventory, args.max_products
    )
    if not selected:
        session.close()
        raise SystemExit("No verified CTX DTM products passed the AOI and QA selection gates")
    paths, mola_info, mola_artifacts = _download_mola()
    mola_z, mola_counts, mola_observed, mola_transform, mola_coverage = _read_mola_aoi(paths, mola_info)
    mola_crs = geographic_crs(MARS_A_RADIUS_KM)
    qa_by_id = {
        row["product_id"]: row
        for row in catalogue_qa_inventory
        if row.get("status") == "retrieved"
    }
    # Provider QA metrics are used as a product-selection screen, not as validation.
    # The complete QA inventory for all AOI matches is retained in the output.
    products = []
    product_errors = []
    for item in selected:
        qa_asset = None
        qa_row = qa_by_id.get(item.get("id"))
        if qa_row:
            qa_asset = {
                **qa_row["qa_metrics_asset"],
                "text": qa_row["qa_metrics"]["text_excerpt"],
            }
        try:
            products.append(_product_metrics(
                session, item,
                qa_asset=qa_asset,
                mola_elevation=mola_z,
                mola_counts=mola_counts,
                mola_observed=mola_observed,
                mola_transform=mola_transform,
                mola_crs=mola_crs,
                mola_coverage=mola_coverage,
            ))
        except Exception as exc:
            product_errors.append({
                "product_id": item.get("id"),
                "error": str(exc)[:1600],
            })
    session.close()
    if not products:
        raise RuntimeError(
            "No selected CTX DTM product could be processed: "
            + json.dumps(product_errors, ensure_ascii=False)
        )

    cross_product = {
        "status": "not_computed",
        "note": "At least two successful products are required for a co-located cross-product comparison.",
    }
    if len(products) >= 2:
        # Cross-product consistency is computed only on observed MOLA cells where
        # both CTX products have valid area-mean samples. Re-open the COGs for
        # this bounded AOI reprojection; never infer independence because both
        # products are absolutely MOLA controlled.
        grids = []
        for product in products:
            url = product["source_assets"]["dtm"]["url"]
            out = np.full(mola_z.shape, NODATA_FLOAT, dtype=np.float32)
            with rasterio.Env(
                GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
                GDAL_HTTP_MULTIRANGE="YES",
                GDAL_HTTP_VERSION="2",
                VSI_CACHE="TRUE",
            ):
                with rasterio.open("/vsicurl/" + url) as ds:
                    reproject(
                        source=rasterio.band(ds, 1),
                        destination=out,
                        src_transform=ds.transform,
                        src_crs=ds.crs,
                        src_nodata=ds.nodata,
                        dst_transform=mola_transform,
                        dst_crs=mola_crs,
                        dst_nodata=NODATA_FLOAT,
                        resampling=Resampling.average,
                        num_threads=2,
                    )
            grids.append(out)
        common = (
            mola_observed
            & np.isfinite(grids[0]) & (grids[0] != NODATA_FLOAT)
            & np.isfinite(grids[1]) & (grids[1] != NODATA_FLOAT)
        )
        cross_product = {
            "status": "computed_on_common_observed_mola_cells",
            "product_ids": [product["product_id"] for product in products],
            "common_cells": int(common.sum()),
            "common_coverage_pct_of_original_aoi_grid": round(float(common.mean() * 100), 4),
            "difference_product_2_minus_product_1_m": {
                "bias_m": round(float(np.mean(grids[1][common] - grids[0][common])), 4) if common.any() else None,
                "mae_m": round(float(np.mean(np.abs(grids[1][common] - grids[0][common]))), 4) if common.any() else None,
                "rmse_m": round(float(np.sqrt(np.mean((grids[1][common] - grids[0][common]) ** 2))), 4) if common.any() else None,
            },
            "independence_limit": "Both CTX DTMs are MOLA-controlled products; their mutual consistency is not an independent validation set.",
        }

    qa_flagged = [
        row for row in catalogue_qa_inventory
        if row.get("project_quality_screen", {}).get("status") == "large_difference_review_required"
    ]
    selected_qa_flags = [
        product for product in products
        if product.get("project_quality_screen", {}).get("status") == "large_difference_review_required"
    ]
    quality_review = {
        "status": (
            "selected_products_require_provider_qa_review"
            if selected_qa_flags else "selected_products_not_flagged_but_not_accepted"
        ),
        "products_with_large_difference_flag": len(qa_flagged),
        "catalogue_products_with_retrieved_qa": sum(
            1 for row in catalogue_qa_inventory if row.get("status") == "retrieved"
        ),
        "selected_products_with_large_difference_flag": len(selected_qa_flags),
        "project_triage_flag_m": PROJECT_QA_REVIEW_FLAG_M,
        "official_usgs_numeric_acceptance_threshold": None,
        "note": (
            "The project-defined 50 m triage flag is informed by USGS qualitative guidance "
            "that many tens to hundreds of metres in mean/median/stddev may indicate large-scale "
            "quality issues. It is not an official USGS cutoff. Flagged products remain useful "
            "for diagnosis only until vertical reference, registration and control data are reviewed."
        ),
    }

    report = {
        "schema_version": "1.0.0",
        "project": "ANALOG-X",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "status": "processed_ctx_dtms_over_original_mola_aoi",
        "original_mola_aoi": {"name": AOI_NAME, "bbox_wsen": AOI},
        "source": {
            "publisher": "U.S. Geological Survey, Astrogeology Science Center",
            "collection": "mro_ctx_controlled_usgs_dtms",
            "collection_documentation": "https://stac.astrogeology.usgs.gov/docs/data/mars/ctxdtms/",
            "source_note": "USGS collection describes 20 m posting CTX stereo DTMs, MOLA control, QA metrics, MOLA shot CSV and intersection-error products.",
        },
        "selection_method": selection_method,
        "catalogue_inventory": {
            "items_returned_for_original_aoi": discovery["summary"]["original_mola_aoi_stac_matches"],
            "items_in_wider_context": discovery["summary"]["wider_context_only_items"],
            "selected_product_count": len(products),
            "selected_product_ids": [product["product_id"] for product in products],
        },
        "mola_source_artifacts": mola_artifacts,
        "catalogue_qa_inventory": catalogue_qa_inventory,
        "quality_review": quality_review,
        "products": products,
        "product_processing_errors": product_errors,
        "cross_product_consistency": cross_product,
        "interpretation": {
            "source_control": "These are MOLA-controlled CTX stereo products. MOLA is a production control source, not a blind external check for the CTX elevation product.",
            "not_independent_validation": "No withheld control points or independent altimetry are used. Cross-product agreement may share MOLA control and processing conventions.",
            "not_rover_safety": "80 m terrain descriptors and coarse MOLA comparison do not provide rover-scale mobility or landing safety.",
            "provider_qa_quality_concern": (
                "The selected CTX products have large provider-published CTX–MOLA mean/median differences "
                "and are flagged for review; high cross-product correlation and low pairwise residual "
                "spread do not override this concern."
                if selected_qa_flags else
                "Provider QA flags are screening metadata, not independent validation or product acceptance."
            ),
            "no_full_source_raster_download": True,
            "no_raw_rasters_committed": True,
            "global_analog_ranking_unchanged": True,
        },
        "limitations": [
            "CTX 20 m posting is not equivalent to 20 m true resolving power; provider documentation states effective resolution is product-dependent and coarser than posting.",
            "The MOLA 64 ppd comparison grid is approximately 0.9 km at this latitude and MOLA observation counts are sparse; zero-return cells are excluded.",
            "Area-averaging from CTX to MOLA bins changes spatial support and does not correct interpolation, registration or temporal differences.",
            "A CTX DTM's MOLA control points are used in product generation; comparison to MOLA is not independent validation.",
            "The intersection-error raster is reported in source units and is not converted to a calibrated accuracy interval.",
            "The analysis is restricted to the original Nili Patera MOLA AOI and selected CTX products; it is not a global Mars terrain product or rover-safety analysis.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(args.output),
        "status": report["status"],
        "selected_products": report["catalogue_inventory"]["selected_product_ids"],
        "paired_cells": [
            item["original_mola_aoi_comparison"]["paired_observed_ctx_mola_cells"]
            for item in products
        ],
        "mola_observed_coverage_pct": mola_coverage["observed_cell_coverage_pct"],
        "cross_product_common_cells": cross_product.get("common_cells"),
        "full_ctx_rasters_downloaded": False,
    }, indent=2))


if __name__ == "__main__":
    main()
