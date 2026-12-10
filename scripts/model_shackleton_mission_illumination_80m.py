#!/usr/bin/env python3
"""Run a wider-footprint, 80 m LOLA local-horizon illumination screen.

This is a separate resolution pathway from the 5 m Site04 DEM workflow. It
covers the full 29.6 km x 29.6 km Shackleton comparison window, but the 80 m
product has no co-registered elevation RMS layer in this integration. Return
counts are retained as measurement-support metadata, never converted to
vertical uncertainty. An explicit operator-supplied UTC interval is required.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from rasterio.windows import Window

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import model_shackleton_mission_illumination as core
from scripts.build_lunar_south_pole_lola_80m import FILES, RAW, pds_number

MANIFEST = ROOT / "data" / "moon" / "shackleton_lola_80m.json"
DEFAULT_OUTPUT = ROOT / "data" / "moon" / "shackleton_illumination_80m.json"
NATIVE_PIXEL_SIZE_M = 80.0


def summarize_return_counts(counts: np.ndarray, nodata: float | None) -> dict[str, Any]:
    values = np.asarray(counts, dtype=np.float64)
    valid = np.isfinite(values)
    if nodata is not None:
        valid &= values != nodata
    positive = valid & (values > 0)
    valid_count = int(valid.sum())
    return {
        "valid_count_pixels": valid_count,
        "total_count_pixels": int(values.size),
        "positive_return_pixels": int(positive.sum()),
        "zero_return_pixels": int((valid & (values == 0)).sum()),
        "invalid_or_nodata_pixels": int((~valid).sum()),
        "positive_return_fraction_of_valid_pixels_pct": (
            round(float(positive.sum() / valid_count * 100.0), 5) if valid_count else None
        ),
        "interpretation_limit": "LOLA return count is a measurement-support descriptor. It is not an elevation error, uncertainty distribution, slope confidence or safety probability."
    }


def load_window(manifest: dict[str, Any]) -> tuple[np.ndarray, np.ndarray, Any, Any, dict[str, Any]]:
    missing = [name for name in FILES.values() if not (RAW / name).is_file()]
    required_sidecars = (
        FILES["ldem"].replace(".JP2", "_AUX.XML"),
        FILES["ldec"].replace(".JP2", "_AUX.XML"),
    )
    missing.extend(name for name in required_sidecars if not (RAW / name).is_file())
    if missing:
        raise FileNotFoundError(
            "The original LOLA 80 m JP2s, labels and auxiliary XMLs are required. "
            "Run python scripts/build_lunar_south_pole_lola_80m.py first. "
            "Missing: " + ", ".join(missing)
        )

    grid = manifest["grid"]
    if grid.get("native_pixel_size_m") != 80:
        raise ValueError("Manifest does not describe the expected native 80 m LOLA product")
    bounds = grid["window_bounds"]
    col0, row0, col1, row1 = [int(value) for value in bounds]
    if col1 <= col0 or row1 <= row0:
        raise ValueError("Invalid 80 m study-window pixel bounds")
    window = Window(col0, row0, col1 - col0, row1 - row0)

    with rasterio.Env(GDAL_CACHEMAX=256, GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        with rasterio.open(RAW / FILES["ldem"]) as dem, rasterio.open(RAW / FILES["ldec"]) as count:
            if (dem.width, dem.height) != (grid["width_px"], grid["height_px"]):
                raise ValueError("80 m LDEM dimensions differ from the committed metadata")
            if dem.transform != count.transform or dem.crs != count.crs:
                raise ValueError("LDEM and LDEC must share the same affine transform and CRS")
            expected = np.asarray(grid["transform"], dtype=np.float64)
            actual = np.asarray(
                [dem.transform.a, dem.transform.b, dem.transform.c,
                 dem.transform.d, dem.transform.e, dem.transform.f],
                dtype=np.float64
            )
            if not np.allclose(expected, actual, rtol=0.0, atol=1e-9):
                raise ValueError("Raw 80 m LDEM transform differs from the committed product manifest")

            raw = dem.read(1, window=window, masked=True)
            raw_values = np.asarray(raw.data, dtype=np.float64)
            dem_valid = ~np.ma.getmaskarray(raw) & np.isfinite(raw_values)
            if dem.nodata is not None:
                dem_valid &= raw_values != dem.nodata
            label = (RAW / FILES["ldem_label"]).read_text(encoding="latin-1", errors="replace")
            scale = pds_number(label, "SCALING_FACTOR", 0.5)
            offset = pds_number(label, "OFFSET", 1737400.0)
            elevation = raw_values * scale + offset - offset
            elevation[~dem_valid] = np.nan

            count_raw = count.read(1, window=window, masked=True)
            count_values = np.asarray(count_raw.data, dtype=np.float64)
            count_values[np.ma.getmaskarray(count_raw)] = np.nan
            count_summary = summarize_return_counts(count_values, count.nodata)

            return elevation, count_values, dem.window_transform(window), dem.crs, {
                "rows": int(elevation.shape[0]),
                "columns": int(elevation.shape[1]),
                "pixel_size_m": NATIVE_PIXEL_SIZE_M,
                "window_bounds_in_product_pixels": [col0, row0, col1, row1],
                "window_extent_m": [
                    int(elevation.shape[1] * NATIVE_PIXEL_SIZE_M),
                    int(elevation.shape[0] * NATIVE_PIXEL_SIZE_M)
                ],
                "valid_elevation_pixels": int(np.isfinite(elevation).sum()),
                "total_elevation_pixels": int(elevation.size),
                "elevation_coverage_percent": round(float(np.isfinite(elevation).sum() / elevation.size * 100.0), 6),
                "lola_return_count_support": count_summary,
                "elevation_rms_layer_available": False,
                "slope_rms_layer_available": False,
                "horizontal_registration_uncertainty_quantified": False
            }


def run_model(
    start_utc: str,
    end_utc: str,
    step_minutes: int,
    observer_grid: int = 5
) -> dict[str, Any]:
    start, end = core.validate_interval(start_utc, end_utc, step_minutes)
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    elevation, return_counts, transform, crs, support = load_window(manifest)
    height, width = elevation.shape
    observer_cells = core.build_observer_grid(height, width, observer_grid)

    observers = []
    for row, col in observer_cells:
        if not np.isfinite(elevation[row, col]):
            raise ValueError(f"Observer has invalid elevation at row={row}, column={col}")
        horizon, _, _, site = core.calculate_horizon_profile(
            elevation, transform, crs, row, col,
            elevation_rms_error=None,
            step_m=NATIVE_PIXEL_SIZE_M
        )
        observers.append({
            "sample_id": f"R{row:04d}_C{col:04d}",
            "row": row,
            "column": col,
            **site,
            "horizon_angles_deg_by_azimuth_0_to_359": [round(float(x), 4) for x in horizon],
            "horizon_profile_summary_deg": {
                "minimum": float(np.min(horizon)),
                "median": float(np.median(horizon)),
                "p90": float(np.percentile(horizon, 90)),
                "maximum": float(np.max(horizon))
            }
        })

    center_row = (height - 1) / 2.0
    center_col = (width - 1) / 2.0
    center_index = min(
        range(len(observers)),
        key=lambda i: (observers[i]["row"] - center_row) ** 2 + (observers[i]["column"] - center_col) ** 2
    )

    kernel_manifest = core.download_kernels(__import__("requests").Session())
    core.spice.kclear()
    for name in core.KERNELS:
        core.spice.furnsh(str(core.KERNEL_DIR / name))

    start_et = core.spice.str2et(core.spice_utc_string(start))
    end_et = core.spice.str2et(core.spice_utc_string(end))
    et_values = core.build_sample_times(start_et, end_et, step_minutes * 60)
    if len(et_values) > 11000:
        core.spice.kclear()
        raise ValueError("Time grid exceeds 11,000 steps; increase the interval step")

    visible = [[] for _ in observers]
    sun_elevations = [[] for _ in observers]
    center_series = []
    for et in et_values:
        timestamp = core.spice.et2utc(float(et), "ISOC", 3) + "Z"
        for i, observer in enumerate(observers):
            azimuth, sun_elevation = core.local_sun_angles(
                float(et),
                observer["longitude_east_360_deg"],
                observer["latitude_planetocentric_deg"],
                observer["observer_elevation_m"]
            )
            horizon = core.conservative_horizon_at_azimuth(
                observer["horizon_angles_deg_by_azimuth_0_to_359"],
                azimuth
            )
            illuminated = bool(sun_elevation > 0.0 and sun_elevation > horizon)
            visible[i].append(illuminated)
            sun_elevations[i].append(sun_elevation)
            if i == center_index:
                center_series.append({
                    "utc": timestamp,
                    "sun_azimuth_deg": round(float(azimuth), 5),
                    "sun_elevation_geometric_deg": round(float(sun_elevation), 5),
                    "local_horizon_deg": round(float(horizon), 5),
                    "illuminated_after_local_horizon": illuminated
                })

    summaries = []
    for observer, flags, elevations in zip(observers, visible, sun_elevations):
        summaries.append({
            "sample_id": observer["sample_id"],
            "latitude_planetocentric_deg": observer["latitude_planetocentric_deg"],
            "longitude_east_360_deg": observer["longitude_east_360_deg"],
            "illuminated_time_fraction_pct": round(sum(flags) / len(flags) * 100.0, 5),
            "shadowed_time_fraction_pct": round((1.0 - sum(flags) / len(flags)) * 100.0, 5),
            "mean_geometric_sun_elevation_deg": round(float(np.mean(elevations)), 5),
            "minimum_geometric_sun_elevation_deg": round(float(np.min(elevations)), 5),
            "maximum_geometric_sun_elevation_deg": round(float(np.max(elevations)), 5),
            "longest_continuous_sampled_shadow_hours": round(
                core.longest_false_run(flags, [float(et - start_et) for et in et_values]), 5
            )
        })

    core.spice.kclear()
    return {
        "schema_version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "status": "computed_preliminary_80m_wide_area_local_horizon_screen",
        "site": {
            "name": "Shackleton Rim / 29.6 km comparison window",
            "site_id": manifest.get("site", {}).get("site_id", "R04 / Site04"),
            "window_extent_km": [29.6, 29.6],
            "terrain_source": "NASA LRO LOLA LDEM_80S_80M PDS GDR",
            "return_support_source": "NASA LRO LOLA LDEC_80S_80M PDS GDR"
        },
        "mission_interval": {
            "start_utc": start.isoformat().replace("+00:00", "Z"),
            "end_utc": end.isoformat().replace("+00:00", "Z"),
            "time_step_minutes": step_minutes,
            "time_steps": len(et_values),
            "time_basis": core.TIME_SYSTEM,
            "ephemeris_time_basis": "SPICE ET/TDB converted from UTC using pinned LSK"
        },
        "spice_configuration": {
            "ephemeris": "JPL DE440 short planetary/lunar ephemeris",
            "lunar_body_fixed_frame": core.FRAME,
            "light_time_correction": "NONE; geometric Sun vector used",
            "terrain_sampling": "80 m native LOLA grid, 80 m radial ray step, conservative 1-degree azimuth bins"
        },
        "terrain_support": support,
        "terrain_sampling": {
            "observer_grid_rows": observer_grid,
            "observer_grid_columns": observer_grid,
            "observer_count": len(observers),
            "observer_positions": [
                {k: v for k, v in observer.items() if k != "horizon_angles_deg_by_azimuth_0_to_359"}
                for observer in observers
            ],
            "full_window_covered_by_source_raster": True,
            "elevation_rms_uncertainty_propagated": False,
            "horizontal_registration_uncertainty_propagated": False,
            "uncertainty_interpretation": "No co-registered elevation RMS/error raster is included in this 80 m integration. LDEC counts indicate laser-return support only. No formal vertical or horizontal registration uncertainty is propagated."
        },
        "results": {
            "observer_summaries": summaries,
            "mean_illuminated_time_fraction_pct_across_observers": round(float(np.mean([x["illuminated_time_fraction_pct"] for x in summaries])), 5),
            "minimum_observer_illumination_fraction_pct": round(float(np.min([x["illuminated_time_fraction_pct"] for x in summaries])), 5),
            "maximum_observer_illumination_fraction_pct": round(float(np.max([x["illuminated_time_fraction_pct"] for x in summaries])), 5),
            "central_observer_time_series": center_series
        },
        "interpretation_limits": [
            "This is a discrete observer-grid screen over the full 29.6 km comparison window, not a continuous illumination raster.",
            "The 80 m DEM smooths terrain at scales below its native posting and cannot resolve small boulders, narrow ridges or vehicle-scale hazards.",
            "LDEC count is measurement-support metadata, not a calibrated elevation-error or uncertainty estimate.",
            "No elevation RMS, slope RMS, horizontal registration or DEM bias/covariance uncertainty is propagated in this 80 m screen.",
            "The existing 5 m Site04 local-horizon pathway remains the higher-resolution local study for its approximately 16 km footprint; its one-RMS terrain sensitivity is not transferred to this 80 m result.",
            "The model uses a geometric Sun vector without light-time correction and does not model scattered/reflected light, surface thermal response, hardware obstruction or operational constraints.",
            "A sampled shadow interval does not prove permanent shadow, water ice, safe landing, rover traversability or mission suitability.",
            "A mission-specific result requires an operator-declared interval and independent lunar-science/cartographic review."
        ],
        "release_gate": {
            "mission_interval_explicitly_supplied": True,
            "wide_area_80m_dem_loaded": True,
            "observer_grid_extended_beyond_nine_points": len(observers) > 9,
            "full_29_6km_comparison_window_covered": True,
            "elevation_uncertainty_propagated": False,
            "horizontal_registration_uncertainty_quantified": False,
            "independent_lunar_review": "awaiting",
            "operational_suitability": "not_established"
        },
        "kernel_manifest": kernel_manifest
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-utc", required=True, help="Operator-declared UTC interval start, ISO-8601 ending in Z")
    parser.add_argument("--end-utc", required=True, help="Operator-declared UTC interval end, ISO-8601 ending in Z")
    parser.add_argument("--step-minutes", type=int, default=30)
    parser.add_argument("--observer-grid", type=int, choices=(3, 5, 7), default=5)
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    args = parser.parse_args()
    report = run_model(args.start_utc, args.end_utc, args.step_minutes, args.observer_grid)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "mission_interval": report["mission_interval"],
        "observer_count": report["terrain_sampling"]["observer_count"],
        "window_extent_km": report["site"]["window_extent_km"],
        "elevation_uncertainty_propagated": False,
        "output": str(output)
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
