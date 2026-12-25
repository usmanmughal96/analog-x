#!/usr/bin/env python3
"""Discover a reproducible multi-year HLS v2.0 scene inventory for Pakistan sites.

Metadata discovery only: no reflectance/QA rasters, indices, labels or JEPA.
"""
from __future__ import annotations
import argparse, json, math, re, time, urllib.error, urllib.parse, urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "data/pakistan/hls_temporal_inventory.json"
DEFAULT_REGISTRY = ROOT / "data/source_registry.json"
API = "https://cmr.earthdata.nasa.gov/stac/LPCLOUD/search"
CMR_GRANULES_API = "https://cmr.earthdata.nasa.gov/search/granules.json"
COLLECTIONS = ("HLSL30_2.0", "HLSS30_2.0")
CMR_COLLECTION_IDS = ("C2021957657-LPCLOUD", "C2021957295-LPCLOUD")
CMR_PAGE_SIZE = 500
START_DATETIME = "2018-01-01T00:00:00Z"
END_DATETIME = "2026-12-24T23:59:59Z"
BBOX_PADDING_DEGREES = 0.05
PAGE_LIMIT = 50
MAX_PAGES_PER_SITE = 60
USER_AGENT = "ANALOG-X/1.0 (NASA HLS metadata discovery; no raster downloads)"
SITE_IDS = ("koh", "chagai_small_playas", "hamun_i_mashkel", "hispar_glacier")


class CMRClient:
    def __init__(self, timeout: int = 90):
        self.timeout = timeout

    def post_json(self, url: str, body: dict[str, Any]) -> dict[str, Any]:
        request = urllib.request.Request(
            url, data=json.dumps(body).encode("utf-8"), method="POST",
            headers={"User-Agent": USER_AGENT, "Accept": "application/geo+json, application/json",
                     "Content-Type": "application/json"})
        return self._read(request)

    def get_json(self, url: str) -> dict[str, Any]:
        request = urllib.request.Request(
            url, method="GET",
            headers={"User-Agent": USER_AGENT, "Accept": "application/geo+json, application/json"})
        return self._read(request)

    def _read(self, request: urllib.request.Request) -> dict[str, Any]:
        retryable_statuses = {429, 500, 502, 503, 504}
        last_error: Exception | None = None
        for attempt in range(4):
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    raw = response.read(20 * 1024 * 1024 + 1)
                    if len(raw) > 20 * 1024 * 1024:
                        raise ValueError("CMR-STAC response exceeds the 20 MB safety limit")
                    if response.status < 200 or response.status >= 300:
                        raise ValueError(f"CMR-STAC HTTP {response.status}")
                break
            except urllib.error.HTTPError as exc:
                excerpt = exc.read(1000).decode("utf-8", "replace")
                last_error = RuntimeError(f"CMR-STAC HTTP {exc.code}: {excerpt}")
                if exc.code not in retryable_statuses or attempt == 3:
                    raise last_error from exc
            except urllib.error.URLError as exc:
                last_error = RuntimeError(f"CMR-STAC network error: {exc}")
                if attempt == 3:
                    raise last_error from exc
            if attempt < 3:
                # Bounded 1s, 2s, 4s backoff; no unbounded retries or API hammering.
                time.sleep(2 ** attempt)
        else:
            raise last_error or RuntimeError("CMR-STAC request failed after bounded retries")
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"CMR-STAC returned invalid JSON: {exc}") from exc


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    value = float(value)
    return value if math.isfinite(value) else None


def site_bbox(site: dict[str, Any], padding: float = BBOX_PADDING_DEGREES) -> list[float]:
    lat, lon = _number(site.get("latitude")), _number(site.get("longitude"))
    if lat is None or lon is None or not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
        raise ValueError(f"Invalid site coordinate for {site.get('name', 'unnamed site')}")
    if padding <= 0 or padding > 0.25:
        raise ValueError("HLS search padding must be >0 and <=0.25 degrees")
    return [round(lon-padding, 6), round(lat-padding, 6),
            round(lon+padding, 6), round(lat+padding, 6)]


def page_items(page: dict[str, Any]) -> list[dict[str, Any]]:
    features = page.get("features")
    if not isinstance(features, list) or not all(isinstance(x, dict) for x in features):
        raise ValueError("CMR-STAC page has no valid features array")
    return features


def next_page_link(page: dict[str, Any]) -> dict[str, Any] | None:
    links = page.get("links", [])
    if not isinstance(links, list):
        raise ValueError("CMR-STAC links field is not an array")
    return next((x for x in links if isinstance(x, dict) and x.get("rel") == "next"), None)


def summarize_item(item: dict[str, Any]) -> dict[str, Any]:
    properties = item.get("properties") or {}
    if not isinstance(properties, dict):
        raise ValueError("HLS item properties must be an object")
    item_id = item.get("id")
    if not isinstance(item_id, str) or not item_id:
        raise ValueError("HLS item has no identifier")
    acquired = properties.get("datetime") or properties.get("start_datetime")
    if not isinstance(acquired, str) or not acquired:
        raise ValueError(f"HLS item {item_id} has no acquisition datetime")
    cloud = _number(properties.get("eo:cloud_cover"))
    assets = item.get("assets") or {}
    if not isinstance(assets, dict):
        assets = {}
    links = item.get("links") or []
    self_link = next((x.get("href") for x in links
                      if isinstance(x, dict) and x.get("rel") == "self" and x.get("href")), None)
    return {
        "id": item_id,
        "collection": item.get("collection") or "unknown",
        "datetime": acquired,
        "date": acquired[:10],
        "year": acquired[:4],
        "month": acquired[:7],
        "cloud_cover_percent_scene_level": cloud,
        "platform": properties.get("platform"),
        "tile_id": (properties.get("hls:tile_id") or properties.get("HLS:TileID")
                    or properties.get("mgrs:tile") or properties.get("tile_id")),
        "processing_version": properties.get("version") or properties.get("HLS:PRODUCT_URI"),
        "asset_keys_only": sorted(assets.keys()),
        "item_url": self_link,
        "low_scene_cloud_flag_lt_20_percent": cloud is not None and cloud < 20,
    }


def summarize_cmr_granule(item: dict[str, Any]) -> dict[str, Any]:
    """Normalize a classic CMR granule record to the same inventory schema as STAC."""
    granule_id = item.get("producer_granule_id") or item.get("title")
    if not isinstance(granule_id, str) or not granule_id:
        raise ValueError("CMR granule has no producer_granule_id/title")
    acquired = item.get("time_start")
    if not isinstance(acquired, str) or not acquired:
        raise ValueError(f"CMR granule {granule_id} has no time_start")
    collection_id = item.get("collection_concept_id")
    collection = {
        "C2021957657-LPCLOUD": "HLSL30_2.0",
        "C2021957295-LPCLOUD": "HLSS30_2.0",
    }.get(collection_id, str(collection_id or "unknown"))
    cloud_raw = item.get("cloud_cover")
    cloud = _number(cloud_raw)
    if cloud is None and isinstance(cloud_raw, str) and cloud_raw.strip():
        try:
            cloud = _number(float(cloud_raw.strip()))
        except ValueError:
            cloud = None
    match = re.search(r"\.(T[A-Z0-9]+)\.", granule_id)
    related = item.get("links") or item.get("related_urls") or []
    asset_keys = []
    if isinstance(related, list):
        for link in related:
            if isinstance(link, dict):
                kind = str(link.get("type") or link.get("rel") or "related").lower()
                asset_keys.append("data" if "get data" in kind or "data#" in kind else kind.replace(" ", "_"))
    return {
        "id": granule_id,
        "collection": collection,
        "datetime": acquired,
        "date": acquired[:10],
        "year": acquired[:4],
        "month": acquired[:7],
        "cloud_cover_percent_scene_level": cloud,
        "platform": item.get("platform") or None,
        "tile_id": match.group(1) if match else None,
        "processing_version": item.get("version_id") or "2.0",
        "asset_keys_only": sorted(set(asset_keys)),
        "item_url": f"https://cmr.earthdata.nasa.gov/search/concepts/{item.get('id')}.json" if item.get("id") else None,
        "low_scene_cloud_flag_lt_20_percent": cloud is not None and cloud < 20,
    }


def search_site_cmr_rest(site_id: str, site: dict[str, Any], client: Any,
                          start: str = START_DATETIME, end: str = END_DATETIME,
                          max_pages: int = MAX_PAGES_PER_SITE) -> dict[str, Any]:
    """Fallback to NASA's documented CMR granule-search REST API if CMR-STAC is unavailable."""
    bbox = site_bbox(site)
    temporal = f"{start},{end}"
    entries: list[dict[str, Any]] = []
    page_count = 0
    expected_hits: int | None = None
    for page_num in range(1, max_pages + 1):
        params = [
            ("entry_id[]", "HLSL30_2.0"),
            ("entry_id[]", "HLSS30_2.0"),
            ("temporal", temporal),
            ("bounding_box", ",".join(str(value) for value in bbox)),
            ("page_size", str(CMR_PAGE_SIZE)),
            ("page_num", str(page_num)),
        ]
        url = CMR_GRANULES_API + "?" + urllib.parse.urlencode(params)
        response = client.get_json(url)
        feed = response.get("feed") if isinstance(response, dict) else None
        if not isinstance(feed, dict) or not isinstance(feed.get("entry"), list):
            raise ValueError("Classic CMR granule response has no feed.entry array")
        page_entries = feed["entry"]
        if not all(isinstance(row, dict) for row in page_entries):
            raise ValueError("Classic CMR response contains a non-object granule")
        entries.extend(page_entries)
        page_count += 1
        try:
            expected_hits = int(feed.get("hits")) if feed.get("hits") is not None else expected_hits
        except (TypeError, ValueError):
            pass
        if len(page_entries) < CMR_PAGE_SIZE or (expected_hits is not None and len(entries) >= expected_hits):
            break

    truncated = expected_hits is not None and len(entries) < expected_hits
    if page_count >= max_pages and expected_hits is None and len(entries) >= page_count * CMR_PAGE_SIZE:
        truncated = True
    by_id = {row["id"]: row for row in (summarize_cmr_granule(x) for x in entries)}
    scenes = sorted(by_id.values(), key=lambda x: (x["datetime"], x["collection"], x["id"]))
    years = Counter(x["year"] for x in scenes)
    collections = Counter(x["collection"] for x in scenes)
    months = Counter(x["month"] for x in scenes)
    dates = sorted({x["date"] for x in scenes})
    return {
        "site_id": site_id, "site_name": site.get("name"), "country": site.get("country"),
        "reference_coordinate": {"latitude": site["latitude"], "longitude": site["longitude"]},
        "coordinate_warning": "Search buffer around a representative reference point, not a surveyed field boundary or sample footprint.",
        "search_bbox_wgs84": bbox, "bbox_padding_degrees": BBOX_PADDING_DEGREES,
        "datetime_range": f"{start}/{end}", "collections": list(COLLECTIONS),
        "catalogue_api": "NASA CMR granule-search REST fallback",
        "page_count": page_count, "pagination_truncated": truncated,
        "scene_count": len(scenes), "unique_acquisition_dates": len(dates),
        "date_range_returned": [dates[0], dates[-1]] if dates else None,
        "low_scene_cloud_count_lt_20_percent": sum(x["low_scene_cloud_flag_lt_20_percent"] for x in scenes),
        "scenes_by_year": dict(sorted(years.items())),
        "scenes_by_collection": dict(sorted(collections.items())),
        "scenes_by_month": dict(sorted(months.items())),
        "seasonal_candidate_set": build_seasonal_candidate_set(scenes),
        "scenes": scenes,
    }


def _request_page(client: Any, url: str, method: str, body: dict[str, Any] | None) -> dict[str, Any]:
    if method.upper() == "POST":
        if body is None:
            raise ValueError("CMR-STAC POST pagination link has no request body")
        return client.post_json(url, body)
    if method.upper() == "GET":
        return client.get_json(url)
    raise ValueError(f"Unsupported CMR-STAC pagination method: {method}")


def _hls_season(month: int) -> str:
    if month in (12, 1, 2):
        return "DJF"
    if month in (3, 4, 5):
        return "MAM"
    if month in (6, 7, 8):
        return "JJA"
    return "SON"


def build_seasonal_candidate_set(scenes: list[dict[str, Any]],
                                 cloud_threshold_percent: float = 20.0) -> dict[str, Any]:
    """Select one metadata-only scene per season, holding year/tile/collection constant.

    December is assigned to the following season-year so DJF spans December–February.
    Scene-level cloud cover is only a ranking aid, never a substitute for pixel QA/Fmask.
    """
    groups: dict[tuple[int, str, str], dict[str, dict[str, Any]]] = {}
    for scene in scenes:
        date_text = scene.get("date")
        item_id = scene.get("id")
        cloud = _number(scene.get("cloud_cover_percent_scene_level"))
        if not isinstance(date_text, str) or len(date_text) < 10 or not isinstance(item_id, str):
            continue
        try:
            year, month = int(date_text[:4]), int(date_text[5:7])
        except ValueError:
            continue
        if not 1 <= month <= 12 or cloud is None:
            continue
        tile = scene.get("tile_id")
        if not tile:
            match = re.search(r"\.(T[A-Z0-9]+)\.", item_id)
            tile = match.group(1) if match else None
        collection = scene.get("collection")
        if not tile or not isinstance(collection, str):
            continue
        season = _hls_season(month)
        season_year = year + 1 if month == 12 else year
        group_key = (season_year, str(tile), collection)
        season_rows = groups.setdefault(group_key, {})
        previous = season_rows.get(season)
        candidate = {
            "season": season,
            "season_year": season_year,
            "date": date_text,
            "scene_id": item_id,
            "collection": collection,
            "tile_id": str(tile),
            "platform": scene.get("platform"),
            "scene_level_cloud_cover_percent": cloud,
            "scene_level_cloud_below_threshold": cloud < cloud_threshold_percent,
            "item_url": scene.get("item_url"),
            "asset_keys_only": scene.get("asset_keys_only", []),
        }
        if previous is None or (
            cloud, date_text, item_id
        ) < (
            previous["scene_level_cloud_cover_percent"],
            previous["date"],
            previous["scene_id"],
        ):
            season_rows[season] = candidate

    ranked = []
    for (season_year, tile, collection), season_rows in groups.items():
        selected = [season_rows[x] for x in ("DJF", "MAM", "JJA", "SON") if x in season_rows]
        low_cloud = sum(row["scene_level_cloud_below_threshold"] for row in selected)
        mean_cloud = (
            sum(row["scene_level_cloud_cover_percent"] for row in selected) / len(selected)
            if selected else float("inf")
        )
        ranked.append({
            "season_year": season_year,
            "tile_id": tile,
            "collection": collection,
            "selected": selected,
            "season_count": len(selected),
            "low_cloud_season_count": low_cloud,
            "mean_scene_cloud_cover_percent": round(mean_cloud, 3) if selected else None,
        })
    ranked.sort(key=lambda row: (
        -row["low_cloud_season_count"],
        -row["season_count"],
        -row["season_year"],
        row["mean_scene_cloud_cover_percent"] if row["mean_scene_cloud_cover_percent"] is not None else float("inf"),
        row["tile_id"],
        row["collection"],
    ))

    if not ranked:
        return {
            "status": "no_usable_seasonal_metadata",
            "selection_method": "No scene had a usable date, tile, collection and numeric scene-level cloud value.",
            "candidate_frame_count": 0,
            "low_scene_cloud_frame_count": 0,
            "cloud_threshold_percent": cloud_threshold_percent,
            "seasons": [],
        }

    best = ranked[0]
    seasons = best["selected"]
    return {
        "status": (
            "four_season_low_scene_cloud_candidate_set"
            if best["season_count"] == 4 and best["low_cloud_season_count"] == 4
            else "partial_or_cloud_limited_candidate_set"
        ),
        "selection_method": (
            "Group scenes by DJF/MAM/JJA/SON season-year, tile and collection; assign December to "
            "the following DJF season-year; choose the lowest scene-level cloud-cover scene per "
            "season; prefer the group with the most seasons below the threshold, then the greatest "
            "season coverage, the most recent complete season-year, and lowest mean scene cloud cover. This is acquisition triage only."
        ),
        "season_year": best["season_year"],
        "tile_id": best["tile_id"],
        "collection": best["collection"],
        "candidate_frame_count": best["season_count"],
        "low_scene_cloud_frame_count": best["low_cloud_season_count"],
        "cloud_threshold_percent": cloud_threshold_percent,
        "mean_scene_cloud_cover_percent": best["mean_scene_cloud_cover_percent"],
        "seasons": seasons,
        "limits": [
            "Scene-level cloud cover is not a pixel-level cloud/shadow/snow QA mask.",
            "No reflectance or Fmask/QA pixels are downloaded or decoded by this selection.",
            "A selected scene is only a candidate for later authorised asset retrieval and chip QA.",
            "The set is not a processed four-frame chip, calibrated seasonal surface record or JEPA/Prithvi input.",
        ],
    }


def summarize_seasonal_candidate_overlap(site_results: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Count selected seasonal scene slots and exact cross-site granule reuse."""
    candidate_ids_by_site: dict[str, list[str]] = {}
    for site_id, site_result in sorted(site_results.items()):
        seasonal = site_result.get("seasonal_candidate_set", {})
        ids = [
            row["scene_id"]
            for row in seasonal.get("seasons", [])
            if isinstance(row, dict) and isinstance(row.get("scene_id"), str)
        ]
        candidate_ids_by_site[site_id] = ids

    all_ids = [
        scene_id
        for ids in candidate_ids_by_site.values()
        for scene_id in ids
    ]
    unique_ids = sorted(set(all_ids))
    shared_by_pair: dict[str, dict[str, Any]] = {}
    site_ids = sorted(candidate_ids_by_site)
    for index, left in enumerate(site_ids):
        left_ids = set(candidate_ids_by_site[left])
        for right in site_ids[index + 1:]:
            shared = sorted(left_ids.intersection(candidate_ids_by_site[right]))
            if shared:
                key = f"{left}__{right}"
                shared_by_pair[key] = {
                    "left_site_id": left,
                    "right_site_id": right,
                    "shared_scene_count": len(shared),
                    "shared_scene_ids": shared,
                }

    return {
        "candidate_frame_slots": len(all_ids),
        "unique_scene_ids": len(unique_ids),
        "duplicate_site_slots": len(all_ids) - len(unique_ids),
        "site_pairs_with_shared_scenes": len(shared_by_pair),
        "shared_scene_ids_by_site_pair": shared_by_pair,
        "interpretation": (
            "Candidate frame slots count site-season assignments. Unique scene IDs "
            "deduplicate identical NASA HLS granules across sites; shared scenes are "
            "not independent observations for multiple sites."
        ),
    }


def search_site(site_id: str, site: dict[str, Any], client: Any,
                start: str = START_DATETIME, end: str = END_DATETIME,
                page_limit: int = PAGE_LIMIT, max_pages: int = MAX_PAGES_PER_SITE) -> dict[str, Any]:
    bbox = site_bbox(site)
    body = {"collections": list(COLLECTIONS), "bbox": bbox,
            "datetime": f"{start}/{end}", "limit": page_limit}
    url, method, current_body = API, "POST", body
    raw_items: list[dict[str, Any]] = []
    page_count, truncated = 0, False
    try:
        while url and page_count < max_pages:
            page = _request_page(client, url, method, current_body)
            if not isinstance(page, dict):
                raise ValueError("CMR-STAC returned a non-object page")
            raw_items.extend(page_items(page))
            page_count += 1
            link = next_page_link(page)
            if not link:
                url = ""
                break
            href = link.get("href")
            if not isinstance(href, str) or not href:
                raise ValueError("CMR-STAC next link has no href")
            url = href
            method = str(link.get("method", "GET")).upper()
            next_body = link.get("body")
            current_body = next_body if isinstance(next_body, dict) else (body if method == "POST" else None)
        if url:
            truncated = True
    except (RuntimeError, urllib.error.URLError, ValueError) as exc:
        # The STAC provider has experienced gateway errors and oversized pages.
        # Fall back only for provider/network failures or the explicit response-size guard.
        if isinstance(exc, ValueError) and "response exceeds the 20 MB safety limit" not in str(exc):
            raise
        fallback_result = search_site_cmr_rest(site_id, site, client, start, end, max_pages)
        fallback_result["stac_fallback_reason"] = str(exc)[:500]
        return fallback_result

    by_id = {row["id"]: row for row in (summarize_item(x) for x in raw_items)}
    scenes = sorted(by_id.values(), key=lambda x: (x["datetime"], x["collection"], x["id"]))
    years = Counter(x["year"] for x in scenes)
    collections = Counter(x["collection"] for x in scenes)
    months = Counter(x["month"] for x in scenes)
    dates = sorted({x["date"] for x in scenes})
    return {
        "site_id": site_id, "site_name": site.get("name"), "country": site.get("country"),
        "reference_coordinate": {"latitude": site["latitude"], "longitude": site["longitude"]},
        "coordinate_warning": "Search buffer around a representative reference point, not a surveyed field boundary or sample footprint.",
        "search_bbox_wgs84": bbox, "bbox_padding_degrees": BBOX_PADDING_DEGREES,
        "datetime_range": f"{start}/{end}", "collections": list(COLLECTIONS),
        "catalogue_api": "NASA CMR-STAC search",
        "page_count": page_count, "pagination_truncated": truncated,
        "scene_count": len(scenes), "unique_acquisition_dates": len(dates),
        "date_range_returned": [dates[0], dates[-1]] if dates else None,
        "low_scene_cloud_count_lt_20_percent": sum(x["low_scene_cloud_flag_lt_20_percent"] for x in scenes),
        "scenes_by_year": dict(sorted(years.items())),
        "scenes_by_collection": dict(sorted(collections.items())),
        "scenes_by_month": dict(sorted(months.items())),
        "seasonal_candidate_set": build_seasonal_candidate_set(scenes),
        "scenes": scenes,
    }


def update_registry(registry_path: Path, generated_at: str, total_scenes: int, seasonal_summary: dict[str, Any] | None = None) -> None:
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    sources = registry.get("sources")
    if not isinstance(sources, list):
        raise ValueError("source registry has no sources array")
    source_id = "nasa_hls_v2_temporal_inventory"
    source = next((x for x in sources if x.get("id") == source_id), None)
    if source is None:
        source = {
            "id": source_id,
            "name": "NASA Harmonized Landsat Sentinel-2 v2.0 temporal scene inventory",
            "provider": "NASA LP DAAC / Earthdata CMR-STAC",
            "state": "metadata_only",
            "data_type": "Landsat 8/9 and Sentinel-2 harmonized 30 m surface-reflectance granule metadata",
            "resolution": "30 m HLS L30/S30; metadata only, no pixel arrays processed",
            "coverage": "Four Pakistan candidate research-window reference coordinates; 2018-01-01 to 2026-12-24",
            "artifacts": [],
            "url": "https://hls.gsfc.nasa.gov/data-access-and-tools/",
            "limitations": [],
        }
        sources.append(source)
    source["state"] = "metadata_only"
    source["last_retrieved_utc"] = generated_at
    source["scene_count"] = total_scenes
    source["collections"] = list(COLLECTIONS)
    if seasonal_summary is not None:
        source["seasonal_candidate_frame_slots"] = seasonal_summary["candidate_frame_slots"]
        source["seasonal_candidate_unique_scene_ids"] = seasonal_summary["unique_scene_ids"]
        source["seasonal_candidate_duplicate_site_slots"] = seasonal_summary["duplicate_site_slots"]
        source["site_pairs_with_shared_candidate_scenes"] = seasonal_summary["site_pairs_with_shared_scenes"]
    source["artifacts"] = sorted(set(source.get("artifacts", [])) | {
        "scripts/discover_hls_temporal_inventory.py", "tests/test_hls_temporal_inventory.py",
        ".github/workflows/hls-temporal-inventory.yml", "data/pakistan/hls_temporal_inventory.json",
        "docs/HLS_TEMPORAL_INVENTORY.md"})
    source["limitations"] = [
        "Metadata-only discovery; no reflectance COG, Fmask/QA raster, spectral index or pixel-level time series was downloaded or computed.",
        "Search boxes are small buffers around representative coordinates, not verified field boundaries or study polygons.",
        "Scene-wide eo:cloud_cover is not a pixel-level cloud/shadow mask; use HLS QA/Fmask before analysis.",
        "L30 and S30 are distinct sensor/product collections; preserve platform, tile, date and processing metadata.",
        "Earthdata authentication may be required to retrieve protected COG assets; no credentials or access controls are bypassed.",
        "HLS metadata coverage does not establish ground conditions, mineralogy, soil moisture or planetary analogue validity.",
    ]
    registry_path.write_text(json.dumps(registry, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def run(sites_path: Path = ROOT / "scripts/sites.json", output_path: Path = DEFAULT_OUTPUT,
        registry_path: Path = DEFAULT_REGISTRY, client: Any | None = None) -> dict[str, Any]:
    sites = json.loads(sites_path.read_text(encoding="utf-8"))
    if not isinstance(sites, dict):
        raise ValueError("sites.json must contain an object")
    client = client or CMRClient()
    generated_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    site_results = {}
    for site_id in SITE_IDS:
        if site_id not in sites:
            raise ValueError(f"Required Pakistan HLS search site is missing: {site_id}")
        site_results[site_id] = search_site(site_id, sites[site_id], client)
        if site_results[site_id]["pagination_truncated"]:
            raise RuntimeError(f"HLS catalogue search reached page cap for {site_id}; refusing partial publication")
    total_scenes = sum(x["scene_count"] for x in site_results.values())
    overlap_summary = summarize_seasonal_candidate_overlap(site_results)
    report = {
        "schema_version": "1.0.0", "project": "ANALOG-X", "evidence_state": "metadata_only",
        "generated_at_utc": generated_at, "provider": "NASA LP DAAC / Earthdata Common Metadata Repository",
        "api": API, "collections": list(COLLECTIONS),
        "product_description": "Harmonized Landsat Sentinel-2 v2.0 L30/S30 surface reflectance products at 30 m.",
        "scope": {
            "site_count": len(site_results), "site_ids": list(site_results.keys()),
            "datetime_range": f"{START_DATETIME}/{END_DATETIME}",
            "total_scene_records_across_site_searches": total_scenes,
            "unique_scene_ids_across_sites": len({scene["id"] for site in site_results.values() for scene in site["scenes"]}),
            "metadata_only": True, "reflectance_pixels_downloaded": 0, "qa_pixels_decoded": 0,
            "spectral_indices_computed": 0, "jepa_or_prithvi_inference_runs": 0,
            "metadata_only_seasonal_candidate_frames": sum(x["seasonal_candidate_set"]["candidate_frame_count"] for x in site_results.values()),
            "sites_with_four_season_metadata_candidates": sum(x["seasonal_candidate_set"]["candidate_frame_count"] == 4 for x in site_results.values()),
            "sites_with_four_low_scene_cloud_candidates": sum(x["seasonal_candidate_set"]["low_scene_cloud_frame_count"] == 4 for x in site_results.values()),
            "seasonal_candidate_frames": overlap_summary["candidate_frame_slots"],
            "seasonal_candidate_unique_scene_ids": overlap_summary["unique_scene_ids"],
            "seasonal_candidate_duplicate_site_slots": overlap_summary["duplicate_site_slots"],
            "site_pairs_with_shared_candidate_scenes": overlap_summary["site_pairs_with_shared_scenes"]},
        "seasonal_candidate_overlap": overlap_summary,
        "interpretation": "Acquisition metadata and potential multi-date HLS coverage around four Pakistan reference coordinates only; not a processed spectral time series, pixel-level cloud-screen, material classification, JEPA result or candidate validation.",
        "sites": site_results,
        "next_processing_gate": "Select a seasonally and sensor-balanced date sample; retrieve COGs only with authorised Earthdata access; mask cloud, shadow, snow and invalid pixels using HLS QA/Fmask; harmonize chips to a fixed 30 m grid; preserve missingness; freeze a geographic-temporal holdout before JEPA/Prithvi inference."
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    update_registry(registry_path, generated_at, total_scenes, overlap_summary)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sites", type=Path, default=ROOT / "scripts/sites.json")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    args = parser.parse_args()
    try:
        report = run(args.sites, args.output, args.registry)
    except Exception as exc:
        raise SystemExit(f"HLS metadata inventory failed closed: {exc}") from exc
    print(json.dumps({"evidence_state": report["evidence_state"],
                      "site_count": report["scope"]["site_count"],
                      "scene_records": report["scope"]["total_scene_records_across_site_searches"],
                      "unique_scene_ids": report["scope"]["unique_scene_ids_across_sites"],
                      "reflectance_pixels_downloaded": report["scope"]["reflectance_pixels_downloaded"],
                      "report": str(args.output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
