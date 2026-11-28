"""Public read-only API adapters for the ANALOG-X research data pack.

Providers are accessed by the repository ingestion workflows; this module
serves the latest committed, provenance-carrying snapshots through FastAPI.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import HTTPException, Query

from .app import (
    ROOT, TRANSFERABILITY_PATH, PDS_SEARCH_PATH, MODIS_BROWSE_PATH,
    read_science_json,
)

ARCHIVE_DISCOVERY_PATH = ROOT / "data" / "planetary" / "archive_discovery.json"
SOURCE_REGISTRY_PATH = ROOT / "data" / "source_registry.json"
GLOBAL_DISCOVERY_PATH = ROOT / "data" / "global_discovery" / "global_discovery.json"
CMR_CATALOG_PATH = ROOT / "data" / "nasa" / "earthdata_cmr_catalog.json"
POWER_INDEX_PATH = ROOT / "data" / "power" / "index.json"
POWER_DATA_DIR = ROOT / "data" / "power"

def science_manifest():
    transfer = read_science_json(TRANSFERABILITY_PATH, "ATFA")
    pds = read_science_json(PDS_SEARCH_PATH, "PDS")
    modis = read_science_json(MODIS_BROWSE_PATH, "MODIS")
    archive = read_science_json(ARCHIVE_DISCOVERY_PATH, "planetary archive")
    cmr = read_science_json(CMR_CATALOG_PATH, "NASA CMR")
    power = read_science_json(POWER_INDEX_PATH, "NASA POWER")
    ode_products = sum(len(q.get("products", [])) for q in archive.get("ode", {}).get("queries", []))
    stac = archive.get("usgs_astrogeology_stac", {})
    pds_errors = int(pds.get("query_error_count", 0))
    pds_results = int(pds.get("results_returned", 0))
    return {
        "api_version": "1.2",
        "atfa_generated_at_utc": transfer.get("generated_at_utc"),
        "earth_site_count": transfer.get("site_count", 0),
        "experiment_pathway_count": sum(len(x.get("tests", [])) for x in transfer.get("sites", [])),
        "earth_3d_dem_site_count": sum(bool(x.get("evidence", {}).get("terrain", {}).get("surface_grid_relative_m")) for x in transfer.get("sites", [])),
        "mars_3d_dem_available": bool(transfer.get("planetary_targets", {}).get("mars", {}).get("terrain_surface")),
        "moon_3d_dem_available": bool(transfer.get("planetary_targets", {}).get("moon", {}).get("terrain_surface")),
        "pds_query_count": pds.get("query_count", 0),
        "pds_query_result_records": pds_results,
        "pds_unique_product_count": pds.get("unique_product_count", 0),
        "pds_query_error_count": pds_errors,
        "pds_search_state": "upstream_unavailable" if pds_errors and not pds_results else ("metadata_available" if pds_results else "no_results_returned"),
        "ode_archive_product_metadata_count": ode_products,
        "usgs_stac_image_metadata_count": int(stac.get("items_returned", len(stac.get("items", []))) or 0),
        "cmr_collection_count": len(cmr.get("collections", {})),
        "cmr_catalog_generated_at_utc": cmr.get("generated_at_utc"),
        "nasa_power_site_count": int(power.get("record_count", len(power.get("records", {}))) or 0),
        "planetary_archive_generated_at_utc": archive.get("generated_at_utc"),
        "modis_site_count": modis.get("site_count", 0),
        "modis_public_browse_count": modis.get("browse_download_count", 0),
        "scientific_contract": transfer.get("scientific_contract", {}),
        "data_semantics": {
            "archive_records_are_metadata_only": True,
            "usgs_hirise_stac_is_imagery_not_a_dtm": True,
            "nasa_power_is_gridded_climatology_not_station_data": True,
            "cmr_is_catalogue_discovery_not_processed_measurements": True,
            "global_terrain_screening_is_not_rover_safety_or_mission_certification": True,
        },
    }


def _planetary_archive_records(target: str | None = None) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Build a clearly typed metadata catalogue from PDS, ODE and USGS STAC."""
    wanted = target.lower() if target else None
    pds = read_science_json(PDS_SEARCH_PATH, "PDS")
    archive = read_science_json(ARCHIVE_DISCOVERY_PATH, "planetary archive")
    records: list[dict[str, Any]] = []
    counts = {"nasa_pds_search": 0, "pds_geosciences_ode": 0, "usgs_astrogeology_stac": 0}

    for query in pds.get("queries", []):
        query_target = str(query.get("target", ""))
        if wanted and query_target.lower() != wanted:
            continue
        for product in query.get("products", []):
            record_id = product.get("id") or product.get("lidvid") or product.get("lid")
            records.append({
                "id": str(record_id or f'pds-{query.get("id", "record")}-{len(records)}'),
                "title": product.get("title") or record_id or "PDS observational product",
                "target": query_target,
                "provider": "NASA Planetary Data System Search API",
                "source_id": "nasa_pds_search",
                "record_kind": "PDS observational product catalogue metadata",
                "product_type": product.get("type") or "observational",
                "metadata_url": query.get("query_url"),
                "download_url": product.get("data_file_url"),
                "availability": "metadata_only",
                "product": product,
            })
            counts["nasa_pds_search"] += 1

    ode = archive.get("ode", {})
    ode_provider = ode.get("provider", "PDS Geosciences Node Orbital Data Explorer")
    for query in ode.get("queries", []):
        query_target = str(query.get("target", ""))
        if wanted and query_target.lower() != wanted:
            continue
        for product in query.get("products", []):
            record_id = product.get("pdsid") or product.get("ode_id") or product.get("Product_lid")
            records.append({
                "id": str(record_id or f'ode-{query.get("id", "record")}-{len(records)}'),
                "title": product.get("title") or product.get("pdsid") or query.get("purpose") or "ODE archive product",
                "target": query_target,
                "provider": ode_provider,
                "source_id": "pds_geosciences_ode",
                "record_kind": "Planetary archive product metadata",
                "product_type": product.get("pt") or "archive product",
                "instrument": product.get("iid"),
                "instrument_host": product.get("ihid"),
                "dataset_id": product.get("Data_Set_Id"),
                "metadata_url": query.get("query_url"),
                "availability": "metadata_only",
                "product": product,
            })
            counts["pds_geosciences_ode"] += 1

    stac = archive.get("usgs_astrogeology_stac", {})
    stac_target = str(stac.get("target", "Mars"))
    if not wanted or stac_target.lower() == wanted:
        for item in stac.get("items", []):
            properties = item.get("properties") if isinstance(item.get("properties"), dict) else {}
            links = item.get("links") if isinstance(item.get("links"), list) else []
            self_link = next((x.get("href") for x in links if x.get("rel") == "self" and x.get("href")), None)
            item_id = item.get("id") or item.get("collection") or f'stac-{len(records)}'
            records.append({
                "id": str(item_id),
                "title": properties.get("title") or item_id,
                "target": stac_target,
                "provider": stac.get("provider", "USGS Astrogeology STAC API"),
                "source_id": "usgs_astrogeology_stac",
                "record_kind": "HiRISE RDR image observation metadata (not a DTM)",
                "product_type": "RDR imagery",
                "collection": item.get("collection") or stac.get("collection"),
                "acquired_at": properties.get("datetime") or properties.get("start_datetime"),
                "bbox": item.get("bbox"),
                "metadata_url": self_link or stac.get("query_url"),
                "availability": "metadata_only",
                "item": item,
            })
            counts["usgs_astrogeology_stac"] += 1
    return records, counts


def planetary_products(
    target: str | None = Query(default=None, max_length=20),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    provider: str | None = Query(default=None, max_length=120),
    product_type: str | None = Query(default=None, max_length=60),
):
    records, source_counts = _planetary_archive_records(target)
    if provider:
        needle = provider.strip().lower()
        records = [x for x in records if needle in str(x.get("provider", "")).lower() or needle == str(x.get("source_id", "")).lower()]
    if product_type:
        needle = product_type.strip().lower()
        records = [x for x in records if needle in str(x.get("product_type", "")).lower()]
    page = records[offset:offset + limit]
    pds = read_science_json(PDS_SEARCH_PATH, "PDS")
    pds_errors = int(pds.get("query_error_count", 0))
    pds_results = int(pds.get("results_returned", 0))
    return {
        "count": len(records),
        "limit": limit,
        "offset": offset,
        "records": page,
        "discovery_only": True,
        "source_counts_before_provider_filter": source_counts,
        "source_status": {
            "nasa_pds_search": "upstream_unavailable" if pds_errors and not pds_results else ("metadata_available" if pds_results else "no_results_returned"),
            "pds_geosciences_ode": "metadata_available" if source_counts["pds_geosciences_ode"] else "no_products_returned",
            "usgs_astrogeology_stac": "metadata_available" if source_counts["usgs_astrogeology_stac"] else "no_items_returned",
        },
        "note": "These are archive/catalogue metadata records, not proof of binary download, calibration, complete spatial coverage or analysis readiness. USGS HiRISE RDR STAC items are imagery metadata, not stereo DTMs.",
    }


def data_sources():
    registry = read_science_json(SOURCE_REGISTRY_PATH, "data-source register")
    pds = read_science_json(PDS_SEARCH_PATH, "PDS")
    archive = read_science_json(ARCHIVE_DISCOVERY_PATH, "planetary archive")
    power = read_science_json(POWER_INDEX_PATH, "NASA POWER")
    cmr = read_science_json(CMR_CATALOG_PATH, "NASA CMR")
    global_summary = read_science_json(GLOBAL_DISCOVERY_PATH, "global discovery")
    ode_count = sum(len(q.get("products", [])) for q in archive.get("ode", {}).get("queries", []))
    stac = archive.get("usgs_astrogeology_stac", {})
    pds_errors = int(pds.get("query_error_count", 0))
    pds_results = int(pds.get("results_returned", 0))
    dynamic = {
        "nasa_pds_search": ("upstream_unavailable" if pds_errors and not pds_results else ("metadata_only" if pds_results else "no_results_returned"), pds_results),
        "pds_geosciences_ode": ("metadata_only" if ode_count else "unavailable", ode_count),
        "usgs_astrogeology_hirise_stac": ("metadata_only" if stac.get("items") else "unavailable", int(stac.get("items_returned", len(stac.get("items", []))) or 0)),
        "nasa_power": ("processed" if power.get("record_count", 0) else "unavailable", int(power.get("record_count", 0) or 0)),
        "nasa_cmr_modis_merra": ("metadata_only" if cmr.get("collections") else "unavailable", len(cmr.get("collections", {}))),
        "copernicus_glo90_global": ("processed" if global_summary.get("completion_contract", {}).get("complete_global_land_inventory_scan") else "partial", int(global_summary.get("completion_contract", {}).get("tiles_processed", 0) or 0)),
    }
    output = []
    for source in registry.get("sources", []):
        item = dict(source)
        source_id = item.get("id")
        if source_id in dynamic:
            item["effective_state"], item["record_count"] = dynamic[source_id]
        artifacts = item.get("artifacts", [])
        item["artifact_available"] = any((ROOT / name).is_file() for name in artifacts)
        if source_id == "nasa_pds_search":
            item["last_query_error_count"] = pds_errors
            item["last_query_result_count"] = pds_results
            item["upstream_note"] = "PDS product-search returned HTTP errors during the latest collection run; alternate ODE/STAC metadata remains available."
        elif source_id == "pds_geosciences_ode":
            item["generated_at_utc"] = archive.get("generated_at_utc")
        elif source_id == "usgs_astrogeology_hirise_stac":
            item["generated_at_utc"] = archive.get("generated_at_utc")
            item["imagery_is_not_dtm"] = True
        elif source_id == "nasa_power":
            item["generated_at_utc"] = power.get("generated_at_utc")
        elif source_id == "nasa_cmr_modis_merra":
            item["generated_at_utc"] = cmr.get("generated_at_utc")
        elif source_id == "copernicus_glo90_global":
            item["generated_at_utc"] = global_summary.get("generated_at_utc")
            item["coverage_contract"] = global_summary.get("completion_contract")
        output.append(item)
    return {
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "registry_schema_version": registry.get("schema_version"),
        "source_count": len(output),
        "available_artifact_count": sum(bool(x.get("artifact_available")) for x in output),
        "sources": output,
        "semantics": "registered_state describes the source's evidence maturity; effective_state describes the latest locally published source result. Metadata-only is not processed science data.",
    }


def global_discovery_summary(
    target: str | None = Query(default=None, max_length=20),
    top_k: int = Query(default=5, ge=1, le=25),
):
    payload = read_science_json(GLOBAL_DISCOVERY_PATH, "global discovery")
    contract = payload.get("completion_contract", {})
    summaries = {}
    for target_name, data in payload.get("targets", {}).items():
        if target and target_name.lower() != target.lower():
            continue
        windows = data.get("candidate_windows", [])
        reference = data.get("reference", {})
        summaries[target_name] = {
            "reference": reference.get("name"),
            "candidate_window_count": len(windows),
            "shortlist_method": data.get("shortlist_method"),
            "top_candidates": [{
                "id": w.get("id"),
                "tile_id": w.get("tile_id"),
                "latitude": w.get("latitude"),
                "longitude": w.get("longitude"),
                "primary_core_index": w.get("core_terrain_index"),
                "secondary_diagnostic_index": w.get("secondary_diagnostic_index"),
                "primary_rank": w.get("shortlist_rank"),
            } for w in windows[:top_k]],
        }
    return {
        "project": payload.get("project"),
        "schema_version": payload.get("schema_version"),
        "status": payload.get("status"),
        "generated_at_utc": payload.get("generated_at_utc"),
        "completion_contract": contract,
        "ranking_contract": payload.get("ranking_contract", {}),
        "targets": summaries,
        "limitations": payload.get("limits", []),
        "note": "Global terrain-screening summary only. Candidate rankings are not independent scientific validation, rover safety, route approval or mission-suitability certification.",
    }


def cmr_catalog(site_id: str | None = Query(default=None, max_length=100)):
    payload = read_science_json(CMR_CATALOG_PATH, "NASA CMR")
    if not site_id:
        return payload
    key = site_id.strip().lower()
    site_granules = payload.get("site_granules", {})
    aerosol_granules = payload.get("site_aerosol_granules", {})
    if key not in site_granules and key not in aerosol_granules:
        raise HTTPException(status_code=404, detail="No CMR site catalogue entry found")
    return {
        "generated_at_utc": payload.get("generated_at_utc"),
        "provider": payload.get("provider"),
        "api": payload.get("api"),
        "collections": payload.get("collections", {}),
        "site_id": key,
        "site_granules": {key: site_granules.get(key, [])},
        "site_aerosol_granules": {key: aerosol_granules.get(key, [])},
        "limitations": payload.get("limitations", []),
        "note": "CMR catalogue metadata only; underlying MODIS/MERRA-2 science arrays are not included by this route.",
    }


def power_climatology(site_id: str | None = Query(default=None, max_length=100)):
    index = read_science_json(POWER_INDEX_PATH, "NASA POWER")
    records = index.get("records", {})
    if not site_id:
        return {
            "schema_version": index.get("schema_version"),
            "provider": index.get("provider"),
            "community": index.get("community"),
            "generated_at_utc": index.get("generated_at_utc"),
            "record_count": index.get("record_count", len(records)),
            "sites": [entry.get("site", {}) for entry in records.values()],
            "limitations": "NASA POWER is gridded climatology; it is not local station weather or surface-temperature truth.",
        }
    entry = records.get(site_id)
    if not isinstance(entry, dict):
        raise HTTPException(status_code=404, detail="NASA POWER site not found")
    filename = Path(str(entry.get("file", ""))).name
    if not filename or filename != entry.get("file") or not filename.endswith(".json"):
        raise HTTPException(status_code=503, detail="Invalid NASA POWER file index")
    record = read_science_json(POWER_DATA_DIR / filename, "NASA POWER site")
    return {
        "provider": index.get("provider"),
        "generated_at_utc": entry.get("fetched_at_utc"),
        "site": record.get("site", entry.get("site", {})),
        "source": record.get("source", {}),
        "metrics": record.get("metrics", {}),
        "monthly": record.get("monthly", []),
        "quality": record.get("quality", {}),
        "missing_parameters": record.get("missing_parameters", []),
        "limitations": "NASA POWER gridded climatology at the candidate coordinate; not a field-station measurement.",
    }


def install_integrated_data_api(application) -> None:
    """Replace legacy PDS-only handlers and register the shared data routes."""
    replaced = {"/api/v1/science/manifest", "/api/v1/planetary-products"}
    application.router.routes[:] = [
        route for route in application.router.routes
        if not (getattr(route, "path", None) in replaced and "GET" in (getattr(route, "methods", set()) or set()))
    ]
    application.add_api_route("/api/v1/science/manifest", science_manifest, methods=["GET"])
    application.add_api_route("/api/v1/planetary-products", planetary_products, methods=["GET"])
    application.add_api_route("/api/v1/data-sources", data_sources, methods=["GET"])
    application.add_api_route("/api/v1/global-discovery/summary", global_discovery_summary, methods=["GET"])
    application.add_api_route("/api/v1/earth-observation/cmr", cmr_catalog, methods=["GET"])
    application.add_api_route("/api/v1/earth-observation/power", power_climatology, methods=["GET"])
    application.openapi_schema = None
