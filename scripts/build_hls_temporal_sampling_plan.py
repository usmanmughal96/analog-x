#!/usr/bin/env python3
"""Build a fixed-support, metadata-only multi-year HLS acquisition plan."""
from __future__ import annotations
import argparse, json, math, re
from datetime import date
from pathlib import Path
from statistics import mean
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INVENTORY = ROOT / "data/pakistan/hls_temporal_inventory.json"
DEFAULT_SITES = ROOT / "scripts/sites.json"
DEFAULT_MANIFEST = ROOT / "data/pakistan/hls_candidate_chip_manifest.json"
DEFAULT_SPECTRAL = ROOT / "data/pakistan/hls_candidate_chip_spectral_summary.json"
DEFAULT_OUTPUT = ROOT / "data/pakistan/hls_multiyear_sampling_plan.json"
PRIMARY_SITE_IDS = ("koh", "chagai_small_playas", "hamun_i_mashkel")
SEPARATE_SITE_IDS = ("hispar_glacier",)
SEASONS = ("DJF", "MAM", "JJA", "SON")
START_YEAR, END_YEAR, CLOUD_THRESHOLD_PERCENT = 2018, 2026, 20.0


def season_year_from_date(value: str) -> tuple[int, str]:
    if not isinstance(value, str):
        raise ValueError("scene date must be an ISO date string")
    try:
        parsed = date.fromisoformat(value[:10])
    except ValueError as exc:
        raise ValueError(f"invalid scene date: {value!r}") from exc
    month = parsed.month
    season = ("DJF" if month in (12, 1, 2) else "MAM" if month <= 5
              else "JJA" if month <= 8 else "SON")
    return parsed.year + (1 if month == 12 else 0), season


def scene_tile_id(scene: dict[str, Any]) -> str | None:
    tile = scene.get("tile_id")
    if isinstance(tile, str) and tile:
        return tile
    scene_id = scene.get("id")
    match = re.search(r"\.(T[A-Z0-9]+)\.", scene_id) if isinstance(scene_id, str) else None
    return match.group(1) if match else None


def _cloud_value(scene: dict[str, Any]) -> float:
    value = scene.get("cloud_cover_percent_scene_level")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return math.inf
    value = float(value)
    return value if math.isfinite(value) and value >= 0 else math.inf


def _scene_sort_key(scene: dict[str, Any]) -> tuple[float, str, str]:
    return (_cloud_value(scene), str(scene.get("date", "")), str(scene.get("id", "")))


def build_support_groups(scenes: list[dict[str, Any]], start_year: int = START_YEAR,
                         end_year: int = END_YEAR) -> list[dict[str, Any]]:
    """Choose the lowest-cloud scene per season within one fixed tile/collection."""
    grouped: dict[tuple[str, str], dict[tuple[int, str], dict[str, Any]]] = {}
    for scene in scenes:
        if not isinstance(scene, dict):
            continue
        scene_id, date_text, collection = scene.get("id"), scene.get("date"), scene.get("collection")
        tile = scene_tile_id(scene)
        if not isinstance(scene_id, str) or not scene_id or not isinstance(date_text, str):
            continue
        if not isinstance(collection, str) or not tile:
            continue
        year, season = season_year_from_date(date_text)
        if not start_year <= year <= end_year:
            continue
        slots = grouped.setdefault((tile, collection), {})
        slot = (year, season)
        previous = slots.get(slot)
        if previous is None or _scene_sort_key(scene) < _scene_sort_key(previous):
            slots[slot] = scene

    groups = []
    expected_slots = (end_year - start_year + 1) * len(SEASONS)
    expected_years = end_year - start_year + 1
    for (tile, collection), slots in grouped.items():
        selected = [slots[(year, season)] for year in range(start_year, end_year + 1)
                    for season in SEASONS if (year, season) in slots]
        complete_years = sum(all((year, season) in slots for season in SEASONS)
                             for year in range(start_year, end_year + 1))
        clouds = [_cloud_value(row) for row in selected]
        finite_clouds = [value for value in clouds if math.isfinite(value)]
        groups.append({
            "tile_id": tile, "collection": collection, "selected": selected,
            "slot_count": len(selected), "expected_slot_count": expected_slots,
            "complete_years": complete_years, "expected_years": expected_years,
            "low_cloud_slot_count": sum(math.isfinite(value) and value < CLOUD_THRESHOLD_PERCENT
                                        for value in clouds),
            "mean_scene_cloud_cover_percent": round(mean(finite_clouds), 6) if finite_clouds else None,
        })
    groups.sort(key=lambda g: (
        -g["complete_years"], -g["slot_count"], -g["low_cloud_slot_count"],
        g["mean_scene_cloud_cover_percent"] if g["mean_scene_cloud_cover_percent"] is not None else math.inf,
        g["tile_id"], g["collection"],
    ))
    return groups


def select_primary_support_group(groups: list[dict[str, Any]], start_year: int = START_YEAR,
                                 end_year: int = END_YEAR,
                                 cloud_threshold: float = CLOUD_THRESHOLD_PERCENT) -> dict[str, Any]:
    if not groups:
        raise ValueError("no usable tile/collection support group found")
    selected = groups[0]
    expected = (end_year - start_year + 1) * len(SEASONS)
    if selected["slot_count"] != expected or selected["complete_years"] != end_year - start_year + 1:
        raise ValueError(f"fixed-support coverage incomplete: {selected['slot_count']}/{expected} slots "
                         f"and {selected['complete_years']} complete years")
    clouds = [_cloud_value(row) for row in selected["selected"]]
    if any(not math.isfinite(value) or value >= cloud_threshold for value in clouds):
        raise ValueError(f"fixed-support group does not meet the {cloud_threshold:g}% scene-cloud metadata gate")
    return selected


def assert_unique_site_season_slots(rows: list[dict[str, Any]]) -> None:
    keys = [(row.get("site_id"), row.get("season_year"), row.get("season")) for row in rows]
    if any(not site or not year or season not in SEASONS for site, year, season in keys):
        raise ValueError("every planned row must identify a site, season-year and season")
    if len(keys) != len(set(keys)):
        raise ValueError("the plan contains duplicate site-season slots")


def summarise_granule_usage(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Count unique source granules separately from site-season windows that use them."""
    usage: dict[str, dict[str, Any]] = {}
    for row in rows:
        scene_id = row.get("scene_id")
        if not isinstance(scene_id, str) or not scene_id:
            raise ValueError("every planned slot must have a non-empty granule ID")
        item = usage.setdefault(scene_id, {
            "scene_id": scene_id, "date": row.get("date"), "tile_id": row.get("tile_id"),
            "collection": row.get("collection"), "site_ids": [],
        })
        if row.get("site_id") not in item["site_ids"]:
            item["site_ids"].append(row.get("site_id"))
    granules = sorted(usage.values(), key=lambda item: item["scene_id"])
    shared = [item for item in granules if len(item["site_ids"]) > 1]
    return {
        "unique_granule_count": len(granules),
        "shared_granule_count": len(shared),
        "shared_granules": shared,
    }


def _site_date_range(scenes: list[dict[str, Any]]) -> list[str] | None:
    dates = sorted(row["date"][:10] for row in scenes
                   if isinstance(row, dict) and isinstance(row.get("date"), str))
    return [dates[0], dates[-1]] if dates else None


def _site_pixel_summary(site_id: str, spectral: dict[str, Any]) -> dict[str, Any]:
    chips = [row for row in spectral.get("results", [])
             if isinstance(row, dict) and row.get("site_id") == site_id]
    eligible = [row for row in chips if any(
        isinstance(result, dict) and result.get("eligible_for_descriptive_screen") is True
        for result in (row.get("indices") or {}).values()
    )]
    aerosol = [row["fmask_quality"]["high_aerosol_fraction"] for row in chips
               if isinstance(row.get("fmask_quality"), dict)
               and isinstance(row["fmask_quality"].get("high_aerosol_fraction"), (int, float))]
    index_counts = {name: sum(
        (row.get("indices") or {}).get(name, {}).get("eligible_for_descriptive_screen") is True
        for row in chips
    ) for name in ("NDVI", "BSI", "NDWI", "NDSI")}
    return {
        "chip_count": len(chips),
        "index_eligible_chip_count": len(eligible),
        "index_eligible_chip_ids": [f"{row.get('season_year')}-{row.get('season')}" for row in eligible],
        "eligible_chip_count_by_index": index_counts,
        "high_aerosol_fraction_by_scene": [{
            "season": row.get("season"), "date": row.get("date"),
            "fraction": row.get("fmask_quality", {}).get("high_aerosol_fraction"),
        } for row in chips],
        "high_aerosol_fraction_range": [round(min(aerosol), 6), round(max(aerosol), 6)] if aerosol else None,
        "interpretation": "Current bounded 2026 pixel pilot only; descriptive QA gate, not site suitability or analogue evidence.",
    }


def build_plan(inventory: dict[str, Any], sites: dict[str, Any], manifest: dict[str, Any],
               spectral: dict[str, Any]) -> dict[str, Any]:
    if inventory.get("evidence_state") != "metadata_only":
        raise ValueError("HLS scene inventory must remain metadata_only")
    if inventory.get("scope", {}).get("site_count") != 4:
        raise ValueError("expected the four registered Pakistan reference windows")
    if manifest.get("status") != "partially_processed":
        raise ValueError("the current pixel pilot manifest has an unexpected state")
    processing = manifest.get("processing", {})
    if processing.get("chip_count") != 16 or processing.get("unique_scene_ids") != 16:
        raise ValueError("expected the separately processed 16-chip pixel pilot")
    if spectral.get("summary", {}).get("chip_count") != 16:
        raise ValueError("expected 16 rows in the current spectral summary")

    primary, support_diagnostics, all_rows = {}, {}, []
    for site_id in PRIMARY_SITE_IDS:
        site_inventory, site = inventory.get("sites", {}).get(site_id), sites.get(site_id)
        if not isinstance(site_inventory, dict) or not isinstance(site, dict):
            raise ValueError(f"missing registered site metadata: {site_id}")
        scenes = site_inventory.get("scenes")
        if not isinstance(scenes, list):
            raise ValueError(f"missing scene inventory for {site_id}")
        groups = build_support_groups(scenes)
        chosen = select_primary_support_group(groups)
        support_diagnostics[site_id] = [{key: group[key] for key in (
            "tile_id", "collection", "slot_count", "complete_years",
            "low_cloud_slot_count", "mean_scene_cloud_cover_percent",
        )} for group in groups[:5]]
        candidates = []
        for row in chosen["selected"]:
            year, season = season_year_from_date(row["date"])
            candidates.append({
                "site_id": site_id, "season_year": year, "season": season, "date": row["date"][:10],
                "scene_id": row["id"], "tile_id": chosen["tile_id"],
                "collection": chosen["collection"],
                "scene_level_cloud_cover_percent": round(float(row["cloud_cover_percent_scene_level"]), 6),
                "item_url": row.get("item_url"),
            })
        candidates.sort(key=lambda row: (row["season_year"], SEASONS.index(row["season"])))
        if len(candidates) != 36:
            raise ValueError(f"{site_id} did not produce exactly 36 candidate scenes")
        all_rows.extend(candidates)
        cloud_values = [row["scene_level_cloud_cover_percent"] for row in candidates]
        primary[site_id] = {
            "site_name": site["name"], "country": site.get("country"),
            "inventory_scene_records": len(scenes),
            "inventory_unique_scene_ids": len({row.get("id") for row in scenes if isinstance(row, dict)}),
            "inventory_date_range": _site_date_range(scenes),
            "fixed_support": {
                "tile_id": chosen["tile_id"], "collection": chosen["collection"],
                "season_years": list(range(START_YEAR, END_YEAR + 1)),
                "complete_year_count": chosen["complete_years"],
                "candidate_scene_count": len(candidates),
                "scene_cloud_metadata_threshold_percent": CLOUD_THRESHOLD_PERCENT,
                "all_selected_scenes_below_threshold": all(x < CLOUD_THRESHOLD_PERCENT for x in cloud_values),
                "scene_cloud_cover_range_percent": [min(cloud_values), max(cloud_values)],
            },
            "candidate_scenes": candidates,
        }

    assert_unique_site_season_slots(all_rows)
    if len(all_rows) != 108:
        raise ValueError("the primary slate must contain exactly 108 site-season slots")
    granule_usage = summarise_granule_usage(all_rows)

    separate = {}
    for site_id in SEPARATE_SITE_IDS:
        site_inventory, site = inventory.get("sites", {}).get(site_id, {}), sites.get(site_id, {})
        groups = build_support_groups(site_inventory.get("scenes", []))
        best = groups[0] if groups else None
        separate[site_id] = {
            "site_name": site.get("name", site_id),
            "inventory_scene_records": len(site_inventory.get("scenes", [])),
            "inventory_date_range": _site_date_range(site_inventory.get("scenes", [])),
            "best_fixed_support_diagnostic": ({key: best[key] for key in (
                "tile_id", "collection", "slot_count", "complete_years",
                "low_cloud_slot_count", "mean_scene_cloud_cover_percent",
            )} if best else None),
            "current_2026_pixel_pilot": _site_pixel_summary(site_id, spectral),
            "primary_slate_decision": (
                "Separate cryosphere QA workstream: the best fixed-support group does not meet "
                "the all-36-scenes-under-20%-cloud gate, and the 2026 pilot has no index-eligible chip. "
                "This is not a negative site label."
            ),
        }

    by_site_pixel = {site_id: _site_pixel_summary(site_id, spectral)
                     for site_id in (*PRIMARY_SITE_IDS, *SEPARATE_SITE_IDS)}
    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X",
        "title": "Pakistan fixed-support HLS multi-year candidate acquisition plan",
        "evidence_state": "metadata_only_candidate_acquisition_plan",
        "sampling_design": {
            "period": [START_YEAR, END_YEAR], "season_order": list(SEASONS),
            "primary_site_count": len(PRIMARY_SITE_IDS), "site_season_slot_count": len(all_rows),
            "unique_acquisition_granule_count": granule_usage["unique_granule_count"],
            "shared_granule_count": granule_usage["shared_granule_count"],
            "design": "3 sites x 9 season-years x 4 seasons; one scene per season-year, fixed MGRS tile and HLS collection per site.",
            "selection_rule": (
                "For each site, group scenes by fixed MGRS tile and HLS collection; within each season-year "
                "choose the lowest scene-cloud scene (ties: earlier date, then scene ID). Rank groups by "
                "complete years, slot count, number below 20% cloud, mean selected cloud, tile and collection. "
                "Require all 36 slots and all 36 selected scenes below 20% scene-cloud metadata."
            ),
            "scene_cloud_threshold_percent": CLOUD_THRESHOLD_PERCENT,
            "is_formal_external_preregistration": False,
            "scene_cloud_is_not_pixel_qa": True,
            "candidate_scenes_have_not_been_raster_processed": True,
            "fmask_decoded_for_these_108_candidates": False,
            "reflectance_pixels_processed_for_these_108_candidates": 0,
            "jepa_or_prithvi_inference_runs": 0,
            "support_group_diagnostics": support_diagnostics,
        },
        "inventory_scope": {
            "datetime_range": inventory.get("scope", {}).get("datetime_range"),
            "site_count": inventory.get("scope", {}).get("site_count"),
            "scene_records_across_site_searches": inventory.get("scope", {}).get("total_scene_records_across_site_searches"),
            "unique_scene_ids_across_site_searches": inventory.get("scope", {}).get("unique_scene_ids_across_sites"),
            "source_inventory_state": inventory.get("evidence_state"),
        },
        "primary_sites": primary,
        "acquisition_granule_usage": granule_usage,
        "separate_workstreams": separate,
        "current_pixel_qa_pilot": {
            "status": manifest.get("status"),
            "season_years": manifest.get("sampling_design", {}).get("actual_season_years"),
            "chip_count": processing.get("chip_count"),
            "unique_scene_ids": processing.get("unique_scene_ids"),
            "chip_shape": processing.get("chip_shape"),
            "reflectance_band_pixel_values": processing.get("processed_reflectance_pixels"),
            "fmask_pixels": processing.get("processed_fmask_pixels"),
            "mirror_fallback_count": manifest.get("sampling_design", {}).get("mirror_fallback_count"),
            "chips_with_at_least_one_index_eligible": spectral.get("summary", {}).get("chips_with_at_least_one_index_eligible"),
            "per_site": by_site_pixel,
            "boundary": "Separate four-site 2026-only pixel QA pilot; the 108 metadata candidates have not been processed.",
        },
        "input_sha256": {},
        "interpretation_limits": [
            "The 108 rows are metadata acquisition candidates, not processed rasters, field observations or independent samples.",
            "Scene-level cloud percentage is an acquisition filter only; Fmask pixel QA is required after raster retrieval.",
            "Fixed tile/collection improves support consistency but does not remove atmospheric, terrain, registration, phenology or mixed-pixel uncertainty.",
            "The current 16-chip pixel pilot covers one season-year only. No multi-year pixel trend or site classification is inferred.",
            "NDVI, BSI, NDWI and NDSI are descriptive spectral proxies; they do not measure mineralogy, soil chemistry, salinity concentration, brines, sediment flux, volumetric moisture or subsurface ice.",
            "No candidate ranking, Moon/Mars label, ATFA judgement, field-validation status or analogue-accuracy estimate is changed by this plan.",
            "The 20% scene-cloud and existing 25% valid-pixel gates are operational reporting rules, not validated scientific classification thresholds.",
            "Hispar remains a separate cryosphere study; its exclusion from this low-cloud primary slate is not a negative analogue label.",
        ],
    }


def _json_stable(value: Any) -> Any:
    """Match interoperable JSON number formatting and recursively normalise values."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, dict):
        return {key: _json_stable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_stable(item) for item in value]
    return value


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected a JSON object: {path}")
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, default=DEFAULT_INVENTORY)
    parser.add_argument("--sites", type=Path, default=DEFAULT_SITES)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--spectral", type=Path, default=DEFAULT_SPECTRAL)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--check", action="store_true", help="fail unless the committed plan is current")
    args = parser.parse_args()
    paths = {"inventory": args.inventory.expanduser().resolve(),
             "sites": args.sites.expanduser().resolve(),
             "manifest": args.manifest.expanduser().resolve(),
             "spectral": args.spectral.expanduser().resolve()}
    for path in paths.values():
        if not path.is_file():
            raise SystemExit(f"Required HLS evidence file is missing: {path}")
    output = args.output.expanduser().resolve()
    try:
        plan = build_plan(load_json(paths["inventory"]), load_json(paths["sites"]),
                          load_json(paths["manifest"]), load_json(paths["spectral"]))
    except Exception as exc:
        raise SystemExit(f"HLS multi-year plan failed closed: {type(exc).__name__}: {exc}") from exc
    rendered = json.dumps(_json_stable(plan), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if args.check:
        if not output.is_file():
            raise SystemExit(f"Committed plan is missing: {output}")
        if output.read_text(encoding="utf-8") != rendered:
            raise SystemExit("Committed HLS multi-year plan is stale; regenerate and review the diff.")
        print(json.dumps({"check": "passed", "site_season_slots": plan["sampling_design"]["site_season_slot_count"],
                          "unique_acquisition_granules": plan["sampling_design"]["unique_acquisition_granule_count"],
                          "primary_sites": list(plan["primary_sites"]),
                          "inventory_scene_records": plan["inventory_scope"]["scene_records_across_site_searches"],
                          "unique_inventory_scene_ids": plan["inventory_scope"]["unique_scene_ids_across_site_searches"]},
                         indent=2))
        return 0
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(rendered, encoding="utf-8")
    print(json.dumps({"written": output.relative_to(ROOT).as_posix(),
                      "site_season_slots": plan["sampling_design"]["site_season_slot_count"],
                      "unique_acquisition_granules": plan["sampling_design"]["unique_acquisition_granule_count"],
                      "primary_sites": list(plan["primary_sites"]),
                      "separate_workstreams": list(plan["separate_workstreams"])}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
