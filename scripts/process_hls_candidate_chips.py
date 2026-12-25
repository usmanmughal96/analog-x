#!/usr/bin/env python3
"""Create a bounded QA-aware HLS v2.0 chip pilot from selected Pakistan scenes.

Reads only the 16 predeclared seasonal scene IDs in the HLS metadata inventory.
Uses Microsoft Planetary Computer STAC and SAS-signed HTTPS COG range reads.
It does not download full granules, train a model, or run JEPA/Prithvi.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import Affine
from rasterio.warp import transform as transform_coordinates
from rasterio.windows import Window, bounds as window_bounds

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INVENTORY = ROOT / "data/pakistan/hls_temporal_inventory.json"
DEFAULT_SITES = ROOT / "scripts/sites.json"
DEFAULT_REGISTRY = ROOT / "data/source_registry.json"
DEFAULT_OUTPUT = ROOT / "data/pakistan/hls_candidate_chip_sample.npz"
DEFAULT_MANIFEST = ROOT / "data/pakistan/hls_candidate_chip_manifest.json"

PC_STAC = "https://planetarycomputer.microsoft.com/api/stac/v1"
PC_SAS_SIGN = "https://planetarycomputer.microsoft.com/api/sas/v1/sign"
PC_COLLECTIONS = {"HLSL30_2.0": "hls2-l30", "HLSS30_2.0": "hls2-s30"}
SITE_IDS = ("koh", "chagai_small_playas", "hamun_i_mashkel", "hispar_glacier")
SEASON_ORDER = ("DJF", "MAM", "JJA", "SON")
CHIP_SIZE = 128
PIXEL_SIZE_M = 30.0
REFLECTANCE_SCALE_FALLBACK = 0.0001
REFLECTANCE_FILL_FALLBACK = -9999
FMASK_FILL_FALLBACK = 255
USER_AGENT = "ANALOG-X/1.0 (bounded HLS candidate chip pilot)"

# Common blue/green/red/NIR/SWIR1/SWIR2 mapping across HLS L30 and S30.
BAND_ASSETS = {
    "HLSL30_2.0": {
        "blue": "B02", "green": "B03", "red": "B04",
        "nir": "B05", "swir1": "B06", "swir2": "B07",
    },
    "HLSS30_2.0": {
        "blue": "B02", "green": "B03", "red": "B04",
        "nir": "B8A", "swir1": "B11", "swir2": "B12",
    },
}
BAND_NAMES = ("blue", "green", "red", "nir", "swir1", "swir2")
FMASK_BITS = {
    "cloud": 1 << 1,
    "cloud_shadow_adjacent": 1 << 2,
    "cloud_shadow": 1 << 3,
    "snow_ice": 1 << 4,
    "water": 1 << 5,
}
AEROSOL_LEVELS = {0: "climatology", 1: "medium", 2: "low", 3: "high"}


class HLSChipError(RuntimeError):
    """Raised when a candidate cannot be safely processed."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def fetch_json(url: str, body: dict[str, Any] | None = None, timeout: int = 90) -> dict[str, Any]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    request = urllib.request.Request(
        url,
        data=data,
        method="POST" if data is not None else "GET",
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/geo+json, application/json",
            **({"Content-Type": "application/json"} if data is not None else {}),
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(10 * 1024 * 1024 + 1)
            if len(raw) > 10 * 1024 * 1024:
                raise HLSChipError("Planetary Computer JSON response exceeds the 10 MB safety limit")
    except urllib.error.HTTPError as exc:
        excerpt = exc.read(1000).decode("utf-8", "replace")
        raise HLSChipError(f"Planetary Computer HTTP {exc.code}: {excerpt}") from exc
    except urllib.error.URLError as exc:
        raise HLSChipError(f"Planetary Computer network error: {exc}") from exc
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HLSChipError(f"Planetary Computer returned invalid JSON: {exc}") from exc
    if not isinstance(parsed, dict):
        raise HLSChipError("Expected a JSON object from Planetary Computer")
    return parsed


def planet_computer_collection(nasa_collection: str) -> str:
    try:
        return PC_COLLECTIONS[nasa_collection]
    except KeyError as exc:
        raise HLSChipError(f"Unsupported HLS collection: {nasa_collection}") from exc


def band_asset_map(nasa_collection: str) -> dict[str, str]:
    try:
        return dict(BAND_ASSETS[nasa_collection])
    except KeyError as exc:
        raise HLSChipError(f"No common-band mapping for {nasa_collection}") from exc


def decode_fmask(values: np.ndarray, valid_source_mask: np.ndarray | None = None) -> dict[str, np.ndarray]:
    """Decode HLS Fmask v2.0 bits, preserving water and snow as separate masks."""
    qa = np.asarray(values, dtype=np.uint8)
    valid = qa != FMASK_FILL_FALLBACK
    if valid_source_mask is not None:
        valid &= np.asarray(valid_source_mask, dtype=bool)
    decoded: dict[str, np.ndarray] = {"qa_valid": valid}
    for name, bit in FMASK_BITS.items():
        decoded[name] = valid & ((qa & bit) != 0)
    aerosol = ((qa >> 6) & 0b11).astype(np.uint8)
    decoded["aerosol_level"] = np.where(valid, aerosol, 255).astype(np.uint8)
    decoded["high_aerosol"] = valid & (aerosol == 3)
    return decoded


def reflectance_scale_and_offset(
    scales: tuple[float, ...],
    offsets: tuple[float, ...],
) -> tuple[float, float, str]:
    """Use COG scale/offset metadata when non-default, else HLS v2.0 scale 0.0001."""
    scale = float(scales[0]) if scales else 1.0
    offset = float(offsets[0]) if offsets else 0.0
    if not math.isfinite(scale) or scale == 1.0:
        return REFLECTANCE_SCALE_FALLBACK, 0.0, "HLS v2.0 documented fallback"
    if not math.isfinite(offset):
        offset = 0.0
    return scale, offset, "COG band scale/offset metadata"


def normalise_reflectance(
    raw: np.ndarray,
    scale: float,
    offset: float,
    valid_source_mask: np.ndarray | None = None,
    fill_value: int = REFLECTANCE_FILL_FALLBACK,
) -> tuple[np.ndarray, np.ndarray]:
    values = np.asarray(raw)
    valid = np.isfinite(values) & (values != fill_value)
    if valid_source_mask is not None:
        valid &= np.asarray(valid_source_mask, dtype=bool)
    reflectance = values.astype(np.float32) * np.float32(scale) + np.float32(offset)
    reflectance[~valid] = np.nan
    return reflectance, valid


def resolve_asset(assets: dict[str, Any], asset_key: str) -> str:
    asset = assets.get(asset_key)
    if not isinstance(asset, dict) or not isinstance(asset.get("href"), str):
        raise HLSChipError(f"Planetary Computer item has no {asset_key} COG asset")
    return asset["href"]


def sign_asset_href(href: str, timeout: int = 60) -> str:
    url = PC_SAS_SIGN + "?" + urllib.parse.urlencode({"href": href})
    response = fetch_json(url, timeout=timeout)
    signed = response.get("href")
    if not isinstance(signed, str) or not signed.startswith("https://"):
        raise HLSChipError("Planetary Computer SAS signer returned no HTTPS href")
    return signed


def fetch_pc_items(
    candidates: list[dict[str, Any]],
    *,
    allow_missing: bool = False,
) -> dict[str, dict[str, Any]]:
    """Fetch candidate items by exact granule ID; optionally return partial mirror coverage."""
    grouped: dict[str, list[str]] = {}
    for candidate in candidates:
        collection = planet_computer_collection(candidate["collection"])
        grouped.setdefault(collection, []).append(candidate["scene_id"])

    found: dict[str, dict[str, Any]] = {}
    for collection, ids in sorted(grouped.items()):
        result = fetch_json(
            PC_STAC + "/search",
            body={"collections": [collection], "ids": sorted(set(ids)), "limit": 100},
        )
        features = result.get("features")
        if not isinstance(features, list):
            raise HLSChipError(f"Planetary Computer search for {collection} returned no features array")
        for item in features:
            if isinstance(item, dict) and isinstance(item.get("id"), str):
                found[item["id"]] = item
                found[item["id"].casefold()] = item

    missing = [
        row["scene_id"] for row in candidates
        if row["scene_id"] not in found and row["scene_id"].casefold() not in found
    ]
    if missing and not allow_missing:
        raise HLSChipError("Planetary Computer mirror omitted selected granules: " + ", ".join(missing[:8]))
    return found


def read_cog_window(
    signed_href: str,
    longitude: float,
    latitude: float,
    chip_size: int,
    *,
    categorical: bool,
    fallback_fill: int,
    reference_grid: dict[str, Any] | None = None,
) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    resampling = Resampling.nearest if categorical else Resampling.bilinear
    try:
        with rasterio.Env(
            GDAL_HTTP_MAX_RETRY=3,
            GDAL_HTTP_RETRY_DELAY=1,
            GDAL_HTTP_TIMEOUT=90,
            GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
        ):
            with rasterio.open(signed_href) as src:
                if src.crs is None or not src.crs.is_projected:
                    raise HLSChipError("HLS COG must use a projected CRS")
                if abs(abs(float(src.res[0])) - PIXEL_SIZE_M) > 0.5 or abs(abs(float(src.res[1])) - PIXEL_SIZE_M) > 0.5:
                    raise HLSChipError("HLS COG is not on the expected 30 m grid")
                xs, ys = transform_coordinates("EPSG:4326", src.crs, [longitude], [latitude])
                row, col = src.index(xs[0], ys[0])
                window = Window(col - chip_size // 2, row - chip_size // 2, chip_size, chip_size)
                nodata = src.nodata if src.nodata is not None else fallback_fill
                raw = src.read(
                    1, window=window, boundless=True, fill_value=nodata,
                    out_shape=(chip_size, chip_size), resampling=resampling,
                )
                source_mask = src.read_masks(
                    1, window=window, boundless=True,
                    out_shape=(chip_size, chip_size), resampling=Resampling.nearest,
                ) > 0
                transform = src.window_transform(window)
                grid = {
                    "crs": str(src.crs),
                    "transform": [float(x) for x in tuple(transform)[:6]],
                    "width": chip_size,
                    "height": chip_size,
                    "source_resolution": [float(x) for x in src.res],
                    "window_col_off": int(window.col_off),
                    "window_row_off": int(window.row_off),
                    "bounds": [float(x) for x in window_bounds(window, src.transform)],
                }
                if reference_grid is not None:
                    if grid["crs"] != reference_grid["crs"] or grid["transform"] != reference_grid["transform"]:
                        raise HLSChipError("HLS bands do not share an identical chip grid")
                if categorical:
                    array = raw.astype(np.uint8, copy=False)
                    valid = source_mask & (array != fallback_fill)
                    array = array.copy()
                    array[~valid] = np.uint8(fallback_fill)
                    return array, valid, {**grid, "nodata": int(nodata)}

                nodata_int = int(nodata) if nodata is not None else fallback_fill
                scale, offset, scale_source = reflectance_scale_and_offset(src.scales, src.offsets)
                array, valid = normalise_reflectance(raw, scale, offset, source_mask, nodata_int)
                return array, valid, {
                    **grid,
                    "nodata": nodata_int,
                    "scale_factor": scale,
                    "offset": offset,
                    "scale_source": scale_source,
                    "dtype": str(src.dtypes[0]),
                }
    except HLSChipError:
        raise
    except Exception as exc:
        # Do not include signed hrefs in exception messages; they contain SAS tokens.
        raise HLSChipError(f"Could not read the bounded HLS COG window ({type(exc).__name__}); signed URL details suppressed") from exc


def load_candidate_rows(inventory: dict[str, Any], sites: dict[str, Any]) -> list[dict[str, Any]]:
    if inventory.get("evidence_state") != "metadata_only":
        raise HLSChipError("HLS metadata inventory has an unexpected evidence state")
    rows: list[dict[str, Any]] = []
    for site_id in SITE_IDS:
        if site_id not in sites or site_id not in inventory.get("sites", {}):
            raise HLSChipError(f"Missing required site record: {site_id}")
        site = sites[site_id]
        seasonal = inventory["sites"][site_id].get("seasonal_candidate_set", {})
        season_rows = {row.get("season"): row for row in seasonal.get("seasons", [])}
        if set(season_rows) != set(SEASON_ORDER):
            raise HLSChipError(f"{site_id} does not have exactly one DJF/MAM/JJA/SON candidate")
        for season in SEASON_ORDER:
            candidate = season_rows[season]
            rows.append({
                "site_id": site_id,
                "site_name": site.get("name", site_id),
                "longitude": float(site["longitude"]),
                "latitude": float(site["latitude"]),
                "season": season,
                "season_year": int(seasonal["season_year"]),
                "scene_id": candidate["scene_id"],
                "date": candidate["date"],
                "collection": candidate["collection"],
                "tile_id": candidate["tile_id"],
                "scene_level_cloud_cover_percent": float(candidate["scene_level_cloud_cover_percent"]),
            })
    scene_ids = [row["scene_id"] for row in rows]
    if len(rows) != 16 or len(scene_ids) != len(set(scene_ids)):
        raise HLSChipError("Expected exactly 16 unique predeclared HLS candidate granules")
    return rows


def season_year_from_date(date_value: str) -> tuple[str, int]:
    date = datetime.strptime(date_value, "%Y-%m-%d").date()
    month = date.month
    if month in (12, 1, 2):
        return "DJF", date.year + (1 if month == 12 else 0)
    if month in (3, 4, 5):
        return "MAM", date.year
    if month in (6, 7, 8):
        return "JJA", date.year
    return "SON", date.year


def load_mirror_fallback_candidates(
    inventory: dict[str, Any],
    sites: dict[str, Any],
    selected: dict[str, Any],
    *,
    excluded_scene_ids: set[str] | None = None,
    limit: int = 12,
) -> list[dict[str, Any]]:
    """Find same-site/tile/collection/season alternatives for a missing mirror item."""
    site_id = selected["site_id"]
    site = sites.get(site_id)
    site_inventory = inventory.get("sites", {}).get(site_id)
    if not isinstance(site, dict) or not isinstance(site_inventory, dict):
        raise HLSChipError(f"Missing site metadata for HLS fallback: {site_id}")
    tile_id = selected.get("tile_id")
    if not tile_id:
        parts = selected["scene_id"].split(".")
        tile_id = parts[2] if len(parts) > 2 else None
    if not tile_id:
        raise HLSChipError(f"Cannot determine MGRS tile for {selected['scene_id']}")

    excluded = excluded_scene_ids or set()
    selected_date = datetime.strptime(selected["date"], "%Y-%m-%d").date()
    alternatives: list[dict[str, Any]] = []
    for scene in site_inventory.get("scenes", []):
        scene_id = scene.get("id")
        date_value = scene.get("date")
        if not isinstance(scene_id, str) or not isinstance(date_value, str):
            continue
        parts = scene_id.split(".")
        if len(parts) < 4 or parts[2] != tile_id:
            continue
        if scene.get("collection") != selected["collection"]:
            continue
        if scene_id in excluded or scene_id == selected["scene_id"]:
            continue
        season, season_year = season_year_from_date(date_value)
        if season != selected["season"]:
            continue
        alternatives.append({
            "site_id": site_id,
            "site_name": selected.get("site_name", site.get("name", site_id)),
            "longitude": float(site["longitude"]),
            "latitude": float(site["latitude"]),
            "season": season,
            "season_year": season_year,
            "scene_id": scene_id,
            "date": date_value,
            "collection": scene["collection"],
            "tile_id": tile_id,
            "scene_level_cloud_cover_percent": float(scene.get("cloud_cover_percent_scene_level", 100.0)),
        })

    alternatives.sort(key=lambda row: (
        row["season_year"] != selected["season_year"],
        row["scene_level_cloud_cover_percent"] >= 20.0,
        abs((datetime.strptime(row["date"], "%Y-%m-%d").date() - selected_date).days),
        row["scene_level_cloud_cover_percent"],
        -datetime.strptime(row["date"], "%Y-%m-%d").date().toordinal(),
    ))
    return alternatives[:max(0, limit)]


def resolve_mirror_candidates(
    candidates: list[dict[str, Any]],
    fallback_candidates: dict[str, list[dict[str, Any]]],
    pc_items: dict[str, dict[str, Any]],
    *,
    expected_count: int = 16,
) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    """Resolve each requested scene to an exact mirror item or a logged same-season fallback."""
    requested_ids = {row["scene_id"] for row in candidates}
    used_ids: set[str] = set()
    resolved: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for candidate in candidates:
        requested_id = candidate["scene_id"]
        item = pc_items.get(requested_id) or pc_items.get(requested_id.casefold())
        if isinstance(item, dict) and requested_id not in used_ids:
            chosen = dict(candidate)
            chosen["requested_scene_id"] = requested_id
            chosen["mirror_fallback_applied"] = False
            chosen["mirror_fallback_reason"] = None
            chosen["mirror_fallback_options_checked"] = 0
            selected_item = item
        else:
            options = fallback_candidates.get(requested_id, [])
            chosen = None
            selected_item = None
            for option in options:
                alternative_id = option["scene_id"]
                if alternative_id in requested_ids or alternative_id in used_ids:
                    continue
                alternative_item = pc_items.get(alternative_id) or pc_items.get(alternative_id.casefold())
                if isinstance(alternative_item, dict):
                    chosen = dict(option)
                    selected_item = alternative_item
                    chosen["requested_scene_id"] = requested_id
                    chosen["mirror_fallback_applied"] = True
                    chosen["mirror_fallback_reason"] = "requested CMR granule was not indexed in the Planetary Computer mirror; nearest same-site, same-tile, same-collection, same-season alternative selected"
                    chosen["mirror_fallback_options_checked"] = len(options)
                    break
            if chosen is None or selected_item is None:
                raise HLSChipError(f"No mirror-available same-season fallback for requested HLS granule {requested_id}")

        selected_id = chosen["scene_id"]
        if selected_id in used_ids:
            raise HLSChipError(f"Planetary Computer fallback reused a scene ID: {selected_id}")
        used_ids.add(selected_id)
        resolved.append((chosen, selected_item))

    if len(resolved) != expected_count or len(used_ids) != expected_count:
        raise HLSChipError(f"Mirror resolution must produce exactly {expected_count} unique seasonal scene IDs")
    return resolved


def load_reusable_pilot(
    inventory_path: Path,
    sites_path: Path,
    output_path: Path,
    manifest_path: Path,
) -> dict[str, Any] | None:
    """Reuse an already-complete chip set only when all current inputs/hashes match."""
    if not output_path.is_file() or not manifest_path.is_file():
        return None
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    sampling = manifest.get("sampling_design", {})
    processing = manifest.get("processing", {})
    output = manifest.get("output", {})
    if manifest.get("status") != "partially_processed":
        return None
    if sampling.get("inventory_sha256") != sha256_file(inventory_path):
        return None
    if sampling.get("sites_sha256") != sha256_file(sites_path):
        return None
    if sampling.get("processor_sha256") != sha256_file(Path(__file__)):
        return None
    if processing.get("chip_count") != 16 or processing.get("unique_scene_ids") != 16:
        return None
    if output.get("npz_sha256") != sha256_file(output_path):
        return None
    return manifest


def update_registry(registry_path: Path, generated_at: str, manifest: dict[str, Any]) -> None:
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    sources = registry.get("sources")
    if not isinstance(sources, list):
        raise HLSChipError("Source registry has no sources array")
    source_id = "microsoft_planetary_computer_hls_candidate_chip_pilot"
    source = next((row for row in sources if row.get("id") == source_id), None)
    if source is None:
        source = {
            "id": source_id,
            "name": "Bounded NASA HLS v2.0 seasonal reflectance and Fmask chip pilot",
            "provider": "Microsoft Planetary Computer Azure mirror of NASA LP DAAC HLS v2.0",
            "state": "partially_processed",
            "data_type": "Small 128x128 30 m multi-band surface-reflectance and Fmask chip arrays",
            "resolution": "30 m; four 128x128 windows per site, six common spectral bands plus Fmask masks",
            "coverage": "Four Pakistan reference windows; 16 selected HLS L30/S30 granules across DJF/MAM/JJA/SON, season-year 2026",
            "artifacts": [],
            "url": "https://planetarycomputer.microsoft.com/dataset/group/hls2",
            "limitations": [],
        }
        sources.append(source)
    source["state"] = "partially_processed"
    source["last_retrieved_utc"] = generated_at
    source["chip_count"] = manifest["processing"]["chip_count"]
    source["unique_scene_ids"] = manifest["processing"]["unique_scene_ids"]
    source["chip_shape"] = manifest["processing"]["chip_shape"]
    source["bands"] = manifest["processing"]["band_names"]
    source["processed_reflectance_pixels"] = manifest["processing"]["processed_reflectance_pixels"]
    source["processed_fmask_pixels"] = manifest["processing"]["processed_fmask_pixels"]
    source["mirror_fallback_count"] = manifest["sampling_design"]["mirror_fallback_count"]
    source["actual_season_years"] = manifest["sampling_design"]["actual_season_years"]
    source["mirror_fallbacks"] = manifest["sampling_design"]["mirror_fallbacks"]
    source["coverage"] = (
        "Four Pakistan reference windows; 16 mirror-available HLS L30/S30 granules across DJF/MAM/JJA/SON; "
        f"actual season-years {manifest['sampling_design']['actual_season_years']}; "
        f"{manifest['sampling_design']['mirror_fallback_count']} logged same-site/tile/collection/season mirror substitutions"
    )
    source["artifacts"] = sorted(set(source.get("artifacts", [])) | {
        "scripts/process_hls_candidate_chips.py",
        "tests/test_hls_candidate_chips.py",
        ".github/workflows/hls-candidate-chip-pilot.yml",
        "data/pakistan/hls_candidate_chip_manifest.json",
        "data/pakistan/hls_candidate_chip_sample.npz",
        "docs/HLS_TEMPORAL_INVENTORY.md",
    })
    source["limitations"] = [
        "This is a bounded 16-scene chip pilot, not a representative HLS time series or a validated Earth analogue dataset.",
        "Each 128x128 chip is centred on a representative site coordinate, not a surveyed sample polygon or instrument footprint.",
        "Cloud, cloud-adjacency and cloud-shadow pixels are excluded from the clear-observation reflectance arrays; snow and water are retained as separate masks.",
        "Scene-level cloud metadata is not a pixel-level Fmask fraction; pixel QA is measured separately in the manifest.",
        "Aerosol levels are decoded and reported but not automatically excluded; high aerosol may affect reflectance quality.",
        "No independent field labels, field measurements, reviewer decisions, JEPA/Prithvi inference or analogue accuracy claims are produced.",
        "Source COGs are accessed by short-lived SAS-signed HTTPS range reads; full source tiles and signed tokens are not stored in the repository.",
        "Preserve the original NASA HLS v2.0 dataset citation; Microsoft Planetary Computer is a hosting/access route, not a new science source.",
    ]
    registry_path.write_text(json.dumps(registry, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def run(
    inventory_path: Path = DEFAULT_INVENTORY,
    sites_path: Path = DEFAULT_SITES,
    output_path: Path = DEFAULT_OUTPUT,
    manifest_path: Path = DEFAULT_MANIFEST,
    registry_path: Path = DEFAULT_REGISTRY,
    chip_size: int = CHIP_SIZE,
) -> dict[str, Any]:
    # CLI paths are often repository-relative; normalise once before hashing,
    # writing manifests and comparing artifacts against the absolute repository root.
    inventory_path = inventory_path.expanduser().resolve()
    sites_path = sites_path.expanduser().resolve()
    output_path = output_path.expanduser().resolve()
    manifest_path = manifest_path.expanduser().resolve()
    registry_path = registry_path.expanduser().resolve()

    if chip_size < 32 or chip_size > 256 or chip_size % 16 != 0:
        raise ValueError("chip_size must be 32..256 and divisible by 16")
    inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
    sites = json.loads(sites_path.read_text(encoding="utf-8"))
    reusable = load_reusable_pilot(inventory_path, sites_path, output_path, manifest_path)
    if reusable is not None:
        update_registry(registry_path, reusable["generated_at_utc"], reusable)
        return reusable
    candidates = load_candidate_rows(inventory, sites)
    requested_ids = {row["scene_id"] for row in candidates}
    pc_items = fetch_pc_items(candidates, allow_missing=True)
    missing_candidates = [
        row for row in candidates
        if row["scene_id"] not in pc_items and row["scene_id"].casefold() not in pc_items
    ]
    fallback_candidates = {
        row["scene_id"]: load_mirror_fallback_candidates(
            inventory, sites, row, excluded_scene_ids=requested_ids, limit=12,
        )
        for row in missing_candidates
    }
    fallback_pool = [
        option for options in fallback_candidates.values() for option in options
    ]
    if fallback_pool:
        pc_items.update(fetch_pc_items(fallback_pool, allow_missing=True))
    resolved_candidates = resolve_mirror_candidates(candidates, fallback_candidates, pc_items)

    arrays: dict[str, np.ndarray] = {}
    chip_rows: list[dict[str, Any]] = []
    for candidate, item in resolved_candidates:
        scene_id = candidate["scene_id"]
        expected_collection = planet_computer_collection(candidate["collection"])
        if item.get("collection") != expected_collection:
            raise HLSChipError(f"Planetary Computer collection mismatch for {scene_id}")
        assets = item.get("assets")
        if not isinstance(assets, dict):
            raise HLSChipError(f"Planetary Computer item has no assets object: {scene_id}")

        asset_map = band_asset_map(candidate["collection"])
        reflectance_bands: list[np.ndarray] = []
        valid_bands: list[np.ndarray] = []
        band_metadata: dict[str, Any] = {}
        reference_grid: dict[str, Any] | None = None

        for band_name in BAND_NAMES:
            asset_key = asset_map[band_name]
            unsigned_href = resolve_asset(assets, asset_key)
            signed_href = sign_asset_href(unsigned_href)
            array, valid, meta = read_cog_window(
                signed_href,
                candidate["longitude"],
                candidate["latitude"],
                chip_size,
                categorical=False,
                fallback_fill=REFLECTANCE_FILL_FALLBACK,
                reference_grid=reference_grid,
            )
            reference_grid = reference_grid or {"crs": meta["crs"], "transform": meta["transform"]}
            reflectance_bands.append(array)
            valid_bands.append(valid)
            band_metadata[band_name] = {
                "asset_key": asset_key,
                "source_href": unsigned_href,
                "scale_factor": meta["scale_factor"],
                "offset": meta["offset"],
                "scale_source": meta["scale_source"],
                "dtype": meta["dtype"],
                "nodata": meta["nodata"],
                "source_resolution": meta["source_resolution"],
            }

        fmask_key = next((key for key in assets if key.casefold() == "fmask"), None)
        if fmask_key is None:
            raise HLSChipError(f"Planetary Computer item has no Fmask asset: {scene_id}")
        fmask_href = sign_asset_href(resolve_asset(assets, fmask_key))
        fmask, fmask_valid, fmask_meta = read_cog_window(
            fmask_href,
            candidate["longitude"],
            candidate["latitude"],
            chip_size,
            categorical=True,
            fallback_fill=FMASK_FILL_FALLBACK,
            reference_grid=reference_grid,
        )

        reflectance = np.stack(reflectance_bands).astype(np.float32, copy=False)
        valid_reflectance = np.logical_and.reduce(valid_bands)
        qa = decode_fmask(fmask, fmask_valid)
        clear_observation = valid_reflectance & qa["qa_valid"] & ~(
            qa["cloud"] | qa["cloud_shadow_adjacent"] | qa["cloud_shadow"]
        )
        clear_land = clear_observation & ~qa["snow_ice"] & ~qa["water"]

        masked_reflectance = reflectance.copy()
        masked_reflectance[:, ~clear_observation] = np.nan
        prefix = f"{candidate['site_id']}__{candidate['season'].lower()}"
        arrays[f"{prefix}__reflectance"] = masked_reflectance
        arrays[f"{prefix}__fmask"] = fmask
        arrays[f"{prefix}__valid_reflectance"] = valid_reflectance
        arrays[f"{prefix}__clear_observation"] = clear_observation
        arrays[f"{prefix}__clear_land"] = clear_land
        arrays[f"{prefix}__water"] = qa["water"]
        arrays[f"{prefix}__snow_ice"] = qa["snow_ice"]
        arrays[f"{prefix}__high_aerosol"] = qa["high_aerosol"]
        arrays[f"{prefix}__aerosol_level"] = qa["aerosol_level"]

        total = chip_size * chip_size
        fmask_count = int(np.count_nonzero(qa["qa_valid"]))
        valid_reflectance_count = int(np.count_nonzero(valid_reflectance))
        clear_count = int(np.count_nonzero(clear_observation))
        water_count = int(np.count_nonzero(qa["water"]))
        snow_count = int(np.count_nonzero(qa["snow_ice"]))
        if valid_reflectance_count == 0 or fmask_count == 0:
            raise HLSChipError(f"Chip has no valid reflectance/Fmask pixels: {scene_id}")

        chip_rows.append({
            **candidate,
            "planetary_computer_collection": item.get("collection"),
            "planetary_computer_item_id": item.get("id"),
            "chip_key_prefix": prefix,
            "chip_shape": [len(BAND_NAMES), chip_size, chip_size],
            "fmask_shape": [chip_size, chip_size],
            "band_names": list(BAND_NAMES),
            "band_asset_metadata": band_metadata,
            "fmask_asset_key": fmask_key,
            "grid": {
                "crs": reference_grid["crs"],
                "transform": fmask_meta["transform"],
                "bounds": fmask_meta["bounds"],
                "source_resolution": fmask_meta["source_resolution"],
                "pixel_size_m": PIXEL_SIZE_M,
            },
            "pixel_quality": {
                "total_pixels": total,
                "valid_reflectance_pixels": valid_reflectance_count,
                "valid_fmask_pixels": fmask_count,
                "clear_observation_pixels": clear_count,
                "clear_land_pixels": int(np.count_nonzero(clear_land)),
                "water_pixels": water_count,
                "snow_ice_pixels": snow_count,
                "cloud_pixels": int(np.count_nonzero(qa["cloud"])),
                "cloud_adjacent_pixels": int(np.count_nonzero(qa["cloud_shadow_adjacent"])),
                "cloud_shadow_pixels": int(np.count_nonzero(qa["cloud_shadow"])),
                "high_aerosol_pixels": int(np.count_nonzero(qa["high_aerosol"])),
                "valid_reflectance_fraction": round(valid_reflectance_count / total, 6),
                "clear_observation_fraction": round(clear_count / total, 6),
                "clear_land_fraction": round(int(np.count_nonzero(clear_land)) / total, 6),
                "water_fraction": round(water_count / max(1, fmask_count), 6),
                "snow_ice_fraction": round(snow_count / max(1, fmask_count), 6),
                "cloud_fraction": round(int(np.count_nonzero(qa["cloud"])) / max(1, fmask_count), 6),
                "high_aerosol_fraction": round(int(np.count_nonzero(qa["high_aerosol"])) / max(1, fmask_count), 6),
            },
        })

    output_path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(output_path, **arrays)
    generated_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    report = {
        "schema_version": "1.0.0",
        "project": "ANALOG-X",
        "status": "partially_processed",
        "generated_at_utc": generated_at,
        "provider": "Microsoft Planetary Computer Azure mirror of NASA LP DAAC HLS v2.0",
        "access_method": {
            "catalogue": PC_STAC,
            "asset_access": "Planetary Computer SAS-signed Azure COG HTTPS range reads",
            "requires_earthdata_login_secret_in_repository": False,
            "full_tile_cogs_downloaded": False,
            "full_tile_cogs_note": "Only bounded 128x128 windows were read from the COG assets.",
        },
        "sampling_design": {
            "inventory_source": "data/pakistan/hls_temporal_inventory.json",
            "inventory_sha256": sha256_file(inventory_path),
            "sites_sha256": sha256_file(sites_path),
            "processor_sha256": sha256_file(Path(__file__)),
            "season_year": 2026,
            "requested_season_year": 2026,
            "actual_season_years": sorted({row["season_year"] for row in chip_rows}),
            "requested_scene_ids": [row["requested_scene_id"] for row in chip_rows],
            "selected_scene_ids": [row["scene_id"] for row in chip_rows],
            "site_count": 4,
            "mirror_fallback_count": sum(bool(row["mirror_fallback_applied"]) for row in chip_rows),
            "mirror_fallback_policy": "If a preferred CMR granule is absent from the Planetary Computer mirror, use the lowest-cloud same-site/tile/collection/season candidate closest in date, preferring the requested season-year; log both requested and selected IDs.",
            "mirror_fallbacks": [
                {
                    "site_id": row["site_id"],
                    "season": row["season"],
                    "requested_scene_id": row["requested_scene_id"],
                    "selected_scene_id": row["scene_id"],
                    "selected_date": row["date"],
                    "reason": row["mirror_fallback_reason"],
                }
                for row in chip_rows if row["mirror_fallback_applied"]
            ],
            "chip_count": len(chip_rows),
            "unique_scene_ids": len({row["scene_id"] for row in chip_rows}),
            "candidate_frame_slots": len(chip_rows),
            "chip_size_pixels": chip_size,
            "pixel_size_m": PIXEL_SIZE_M,
            "spatial_support_m": round(chip_size * PIXEL_SIZE_M, 2),
            "site_reference_coordinates_are_surveyed": False,
        },
        "processing": {
            "chip_count": len(chip_rows),
            "unique_scene_ids": len({row["scene_id"] for row in chip_rows}),
            "chip_shape": [len(BAND_NAMES), chip_size, chip_size],
            "band_names": list(BAND_NAMES),
            "processed_reflectance_pixels": len(chip_rows) * len(BAND_NAMES) * chip_size * chip_size,
            "processed_fmask_pixels": len(chip_rows) * chip_size * chip_size,
            "reflectance_scale_fallback": REFLECTANCE_SCALE_FALLBACK,
            "fmask_decoded": True,
            "clear_observation_mask_created": True,
            "water_and_snow_retained_as_separate_masks": True,
            "jepa_or_prithvi_inference_runs": 0,
        },
        "fmask_interpretation": {
            "bit_1": "cloud",
            "bit_2": "cloud/shadow adjacency",
            "bit_3": "cloud shadow",
            "bit_4": "snow/ice",
            "bit_5": "water",
            "bits_6_7": "aerosol level: 00 climatology, 10 low, 01 medium, 11 high",
            "bit_0": "reserved / not used in HLS v2.0",
        },
        "quality_policy": {
            "primary_reflectance_mask": ["invalid band/fill pixels", "cloud", "cloud/shadow adjacency", "cloud shadow"],
            "snow_ice_policy": "Retained as a separate mask; excluded only from clear_land_mask so glacier surface remains inspectable.",
            "water_policy": "Retained as a separate mask; excluded only from clear_land_mask so playa/water signal remains inspectable.",
            "aerosol_policy": "Aerosol levels are decoded and reported; high aerosol is flagged but not automatically excluded.",
            "scale_policy": "Use COG scale/offset metadata when meaningful; otherwise apply HLS v2.0 reflectance scale factor 0.0001 and offset 0.",
        },
        "interpretation": (
            "Bounded pixel-processing pilot: 16 128x128 chips, six common surface-reflectance bands "
            "and Fmask-derived masks. Any mirror-availability substitution is logged at scene level and "
            "preserves the same site, tile, collection and season. This is not a representative time series, "
            "ground-truth validation, material classification, analogue verdict, or a Prithvi/JEPA model run."
        ),
        "chips": chip_rows,
        "output": {
            "npz_path": output_path.relative_to(ROOT).as_posix(),
            "npz_bytes": output_path.stat().st_size,
            "npz_sha256": sha256_file(output_path),
        },
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    update_registry(registry_path, generated_at, report)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, default=ROOT / "data/pakistan/hls_temporal_inventory.json")
    parser.add_argument("--sites", type=Path, default=ROOT / "scripts/sites.json")
    parser.add_argument("--output", type=Path, default=ROOT / "data/pakistan/hls_candidate_chip_sample.npz")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data/pakistan/hls_candidate_chip_manifest.json")
    parser.add_argument("--registry", type=Path, default=ROOT / "data/source_registry.json")
    parser.add_argument("--chip-size", type=int, default=CHIP_SIZE)
    args = parser.parse_args()
    try:
        report = run(args.inventory, args.sites, args.output, args.manifest, args.registry, args.chip_size)
    except Exception as exc:
        raise SystemExit(f"HLS candidate chip pilot failed closed: {type(exc).__name__}: {exc}") from exc
    print(json.dumps({
        "status": report["status"],
        "chip_count": report["processing"]["chip_count"],
        "unique_scene_ids": report["processing"]["unique_scene_ids"],
        "shape": report["processing"]["chip_shape"],
        "npz": report["output"],
        "manifest": str(args.manifest),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
