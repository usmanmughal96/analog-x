#!/usr/bin/env python3
"""Discover USGS Astrogeology controlled CTX DTM footprints around Nili Patera.

This is a metadata-only STAC audit. It preserves source item footprints and
asset links; it does not download or process terrain rasters.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "mars" / "nili_patera_ctx_dtm_discovery.json"
STAC_API = "https://stac.astrogeology.usgs.gov/api/"
COLLECTION = "mro_ctx_controlled_usgs_dtms"
MOLA_AOI = [66.74385693018546, 8.646940927128272, 67.25614306981454, 9.153059072871729]
# Approximately 200 km east-west by 220 km north-south at Nili's latitude.
# This is a regional catalogue search envelope, not a redefinition of MOLA AOI.
CONTEXT_BBOX = [66.0, 8.0, 68.0, 10.0]
PAGE_SIZE = 100
MAX_PAGES_PER_QUERY = 10
ALLOWED_STAC_HOSTS = {
    "stac.astrogeology.usgs.gov",
    "g6goyz4w56.execute-api.us-west-2.amazonaws.com",
}


def make_session() -> requests.Session:
    session = requests.Session()
    session.headers.update({
        "User-Agent": "ANALOG-X/1.0 (USGS Astrogeology CTX DTM footprint discovery)",
        "Accept": "application/geo+json, application/json",
    })
    retry = Retry(
        total=3,
        connect=3,
        read=3,
        backoff_factor=0.75,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
        respect_retry_after_header=True,
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def _safe_next_url(base_url: str, href: str) -> str:
    url = urljoin(base_url, href)
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_STAC_HOSTS:
        raise ValueError(f"Refusing pagination link outside the verified USGS STAC hosts: {url}")
    return url


def _clean_asset(asset: Any) -> dict[str, Any]:
    if not isinstance(asset, dict):
        return {}
    return {
        key: asset.get(key)
        for key in ("href", "type", "title", "roles", "description", "file:size", "gsd")
        if asset.get(key) is not None
    }


def _clean_item(item: dict[str, Any], *, core_aoi_match: bool, query_id: str) -> dict[str, Any]:
    properties = item.get("properties")
    properties = properties if isinstance(properties, dict) else {}
    assets = item.get("assets")
    assets = assets if isinstance(assets, dict) else {}
    return {
        "id": item.get("id"),
        "collection": item.get("collection"),
        "bbox": item.get("bbox"),
        "geometry": item.get("geometry"),
        "properties": {
            key: properties.get(key)
            for key in (
                "datetime", "start_datetime", "end_datetime",
                "title", "description", "gsd", "proj:epsg",
                "proj:shape", "proj:transform", "platform",
                "instruments", "providers", "created", "updated",
            )
            if properties.get(key) is not None
        },
        "assets": {
            key: _clean_asset(value)
            for key, value in assets.items()
            if isinstance(value, dict)
        },
        "original_mola_aoi_stac_intersection": core_aoi_match,
        "discovered_by_queries": [query_id],
        "interpretation": (
            "The server returned this item for a bounding-box search that intersects "
            "the original MOLA AOI. This is catalogue footprint evidence, not proof of "
            "valid DTM pixels, registration or quantitative comparability."
            if core_aoi_match else
            "The item was returned only by the wider regional context search. It is "
            "not claimed to intersect the original MOLA AOI."
        ),
    }


def query_collection(
    session: requests.Session,
    *,
    query_id: str,
    bbox: list[float],
    page_size: int = PAGE_SIZE,
    max_pages: int = MAX_PAGES_PER_QUERY,
) -> dict[str, Any]:
    if len(bbox) != 4 or not (bbox[0] < bbox[2] and bbox[1] < bbox[3]):
        raise ValueError("bbox must be [west, south, east, north] with ordered bounds")
    if page_size < 1 or max_pages < 1:
        raise ValueError("page_size and max_pages must be positive")

    first_url = urljoin(STAC_API, "search")
    params: dict[str, Any] | None = {
        "collections": COLLECTION,
        "bbox": ",".join(str(value) for value in bbox),
        "limit": page_size,
    }
    current_url = first_url
    pages = 0
    matched: int | None = None
    items: list[dict[str, Any]] = []
    requested_urls: list[str] = []
    seen_page_urls: set[str] = set()
    has_next = False

    while current_url and pages < max_pages:
        if current_url in seen_page_urls:
            raise RuntimeError(f"STAC pagination cycle detected for query {query_id}")
        seen_page_urls.add(current_url)
        response = session.get(current_url, params=params, timeout=(20, 90))
        requested_urls.append(response.url)
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
            raise ValueError(f"STAC {query_id} response is not a JSON object")
        features = payload.get("features", [])
        if not isinstance(features, list):
            raise ValueError(f"STAC {query_id} response features is not an array")
        context = payload.get("context")
        candidate_matched = (
            context.get("matched") if isinstance(context, dict)
            else payload.get("numberMatched")
        )
        if candidate_matched is not None:
            try:
                candidate_matched = int(candidate_matched)
            except (TypeError, ValueError):
                candidate_matched = None
            if candidate_matched is not None:
                if matched is None:
                    matched = candidate_matched
                elif candidate_matched != matched:
                    raise ValueError("STAC matched count changed during pagination")
        for item in features:
            if isinstance(item, dict):
                items.append(_clean_item(
                    item,
                    core_aoi_match=query_id == "original_mola_aoi",
                    query_id=query_id,
                ))
        pages += 1
        links = payload.get("links", [])
        next_link = next(
            (link for link in links if isinstance(link, dict) and link.get("rel") == "next"),
            None,
        ) if isinstance(links, list) else None
        if not next_link or not isinstance(next_link.get("href"), str):
            has_next = False
            break
        has_next = True
        current_url = _safe_next_url(response.url, next_link["href"])
        params = None

    complete = not has_next
    if matched is not None and len(items) < matched:
        complete = False
    return {
        "id": query_id,
        "collection": COLLECTION,
        "bbox_wsen": bbox,
        "query_url": requested_urls[0] if requested_urls else None,
        "page_urls": requested_urls,
        "pages_fetched": pages,
        "matched_count_reported": matched,
        "items_returned": len(items),
        "pagination_available_after_limit": has_next,
        "inventory_complete_for_query": complete,
        "items": items,
        "status": (
            "complete_items_returned" if items and complete else
            "partial_items_returned" if items else
            "complete_no_items" if complete else
            "incomplete_no_items"
        ),
    }


def merge_query_items(
    core: dict[str, Any],
    context: dict[str, Any],
) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    for query in (context, core):
        for item in query.get("items", []):
            item_id = item.get("id")
            if not isinstance(item_id, str) or not item_id:
                raise ValueError("STAC item requires a stable non-empty ID")
            if item_id not in merged:
                merged[item_id] = dict(item)
            else:
                existing = merged[item_id]
                existing["discovered_by_queries"] = sorted(set(
                    existing.get("discovered_by_queries", [])
                    + item.get("discovered_by_queries", [])
                ))
                if item.get("original_mola_aoi_stac_intersection") is True:
                    existing["original_mola_aoi_stac_intersection"] = True
                    if isinstance(item.get("interpretation"), str):
                        existing["interpretation"] = item["interpretation"]
    return sorted(
        merged.values(),
        key=lambda item: (
            not item["original_mola_aoi_stac_intersection"],
            item["id"],
        ),
    )


def build_report(session: requests.Session | None = None) -> dict[str, Any]:
    owned = session is None
    session = session or make_session()
    try:
        core = query_collection(
            session, query_id="original_mola_aoi", bbox=MOLA_AOI
        )
        context = query_collection(
            session, query_id="wider_nili_context", bbox=CONTEXT_BBOX
        )
    finally:
        if owned:
            session.close()

    items = merge_query_items(core, context)
    core_matches = [
        item for item in items
        if item["original_mola_aoi_stac_intersection"] is True
    ]
    context_only = [
        item for item in items
        if item["original_mola_aoi_stac_intersection"] is not True
    ]
    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "source": {
            "publisher": "U.S. Geological Survey, Astrogeology Science Center",
            "collection_title": (
                "Mars Reconnaissance Orbiter (MRO) Context Camera (CTX) Digital "
                "Terrain Models (DTMs)"
            ),
            "collection_id": COLLECTION,
            "stac_api": STAC_API,
            "documentation": "https://stac.astrogeology.usgs.gov/docs/data/mars/ctxdtms/",
            "doi_or_identifier": "USGS Astrogeology Analysis Ready Data STAC collection",
        },
        "original_mola_aoi": {
            "name": "Nili Patera / Syrtis Major",
            "bbox_wsen": MOLA_AOI,
            "interpretation": "Original approximately 30 km MOLA comparison window. Not changed by the wider context search.",
        },
        "regional_context_search": {
            "bbox_wsen": CONTEXT_BBOX,
            "interpretation": "A separate wider catalogue search envelope around Nili Patera; it is not a new terrain-analysis AOI.",
        },
        "queries": {
            "original_mola_aoi": core,
            "wider_nili_context": context,
        },
        "items": items,
        "summary": {
            "unique_ctx_dtm_items": len(items),
            "original_mola_aoi_stac_matches": len(core_matches),
            "wider_context_only_items": len(context_only),
            "items_with_dtm_asset": sum(
                1 for item in items if "dtm" in item.get("assets", {})
            ),
            "items_with_qa_metrics_asset": sum(
                1 for item in items if "qa_metrics" in item.get("assets", {})
            ),
            "original_aoi_query_complete": core["inventory_complete_for_query"],
            "context_query_complete": context["inventory_complete_for_query"],
        },
        "interpretation": {
            "status": (
                "catalogue_complete_for_both_queries"
                if core["inventory_complete_for_query"] and context["inventory_complete_for_query"]
                else "catalogue_search_incomplete"
            ),
            "core_aoi_match_semantics": (
                "An item is marked as intersecting the original AOI only when the "
                "USGS STAC server returns it from the original AOI bbox query."
            ),
            "not_processed": True,
            "dtm_raster_downloaded": False,
            "terrain_pixels_processed": False,
            "mola_comparison_performed": False,
            "rover_safety_assessed": False,
            "limitations": [
                "STAC matches are catalogue footprint intersections; they do not validate all raster pixels or nodata coverage.",
                "The CTX DTM products are posted at 20 m, but their true resolving power and accuracy are coarser and product-dependent.",
                "CTX DTM assets, QA metrics and MOLA control-point files must be inspected before claiming a co-located comparison.",
                "Wider-context items are kept separate from original MOLA AOI matches.",
                "This is a discovery inventory, not a processed terrain analysis or landing/rover safety result.",
            ],
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUT)
    parser.add_argument("--page-size", type=int, default=PAGE_SIZE)
    parser.add_argument("--max-pages", type=int, default=MAX_PAGES_PER_QUERY)
    args = parser.parse_args()
    with make_session() as session:
        core = query_collection(
            session,
            query_id="original_mola_aoi",
            bbox=MOLA_AOI,
            page_size=args.page_size,
            max_pages=args.max_pages,
        )
        context = query_collection(
            session,
            query_id="wider_nili_context",
            bbox=CONTEXT_BBOX,
            page_size=args.page_size,
            max_pages=args.max_pages,
        )
        items = merge_query_items(core, context)
        core_matches = sum(1 for item in items if item["original_mola_aoi_stac_intersection"])
        output = build_report_from_queries(core, context, items, core_matches)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(output, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    args.output.write_text(text, encoding="utf-8")
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    print(json.dumps({
        "output": str(args.output),
        "sha256": digest,
        "core_query": {
            "status": core["status"],
            "matched": core["matched_count_reported"],
            "returned": core["items_returned"],
            "complete": core["inventory_complete_for_query"],
        },
        "context_query": {
            "status": context["status"],
            "matched": context["matched_count_reported"],
            "returned": context["items_returned"],
            "complete": context["inventory_complete_for_query"],
        },
        "unique_items": len(items),
        "original_aoi_matches": core_matches,
        "ctx_dtm_assets": output["summary"]["items_with_dtm_asset"],
        "qa_metrics_assets": output["summary"]["items_with_qa_metrics_asset"],
        "raster_pixels_processed": False,
    }, indent=2))


def build_report_from_queries(
    core: dict[str, Any],
    context: dict[str, Any],
    items: list[dict[str, Any]],
    core_matches: int,
) -> dict[str, Any]:
    """Build serializable report after the fetch and item-merge phase."""
    context_only = [
        item for item in items
        if item["original_mola_aoi_stac_intersection"] is not True
    ]
    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "source": {
            "publisher": "U.S. Geological Survey, Astrogeology Science Center",
            "collection_title": (
                "Mars Reconnaissance Orbiter (MRO) Context Camera (CTX) Digital "
                "Terrain Models (DTMs)"
            ),
            "collection_id": COLLECTION,
            "stac_api": STAC_API,
            "documentation": "https://stac.astrogeology.usgs.gov/docs/data/mars/ctxdtms/",
            "doi_or_identifier": "USGS Astrogeology Analysis Ready Data STAC collection",
        },
        "original_mola_aoi": {
            "name": "Nili Patera / Syrtis Major",
            "bbox_wsen": MOLA_AOI,
            "interpretation": "Original approximately 30 km MOLA comparison window. Not changed by the wider context search.",
        },
        "regional_context_search": {
            "bbox_wsen": CONTEXT_BBOX,
            "interpretation": "A separate wider catalogue search envelope around Nili Patera; it is not a new terrain-analysis AOI.",
        },
        "queries": {"original_mola_aoi": core, "wider_nili_context": context},
        "items": items,
        "summary": {
            "unique_ctx_dtm_items": len(items),
            "original_mola_aoi_stac_matches": core_matches,
            "wider_context_only_items": len(context_only),
            "items_with_dtm_asset": sum(
                1 for item in items if "dtm" in item.get("assets", {})
            ),
            "items_with_qa_metrics_asset": sum(
                1 for item in items if "qa_metrics" in item.get("assets", {})
            ),
            "original_aoi_query_complete": core["inventory_complete_for_query"],
            "context_query_complete": context["inventory_complete_for_query"],
        },
        "interpretation": {
            "status": (
                "catalogue_complete_for_both_queries"
                if core["inventory_complete_for_query"] and context["inventory_complete_for_query"]
                else "catalogue_search_incomplete"
            ),
            "core_aoi_match_semantics": (
                "An item is marked as intersecting the original AOI only when the "
                "USGS STAC server returns it from the original AOI bbox query."
            ),
            "not_processed": True,
            "dtm_raster_downloaded": False,
            "terrain_pixels_processed": False,
            "mola_comparison_performed": False,
            "rover_safety_assessed": False,
            "limitations": [
                "STAC matches are catalogue footprint intersections; they do not validate all raster pixels or nodata coverage.",
                "The CTX DTM products are posted at 20 m, but their true resolving power and accuracy are coarser and product-dependent.",
                "CTX DTM assets, QA metrics and MOLA control-point files must be inspected before claiming a co-located comparison.",
                "Wider-context items are kept separate from original MOLA AOI matches.",
                "This is a discovery inventory, not a processed terrain analysis or landing/rover safety result.",
            ],
        },
    }


if __name__ == "__main__":
    main()
