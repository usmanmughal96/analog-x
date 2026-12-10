#!/usr/bin/env python3
"""Compute sampled, mission-window Shackleton Sun visibility using NAIF SPICE.

This is a local-horizon screening product over nine points in the cached 5 m
Site04 LOLA tile. It is not a complete 29.6 km AOI illumination map or a safety
assessment. The mission interval must be supplied explicitly by the operator.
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
import rasterio
import requests
import spiceypy as spice
from pyproj import CRS, Geod, Transformer

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/lola_site04_5m"
OUT = ROOT / "data/moon/shackleton_mission_illumination.json"
KERNEL_DIR = ROOT / "data/raw/spice_kernels_shackleton"

R_MOON_M = 1_737_400.0
FRAME = "MOON_ME"
TIME_SYSTEM = "UTC"
DEFAULT_OBSERVER_GRID = 3
HORIZON_AZIMUTH_BINS_DEG = 1.0
HORIZON_STEP_M = 10.0
KERNELS = {
    "naif0012.tls": "https://naif.jpl.nasa.gov/pub/naif/generic_kernels/lsk/naif0012.tls",
    "de440s.bsp": "https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de440s.bsp",
    "pck00011.tpc": "https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/pck00011.tpc",
    "moon_pa_de440_200625.bpc": "https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/moon_pa_de440_200625.bpc",
    "moon_de440_250416.tf": "https://naif.jpl.nasa.gov/pub/naif/generic_kernels/fk/satellites/moon_de440_250416.tf",
}
EXPECTED_KERNEL_SHA256 = {
    "naif0012.tls": "678e32bdb5a744117a467cd9601cd6b373f0e9bc9bbde1371d5eee39600a039b",
    "de440s.bsp": "c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2",
    "pck00011.tpc": "3dff7b1dbeceaa01f25467767d3fa25816051c85d162d1edf04acb310ee28bb1",
    "moon_pa_de440_200625.bpc": "60cd55aa401ea2ea97360636f567554bfe4e37bb829f901b4460a455dfaf783f",
    "moon_de440_250416.tf": "a47c71e9c9f33796bdafb2c9d69a7ee447b6016ecad80f71cd6f3e479f9cf768",
}


def parse_utc(value: str) -> datetime:
    text = value.strip().replace("Z", "+00:00")
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        raise ValueError("Mission times must include an explicit UTC offset or Z")
    return parsed.astimezone(timezone.utc)


def spice_utc_string(value: datetime) -> str:
    """Format an aware datetime as UTC for SPICE without dropping microseconds."""
    if value.tzinfo is None:
        raise ValueError("SPICE time conversion requires an aware UTC datetime")
    utc = value.astimezone(timezone.utc)
    timespec = "microseconds" if utc.microsecond else "seconds"
    return utc.isoformat(timespec=timespec).replace("+00:00", "")


def validate_interval(start_utc: str, end_utc: str, step_minutes: int) -> tuple[datetime, datetime]:
    start = parse_utc(start_utc)
    end = parse_utc(end_utc)
    if end <= start:
        raise ValueError("Mission end must be later than mission start")
    if (end - start).total_seconds() > 366 * 86400:
        raise ValueError("Mission interval is limited to 366 days per run")
    if not 5 <= step_minutes <= 120:
        raise ValueError("Time step must be between 5 and 120 minutes")
    return start, end


def build_sample_times(start_et: float, end_et: float, step_seconds: int) -> list[float]:
    """Build an endpoint-inclusive ET grid without sampling beyond the interval."""
    if not math.isfinite(start_et) or not math.isfinite(end_et):
        raise ValueError("Ephemeris sample endpoints must be finite")
    if end_et <= start_et:
        raise ValueError("Ephemeris sample end must be later than its start")
    if step_seconds <= 0:
        raise ValueError("Ephemeris sample step must be positive")
    full_steps = int(math.floor((end_et - start_et) / step_seconds))
    values = [start_et + index * step_seconds for index in range(full_steps + 1)]
    remainder = end_et - values[-1]
    if remainder > 1.0:
        values.append(end_et)
    else:
        values[-1] = end_et
    return values


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_kernels(session: requests.Session) -> dict[str, dict[str, Any]]:
    KERNEL_DIR.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, dict[str, Any]] = {}
    for name, url in KERNELS.items():
        path = KERNEL_DIR / name
        if not path.exists() or path.stat().st_size < 100:
            tmp = path.with_suffix(path.suffix + ".part")
            with session.get(url, stream=True, timeout=(30, 300)) as response:
                response.raise_for_status()
                with tmp.open("wb") as output:
                    for chunk in response.iter_content(1024 * 1024):
                        if chunk:
                            output.write(chunk)
            if tmp.stat().st_size < 100:
                tmp.unlink(missing_ok=True)
                raise RuntimeError(f"Kernel download appears incomplete: {name}")
            tmp.replace(path)
        actual_hash = sha256_file(path)
        expected = EXPECTED_KERNEL_SHA256.get(name)
        if expected and actual_hash != expected:
            raise RuntimeError(f"SHA-256 mismatch for pinned kernel {name}: {actual_hash}")
        manifest[name] = {
            "url": url,
            "file_size_bytes": path.stat().st_size,
            "sha256": actual_hash,
            "expected_sha256_verified": bool(expected),
        }
    return manifest


def lonlat_transformers(source_crs) -> tuple[Transformer, Transformer]:
    geographic = CRS.from_proj4("+proj=longlat +R=1737400 +no_defs")
    to_geographic = Transformer.from_crs(source_crs, geographic, always_xy=True)
    to_projected = Transformer.from_crs(geographic, source_crs, always_xy=True)
    return to_geographic, to_projected


def spherical_apparent_elevation_deg(
    observer_elevation_m: float,
    target_elevation_m: float,
    surface_distance_m: float,
) -> float:
    """Topocentric target elevation angle on a spherical lunar reference body."""
    if not math.isfinite(surface_distance_m) or surface_distance_m <= 0:
        raise ValueError("Surface distance must be finite and positive")
    observer_radius = R_MOON_M + observer_elevation_m
    target_radius = R_MOON_M + target_elevation_m
    if observer_radius <= 0 or target_radius <= 0:
        raise ValueError("Elevations place a point at or below the lunar centre")
    central_angle = surface_distance_m / R_MOON_M
    horizontal = target_radius * math.sin(central_angle)
    vertical = target_radius * math.cos(central_angle) - observer_radius
    return math.degrees(math.atan2(vertical, horizontal))


def conservative_horizon_at_azimuth(
    horizon_profile_deg: np.ndarray | list[float],
    azimuth_deg: float,
) -> float:
    """Use the upper adjacent 1-degree bin to avoid under-reading a narrow ridge."""
    profile = np.asarray(horizon_profile_deg, dtype=np.float64)
    if profile.shape != (360,) or not np.all(np.isfinite(profile)):
        raise ValueError("Horizon profile must contain 360 finite azimuth values")
    if not math.isfinite(azimuth_deg):
        raise ValueError("Sun azimuth must be finite")
    wrapped = azimuth_deg % 360.0
    lower = int(math.floor(wrapped)) % 360
    fraction = wrapped - math.floor(wrapped)
    if fraction < 1e-9:
        return float(profile[lower])
    upper = (lower + 1) % 360
    return float(max(profile[lower], profile[upper]))


def calculate_horizon_profile(
    elevation: np.ndarray,
    transform,
    source_crs,
    row: int,
    col: int,
    *,
    elevation_rms_error: np.ndarray | None = None,
    step_m: float = HORIZON_STEP_M,
) -> tuple[np.ndarray, np.ndarray | None, np.ndarray | None, dict[str, float]]:
    height, width = elevation.shape
    if not (0 <= row < height and 0 <= col < width):
        raise ValueError("Horizon observer pixel falls outside the DEM")
    if elevation_rms_error is not None:
        if elevation_rms_error.shape != elevation.shape:
            raise ValueError("Elevation RMS-error grid must match the DEM shape")
        if not np.isfinite(elevation_rms_error[row, col]) or elevation_rms_error[row, col] < 0:
            raise ValueError("Observer elevation RMS error must be finite and non-negative")

    pixel_x = abs(float(transform.a))
    pixel_y = abs(float(transform.e))
    edge_limit = min(
        (col + 0.5) * pixel_x,
        (width - col - 0.5) * pixel_x,
        (row + 0.5) * pixel_y,
        (height - row - 0.5) * pixel_y,
    ) - step_m
    max_distance = max(0.0, edge_limit)
    if max_distance < 100:
        raise ValueError("Insufficient DEM radius around horizon observer")

    to_geo, to_map = lonlat_transformers(source_crs)
    x0, y0 = transform * (col + 0.5, row + 0.5)
    lon0, lat0 = to_geo.transform(x0, y0)
    observer_z = float(elevation[row, col])
    geod = Geod(a=R_MOON_M, b=R_MOON_M)
    distances = np.arange(step_m, max_distance, step_m, dtype=np.float64)
    horizon = np.zeros(360, dtype=np.float32)
    horizon_low = np.zeros(360, dtype=np.float32) if elevation_rms_error is not None else None
    horizon_high = np.zeros(360, dtype=np.float32) if elevation_rms_error is not None else None
    observer_error = float(elevation_rms_error[row, col]) if elevation_rms_error is not None else 0.0

    for azimuth in range(360):
        lons, lats, _ = geod.fwd(
            np.full(distances.shape, lon0, dtype=np.float64),
            np.full(distances.shape, lat0, dtype=np.float64),
            np.full(distances.shape, float(azimuth), dtype=np.float64),
            distances,
        )
        xs, ys = to_map.transform(lons, lats)
        rows = np.rint((float(transform.f) - ys) / pixel_y - 0.5).astype(int)
        cols = np.rint((xs - float(transform.c)) / pixel_x - 0.5).astype(int)
        inside = (rows >= 0) & (rows < height) & (cols >= 0) & (cols < width)
        rows = rows[inside]
        cols = cols[inside]
        d = distances[inside]
        if d.size == 0:
            continue
        z = elevation[rows, cols]
        finite = np.isfinite(z)
        if elevation_rms_error is not None:
            ray_error = elevation_rms_error[rows, cols]
            if not np.all(np.isfinite(ray_error)) or np.any(ray_error < 0):
                raise ValueError("RMS-error raster has invalid values along a horizon ray")
            finite &= np.isfinite(ray_error) & (ray_error >= 0)
        if not np.any(finite):
            continue
        target_radius = R_MOON_M + z[finite]
        observer_radius = R_MOON_M + observer_z
        central_angle = d[finite] / R_MOON_M
        horizontal = target_radius * np.sin(central_angle)
        vertical = target_radius * np.cos(central_angle) - observer_radius
        angles = np.degrees(np.arctan2(vertical, horizontal))
        horizon[azimuth] = max(0.0, float(np.max(angles)))

        if elevation_rms_error is not None:
            target_error = ray_error[finite]
            observer_radius_high = R_MOON_M + observer_z + observer_error
            observer_radius_low = R_MOON_M + observer_z - observer_error
            target_radius_high = R_MOON_M + z[finite] + target_error
            target_radius_low = R_MOON_M + z[finite] - target_error

            high_vertical = target_radius_high * np.cos(central_angle) - observer_radius_low
            high_horizontal = target_radius_high * np.sin(central_angle)
            low_vertical = target_radius_low * np.cos(central_angle) - observer_radius_high
            low_horizontal = target_radius_low * np.sin(central_angle)
            high_angles = np.degrees(np.arctan2(high_vertical, high_horizontal))
            low_angles = np.degrees(np.arctan2(low_vertical, low_horizontal))
            horizon_high[azimuth] = max(0.0, float(np.max(high_angles)))
            horizon_low[azimuth] = max(0.0, float(np.max(low_angles)))

    site = {
        "latitude_planetocentric_deg": float(lat0),
        "longitude_east_360_deg": float(lon0 % 360.0),
        "observer_elevation_m": observer_z,
        "horizon_radius_m": float(max_distance),
    }
    return horizon, horizon_low, horizon_high, site


def local_sun_angles(
    et: float,
    lon_deg: float,
    lat_deg: float,
    elevation_m: float,
) -> tuple[float, float]:
    sun_position, _ = spice.spkpos("SUN", et, FRAME, "NONE", "MOON")
    lon = math.radians(lon_deg)
    lat = math.radians(lat_deg)
    # CSPICE SPK positions are returned in kilometres. Convert the LOLA
    # metre-based reference radius and DEM elevation before combining vectors.
    moon_radius_km = R_MOON_M / 1000.0
    observer = spice.georec(
        lon, lat, moon_radius_km + elevation_m / 1000.0,
        moon_radius_km, 0.0
    )
    vector = np.asarray(sun_position, dtype=np.float64) - np.asarray(observer, dtype=np.float64)
    norm = float(np.linalg.norm(vector))
    if norm <= 0:
        raise ValueError("SPICE returned a zero Sun vector")
    unit = vector / norm
    east = np.array([-math.sin(lon), math.cos(lon), 0.0])
    north = np.array([-math.sin(lat) * math.cos(lon),
                      -math.sin(lat) * math.sin(lon), math.cos(lat)])
    up = np.array([math.cos(lat) * math.cos(lon),
                   math.cos(lat) * math.sin(lon), math.sin(lat)])
    east_component = float(np.dot(unit, east))
    north_component = float(np.dot(unit, north))
    up_component = max(-1.0, min(1.0, float(np.dot(unit, up))))
    elevation = math.degrees(math.asin(up_component))
    azimuth = math.degrees(math.atan2(east_component, north_component)) % 360.0
    return azimuth, elevation


def longest_false_run(values: list[bool], sample_times_seconds: list[float]) -> float:
    """Return the elapsed span bracketed by consecutive shadowed samples.

    This is a sampled span, not proof that no brief illumination occurred
    between the observations.
    """
    if len(values) != len(sample_times_seconds):
        raise ValueError("Visibility values and sample times must have equal lengths")
    if any(not math.isfinite(t) for t in sample_times_seconds):
        raise ValueError("Sample times must be finite")
    if any(b <= a for a, b in zip(sample_times_seconds, sample_times_seconds[1:])):
        raise ValueError("Sample times must be strictly increasing")
    if len(values) < 2:
        return 0.0

    longest_seconds = 0.0
    run_start: float | None = None
    for index in range(len(values) - 1):
        both_shadowed = not values[index] and not values[index + 1]
        if both_shadowed:
            if run_start is None:
                run_start = sample_times_seconds[index]
            longest_seconds = max(
                longest_seconds,
                sample_times_seconds[index + 1] - run_start,
            )
        else:
            run_start = None
    return longest_seconds / 3600.0


def build_observer_grid(height: int, width: int, grid_size: int = DEFAULT_OBSERVER_GRID) -> list[tuple[int, int]]:
    """Return an odd, interior, deterministic row/column grid for horizon observers.

    The default 3x3 grid preserves the original nine Site04 sample locations.
    Larger odd grids add spatial coverage without silently changing the default
    runtime. Grid points are kept away from raster edges because horizon rays
    require a complete neighbourhood around each observer.
    """
    if not isinstance(height, int) or not isinstance(width, int) or height < 3 or width < 3:
        raise ValueError("Observer grid requires integer DEM dimensions of at least 3 x 3")
    if not isinstance(grid_size, int) or grid_size < 3 or grid_size > 7 or grid_size % 2 == 0:
        raise ValueError("observer grid size must be an odd integer from 3 to 7")
    fractions = np.linspace(0.25, 0.75, grid_size, dtype=np.float64)
    rows = [int(round((height - 1) * fraction)) for fraction in fractions]
    cols = [int(round((width - 1) * fraction)) for fraction in fractions]
    if len(set(rows)) != grid_size or len(set(cols)) != grid_size:
        raise ValueError("DEM dimensions are too small for the requested observer grid")
    if any(row <= 0 or row >= height - 1 for row in rows) or any(col <= 0 or col >= width - 1 for col in cols):
        raise ValueError("Observer grid must remain inside the DEM edge")
    return [(row, col) for row in rows for col in cols]


def run_model(start_utc: str, end_utc: str, step_minutes: int, observer_grid: int = DEFAULT_OBSERVER_GRID) -> dict[str, Any]:
    start, end = validate_interval(start_utc, end_utc, step_minutes)
    elevation_path = RAW / "Site04_final_adj_5mpp_surf.tif"
    uncertainty_path = RAW / "Site04_final_adj_5mpp_toterr.tif"
    if not elevation_path.exists() or not uncertainty_path.exists():
        raise FileNotFoundError(
            "Verified 5 m Site04 elevation and elevation-uncertainty GeoTIFFs are required. "
            "Run scripts/rebuild_shackleton_lola_5m.py first."
        )
    with rasterio.open(elevation_path) as ds:
        masked = ds.read(1, masked=True)
        elevation = np.asarray(masked.data, dtype=np.float64)
        elevation[np.ma.getmaskarray(masked)] = np.nan
        crs = ds.crs
        transform = ds.transform
        if ds.width != 3200 or ds.height != 3200 or crs is None:
            raise ValueError("Unexpected Site04 5 m DEM dimensions or CRS")
    with rasterio.open(uncertainty_path) as ds:
        uncertainty = ds.read(1, masked=True)
        uncertainty_values = np.asarray(uncertainty.data, dtype=np.float64)
        uncertainty_valid = ~np.ma.getmaskarray(uncertainty) & np.isfinite(uncertainty_values)
        uncertainty_summary = {
            "valid_pixel_count": int(uncertainty_valid.sum()),
            "median_rms_error_m": float(np.median(uncertainty_values[uncertainty_valid])),
            "p90_rms_error_m": float(np.percentile(uncertainty_values[uncertainty_valid], 90)),
        }
    uncertainty_values[~uncertainty_valid] = np.nan

    height, width = elevation.shape
    observer_cells = build_observer_grid(height, width, observer_grid)
    samples = []
    for row, col in observer_cells:
            if not np.isfinite(elevation[row, col]):
                raise ValueError(f"Selected horizon observer has invalid elevation: row={row} col={col}")
            horizon, horizon_low, horizon_high, site = calculate_horizon_profile(
                elevation,
                transform,
                crs,
                row,
                col,
                elevation_rms_error=uncertainty_values,
            )
            samples.append({
                "sample_id": f"R{row:04d}_C{col:04d}",
                "row": row,
                "column": col,
                **site,
                "horizon_angles_deg_by_azimuth_0_to_359": [round(float(x), 4) for x in horizon],
                "horizon_low_sensitivity_deg_by_azimuth_0_to_359": [
                    round(float(x), 4) for x in horizon_low
                ],
                "horizon_high_sensitivity_deg_by_azimuth_0_to_359": [
                    round(float(x), 4) for x in horizon_high
                ],
                "horizon_profile_summary_deg": {
                    "minimum": float(np.min(horizon)),
                    "median": float(np.median(horizon)),
                    "p90": float(np.percentile(horizon, 90)),
                    "maximum": float(np.max(horizon)),
                },
            })

    session = requests.Session()
    kernel_manifest = download_kernels(session)
    spice.kclear()
    for name in KERNELS:
        spice.furnsh(str(KERNEL_DIR / name))
    start_et = spice.str2et(spice_utc_string(start))
    end_et = spice.str2et(spice_utc_string(end))
    step_seconds = step_minutes * 60
    et_values = build_sample_times(start_et, end_et, step_seconds)
    if len(et_values) > 11000:
        raise ValueError("Time grid exceeds 11,000 steps; increase the interval step.")

    visibility_by_site = [[] for _ in samples]
    sensitivity_low_visibility_by_site = [[] for _ in samples]
    sensitivity_high_visibility_by_site = [[] for _ in samples]
    sun_elevations_by_site = [[] for _ in samples]
    central_time_series = []
    for index, et in enumerate(et_values):
        timestamp = spice.et2utc(float(et), "ISOC", 3) + "Z"
        center_record = None
        for i, sample in enumerate(samples):
            azimuth, sun_elevation = local_sun_angles(
                float(et),
                sample["longitude_east_360_deg"],
                sample["latitude_planetocentric_deg"],
                sample["observer_elevation_m"],
            )
            local_horizon = conservative_horizon_at_azimuth(
                sample["horizon_angles_deg_by_azimuth_0_to_359"],
                azimuth,
            )
            local_horizon_low = conservative_horizon_at_azimuth(
                sample["horizon_low_sensitivity_deg_by_azimuth_0_to_359"],
                azimuth,
            )
            local_horizon_high = conservative_horizon_at_azimuth(
                sample["horizon_high_sensitivity_deg_by_azimuth_0_to_359"],
                azimuth,
            )
            illuminated = bool(sun_elevation > 0.0 and sun_elevation > local_horizon)
            sensitivity_low_illuminated = bool(
                sun_elevation > 0.0 and sun_elevation > local_horizon_high
            )
            sensitivity_high_illuminated = bool(
                sun_elevation > 0.0 and sun_elevation > local_horizon_low
            )
            visibility_by_site[i].append(illuminated)
            sensitivity_low_visibility_by_site[i].append(sensitivity_low_illuminated)
            sensitivity_high_visibility_by_site[i].append(sensitivity_high_illuminated)
            sun_elevations_by_site[i].append(sun_elevation)
            if i == 4:
                center_record = {
                    "utc": timestamp,
                    "sun_azimuth_deg": round(azimuth, 5),
                    "sun_elevation_geometric_deg": round(sun_elevation, 5),
                    "local_horizon_deg": round(float(local_horizon), 5),
                    "local_horizon_rms_sensitivity_low_deg": round(float(local_horizon_low), 5),
                    "local_horizon_rms_sensitivity_high_deg": round(float(local_horizon_high), 5),
                    "illuminated_after_local_horizon": illuminated,
                    "illumination_under_rms_sensitivity_low": sensitivity_low_illuminated,
                    "illumination_under_rms_sensitivity_high": sensitivity_high_illuminated,
                }
        if center_record is not None:
            central_time_series.append(center_record)

    summaries = []
    for sample, visible, low_visible, high_visible, elevations in zip(
        samples,
        visibility_by_site,
        sensitivity_low_visibility_by_site,
        sensitivity_high_visibility_by_site,
        sun_elevations_by_site,
    ):
        summary = {
            "sample_id": sample["sample_id"],
            "latitude_planetocentric_deg": sample["latitude_planetocentric_deg"],
            "longitude_east_360_deg": sample["longitude_east_360_deg"],
            "illuminated_time_fraction_pct": round(sum(visible) / len(visible) * 100.0, 4),
            "shadowed_time_fraction_pct": round((1 - sum(visible) / len(visible)) * 100.0, 4),
            "one_rms_sensitivity_low_illumination_fraction_pct": round(
                sum(low_visible) / len(low_visible) * 100.0, 4
            ),
            "one_rms_sensitivity_high_illumination_fraction_pct": round(
                sum(high_visible) / len(high_visible) * 100.0, 4
            ),
            "mean_geometric_sun_elevation_deg": round(float(np.mean(elevations)), 5),
            "minimum_geometric_sun_elevation_deg": round(float(np.min(elevations)), 5),
            "maximum_geometric_sun_elevation_deg": round(float(np.max(elevations)), 5),
            "longest_continuous_sampled_shadow_hours": round(
                longest_false_run(
                    visible,
                    [float(et - start_et) for et in et_values],
                ),
                4,
            ),
        }
        summaries.append(summary)

    illumination = np.asarray([x["illuminated_time_fraction_pct"] for x in summaries])
    spice.kclear()
    return {
        "schema_version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "status": "computed_preliminary_local_horizon_screen",
        "site": {
            "name": "Shackleton Rim / Site04",
            "source_coordinate": {
                "latitude_planetocentric_deg": -89.7668,
                "longitude_east_360_deg": 188.13,
                "source": "data/moon/shackleton_rim_lola.json Site04 coordinate record",
            },
            "terrain_source": "NASA GSFC PGDA LOLA Site04 final adjusted 5 m elevation GeoTIFF",
            "terrain_uncertainty_source": "NASA GSFC PGDA LOLA Site04 total elevation RMS-error GeoTIFF",
            "sample_design": "3 × 3 evenly spaced checkpoints over the 3,200 × 3,200 5 m Site04 grid; one complete 360-degree horizon profile per checkpoint.",
        },
        "mission_interval": {
            "start_utc": start.isoformat().replace("+00:00", "Z"),
            "end_utc": end.isoformat().replace("+00:00", "Z"),
            "time_step_minutes": step_minutes,
            "time_steps_including_exact_end_if_needed": len(et_values),
            "time_basis": TIME_SYSTEM,
            "ephemeris_time_basis": "SPICE ET/TDB converted from UTC using the pinned LSK",
        },
        "spice_configuration": {
            "ephemeris": "JPL DE440 short planetary/lunar ephemeris",
            "lunar_body_fixed_frame": FRAME,
            "frame_alignment": "MOON_ME_DE440_ME421 is closely aligned with the DE421 mean-Earth frame used by the Site04 LOLA coordinate product.",
            "light_time_correction": "NONE; geometric Sun vector used",
            "topographic_model": (
                "Local horizon from the co-registered Site04 5 m DEM using spherical-"
                "curvature-corrected topocentric line-of-sight angles, 10 m radial "
                "sampling and a conservative maximum of adjacent 1-degree azimuth bins."
            ),
            "kernel_manifest": kernel_manifest,
        },
        "terrain_sampling": {
            "dem_shape_rows_columns": [height, width],
            "pixel_size_m": [5.0, 5.0],
            "horizon_ray_step_m": HORIZON_STEP_M,
            "azimuth_bin_deg": HORIZON_AZIMUTH_BINS_DEG,
            "observer_grid_rows": observer_grid,
            "observer_grid_columns": observer_grid,
            "observer_count": len(samples),
            "observer_positions": [
                {k: v for k, v in sample.items() if k != "horizon_angles_deg_by_azimuth_0_to_359"}
                for sample in samples
            ],
            "elevation_rms_uncertainty_summary": uncertainty_summary,
            "uncertainty_method": (
                "One-RMS deterministic terrain perturbation scenarios. For the low-horizon "
                "scenario, each ray target is lowered by its source RMS error and the observer "
                "is raised by its RMS error; the high-horizon scenario applies the opposite "
                "perturbation. This is a sensitivity stress test, not a confidence interval, "
                "probability distribution, or formal bound because the RMS layer's error "
                "correlation structure is not modelled."
            ),
            "uncertainty_propagated_to_horizon_or_visibility": True,
            "uncertainty_interpretation": "One-RMS perturbation scenarios only; not probabilistic bounds or safety margins.",
        },
        "results": {
            "observer_count": len(summaries),
            "mean_illuminated_time_fraction_pct_across_observers": round(float(np.mean(illumination)), 4),
            "mean_one_rms_sensitivity_low_illumination_fraction_pct": round(
                float(np.mean([x["one_rms_sensitivity_low_illumination_fraction_pct"] for x in summaries])),
                4,
            ),
            "mean_one_rms_sensitivity_high_illumination_fraction_pct": round(
                float(np.mean([x["one_rms_sensitivity_high_illumination_fraction_pct"] for x in summaries])),
                4,
            ),
            "minimum_observer_illumination_fraction_pct": round(float(np.min(illumination)), 4),
            "median_observer_illumination_fraction_pct": round(float(np.median(illumination)), 4),
            "maximum_observer_illumination_fraction_pct": round(float(np.max(illumination)), 4),
            "observer_summaries": summaries,
            "central_observer_time_series": central_time_series,
        },
        "historical_wac_context_not_directly_comparable": {
            "reference_period": "2010-02-15 through 2011-02-05",
            "time_weighted_mean_illumination_frequency_pct": 24.855379850781286,
            "time_weighted_area_at_or_below_5pct_illumination": 60.61892919149735,
            "note": "Historical WAC image-derived frequency and this selected future mission interval use different periods and methods; report them side by side, not as a model validation without a common interval.",
        },
        "limitations": [
            "This is a nine-checkpoint local-horizon calculation inside the Site04 16 km square DEM, not a continuous illumination raster for the 29.6 km Shackleton comparison AOI.",
            "The 10 m ray step and 1-degree azimuth bins are sampling choices; narrow ridges and small obstacles can be missed. For off-grid Sun azimuths, the higher adjacent horizon bin is used conservatively.",
            "Horizon angles include spherical lunar curvature. The DEM elevation RMS raster is propagated through deterministic opposing one-RMS target/observer sensitivity scenarios; observer-height uncertainty, horizontal registration, error covariance and spatial correlation are not fully modelled.",
            "Shadow-run duration is the elapsed span between consecutive dark samples; brief illumination between time samples is unresolved.",
            "The calculation uses a geometric Sun vector without light-time correction and a spherical Moon radius matching the project raster CRS.",
            "The elevation RMS-error layer is propagated through deterministic opposing one-RMS target/observer perturbation scenarios. The resulting spread is not probabilistic because error correlation, bias, spatial covariance and registration uncertainty are not modeled.",
            "It does not incorporate LROC PSR polygons as a hard illumination mask, scattered light, reflected light, lander/rover obstruction, thermal inertia, power-system response or operational constraints.",
            "A sampled shadow interval does not prove permanent shadow, water ice, access, safe landing, rover traversability or mission suitability.",
            "Use of a future mission interval requires the operator to confirm the actual planned window and assumptions; this artifact is not generated for a mission unless those values are explicitly supplied.",
        ],
        "release_gate": {
            "mission_interval_explicitly_supplied": True,
            "SPICE_kernels_loaded": True,
            "local_horizon_from_5m_DEM_computed": True,
            "terrain_uncertainty_propagated": True,
            "terrain_uncertainty_method": "deterministic_one_rms_opposing_target_observer_sensitivity",
            "probabilistic_uncertainty_established": False,
            "independent_lunar_science_review": "awaiting",
            "operational_suitability": "not_established",
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start-utc", required=True, help="Mission start in ISO-8601 UTC, e.g. 2027-01-01T00:00:00Z")
    parser.add_argument("--end-utc", required=True, help="Mission end in ISO-8601 UTC, e.g. 2027-01-08T00:00:00Z")
    parser.add_argument("--step-minutes", type=int, default=30)
    parser.add_argument("--observer-grid", type=int, choices=(3, 5, 7), default=DEFAULT_OBSERVER_GRID,
                        help="Odd square observer grid across the 5 m Site04 tile (3=9, 5=25, 7=49 points)")
    args = parser.parse_args()
    validate_interval(args.start_utc, args.end_utc, args.step_minutes)

    report = run_model(args.start_utc, args.end_utc, args.step_minutes, args.observer_grid)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(OUT.relative_to(ROOT)),
        "status": report["status"],
        "mission_interval": report["mission_interval"],
        "observer_count": report["results"]["observer_count"],
        "mean_illumination_pct": report["results"]["mean_illuminated_time_fraction_pct_across_observers"],
        "kernel_count": len(kernel_manifest),
    }, indent=2))


if __name__ == "__main__":
    main()
