#!/usr/bin/env python3
"""Bounded ScienceBase/TADP metadata discovery for planetary-analog research contexts.

This is a metadata harvester only. It does not download source datasets, infer
site footprints from place names, or create benchmark labels.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "data/validation/sciencebase_terrestrial_analog_discovery.json"
SEARCH_URL = "https://www.sciencebase.gov/catalog/items"
PAGE_SIZE = 20
MAX_PAGES_PER_QUERY = 2
QUERY_TERMS = [
    # Broad single-token probes test catalog indexing independently of place-name phrase matching.
    "PAAD",
    "10.5066/P9IFVZEX",
    "Aeolian",
    "dune",
    "Mars",
    "Atacama",
    "Death Valley",
    "Pilot Valley",
    "Lake Salda",
    "Verde Valley",
    "Vikursundar",
    "Medicine Lake",
    "Kilauea",
    "McMurdo",
    "University Valley",
    "Svalbard",
    "Chagai",
    "Hamun-i-Mashkel",
    "Koh-i-Sultan",
    "Hispar",
]


def make_session() -> requests.Session:
    session = requests.Session()
    session.headers.update({
        "User-Agent": "ANALOG-X/1.0 (public ScienceBase planetary-analog metadata discovery)",
        "Accept": "application/json",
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


def _strings(value: Any) -> list[str]:
    """Normalize ScienceBase facets that may be strings or labelled objects."""
    if value is None:
        return []
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    if isinstance(value, dict):
        for key in ("name", "label", "title", "value"):
            candidate = value.get(key)
            if isinstance(candidate, str) and candidate.strip():
                return [candidate.strip()]
        return []
    if isinstance(value, list):
        normalized = []
        for item in value:
            normalized.extend(_strings(item))
        return list(dict.fromkeys(normalized))
    return []


def _is_service_link(link: dict[str, Any]) -> bool:
    link_type = str(link.get("type", "")).strip().lower()
    type_label = str(link.get("typeLabel", link.get("type_label", ""))).strip().lower()
    uri = str(link.get("uri", link.get("url", ""))).strip().lower()
    service_tokens = ("wms", "wfs", "wcs", "wmts", "csw", "ogc")
    return (
        link_type in {"servicecapabilitiesurl", "service"}
        or any(token in link_type for token in service_tokens)
        or any(token in type_label for token in service_tokens)
        or ("service" in type_label and bool(uri))
    )


def extract_items(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Read the ScienceBase search response without assuming a single response variant."""
    values = payload.get("items")
    if values is None:
        values = payload.get("results")
    if not isinstance(values, list):
        raise ValueError("ScienceBase search response omitted its items array")
    if not all(isinstance(item, dict) for item in values):
        raise ValueError("ScienceBase search response contains a non-object item")
    return values


def summarize_item(item: dict[str, Any], query_term: str) -> dict[str, Any]:
    item_id = item.get("id") or item.get("itemId")
    if not isinstance(item_id, str) or not item_id:
        raise ValueError("ScienceBase item has no stable item ID")
    files = item.get("files", [])
    if not isinstance(files, list):
        files = []
    file_summaries = []
    for file in files:
        if not isinstance(file, dict):
            continue
        file_summaries.append({
            "name": file.get("name"),
            "title": file.get("title"),
            "content_type": file.get("contentType"),
            "size": file.get("size"),
            "original_metadata": file.get("originalMetadata"),
            "url": file.get("url"),
        })

    links = item.get("distributionLinks", [])
    if not isinstance(links, list):
        links = []
    distribution_links = []
    for link in links:
        if not isinstance(link, dict):
            continue
        distribution_links.append({
            "title": link.get("title"),
            "uri": link.get("uri"),
            "type": link.get("type"),
            "type_label": link.get("typeLabel"),
            "rel": link.get("rel"),
        })
    web_links = item.get("webLinks", [])
    if not isinstance(web_links, list):
        web_links = []
    summarized_web_links = [
        {
            "title": link.get("title"),
            "uri": link.get("uri") or link.get("url"),
            "type": link.get("type"),
            "type_label": link.get("typeLabel") or link.get("type_label"),
            "rel": link.get("rel"),
        }
        for link in web_links if isinstance(link, dict)
    ]

    contacts = item.get("contacts", [])
    if not isinstance(contacts, list):
        contacts = []
    contact_summaries = []
    for contact in contacts[:12]:
        if not isinstance(contact, dict):
            continue
        organization = contact.get("organization")
        person = contact.get("name")
        contact_summaries.append({
            "type": contact.get("type"),
            "organization": organization,
            "name": person,
            "email": contact.get("email"),
        })

    return {
        "item_id": item_id,
        "title": item.get("title"),
        "summary": item.get("summary"),
        "query_terms": [query_term],
        "item_url": (item.get("link", {}).get("url") if isinstance(item.get("link"), dict) else None) or f"https://www.sciencebase.gov/catalog/item/{item_id}",
        "parent_id": item.get("parentId"),
        "system_types": _strings(item.get("systemTypes")),
        "browse_categories": _strings(item.get("browseCategories")),
        "browse_types": _strings(item.get("browseTypes")),
        "tags": _strings(item.get("tags")),
        "dates": item.get("dates", []),
        "spatial": item.get("spatial"),
        "extents": item.get("extents"),
        "rights": item.get("rights"),
        "citation": item.get("citation"),
        "contacts": contact_summaries,
        "file_count": len(file_summaries),
        "files": file_summaries,
        "distribution_links": distribution_links,
        "web_links": summarized_web_links,
        "metadata_only": True,
        "source_dataset_downloaded": False,
        "field_footprint_verified": False,
        "benchmark_label": None,
    }


ITEM_URL = "https://www.sciencebase.gov/catalog/item"
MAX_DETAIL_ITEMS = 30
PRIORITY_TERMS = (
    "paad",
    "planetary aeolian analog",
    "terrestrial analog",
    "mars analog",
    "threshold friction velocities for aeolian transport of river-sourced sand",
    "aerial imagery analysis and topographic change detection",
    "aeolian mass flux data for the colorado plateau",
    "supporting data for aeolian sediments in paleowetland deposits",
    "environmental data at source-bordering aeolian dunefields",
    "grand canyon dune atlas",
    "imagery, topography, and landscape change derived from data collected between 1984 and 2021",
    "aeolian",
    "dune field",
    "mcmurdo",
    "university valley",
    "amase",
    "atacama",
    "perchlorate",
    "rover hazard",
)


def fetch_item_detail(
    session: requests.Session,
    item_id: str,
) -> dict[str, Any]:
    """Fetch a single ScienceBase catalog item, including instance/file metadata."""
    if not isinstance(item_id, str) or not item_id.strip():
        raise ValueError("ScienceBase item ID must be a non-empty string")
    response = session.get(
        f"{ITEM_URL}/{item_id}",
        params={"format": "json", "loadInstances": "true"},
        timeout=(15, 60),
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError(f"ScienceBase item detail {item_id} was not a JSON object")
    nested = payload.get("item")
    if isinstance(nested, dict):
        payload = nested
    returned_id = payload.get("id") or payload.get("itemId")
    if returned_id and str(returned_id) != item_id:
        raise ValueError(
            f"ScienceBase item detail ID mismatch: requested {item_id}, received {returned_id}"
        )
    return payload


def _detail_priority(item: dict[str, Any]) -> tuple[int, str]:
    text = " ".join([
        str(item.get("title") or ""),
        str(item.get("summary") or ""),
        " ".join(item.get("query_terms") or []),
    ]).lower()
    for index, term in enumerate(PRIORITY_TERMS):
        if term in text:
            return index, str(item.get("item_id") or "")
    return len(PRIORITY_TERMS), str(item.get("item_id") or "")


def enrich_inventory_items(
    session: requests.Session,
    inventory: dict[str, Any],
    *,
    max_detail_items: int = MAX_DETAIL_ITEMS,
) -> dict[str, Any]:
    """Fetch a bounded set of high-priority item details without downloading file payloads."""
    if isinstance(max_detail_items, bool) or not isinstance(max_detail_items, int) or not 0 <= max_detail_items <= 100:
        raise ValueError("max_detail_items must be an integer between 0 and 100")

    all_items = inventory.get("items", [])
    prioritized = sorted(all_items, key=_detail_priority)[:max_detail_items]
    detail_errors = []
    retrieved = 0
    item_index = {item["item_id"]: index for index, item in enumerate(all_items)}
    for item in prioritized:
        item_id = item["item_id"]
        query_terms = item.get("query_terms") or ["item-detail"]
        try:
            detail_payload = fetch_item_detail(session, item_id)
            detailed = summarize_item(detail_payload, query_terms[0])
            detailed["query_terms"] = list(dict.fromkeys(query_terms))
            # Preserve search-result content if the detail endpoint omits a field.
            for key in (
                "title", "summary", "item_url", "parent_id", "system_types",
                "browse_categories", "browse_types", "tags", "dates", "spatial",
                "extents", "rights", "citation", "contacts"
            ):
                if detailed.get(key) in (None, "", [], {}) and item.get(key) not in (None, "", [], {}):
                    detailed[key] = item[key]
            detailed["item_detail_status"] = "retrieved"
            detailed["item_detail_url"] = f"{ITEM_URL}/{item_id}"
            detailed["item_detail_error"] = None
            detailed["source_dataset_downloaded"] = False
            detailed["field_footprint_verified"] = False
            detailed["benchmark_label"] = None
            all_items[item_index[item_id]] = detailed
            retrieved += 1
        except Exception as exc:
            item["item_detail_status"] = "failed"
            item["item_detail_url"] = f"{ITEM_URL}/{item_id}"
            item["item_detail_error"] = f"{type(exc).__name__}: {exc}"
            detail_errors.append({"item_id": item_id, "title": item.get("title"), "error": item["item_detail_error"]})

    file_count = sum(1 for item in all_items if item.get("file_count", 0) > 0)
    spatial_count = sum(1 for item in all_items if item.get("spatial") or item.get("extents"))
    service_count = sum(
        1 for item in all_items
        if any(_is_service_link(link) for link in item.get("distribution_links", []) + item.get("web_links", []))
    )
    inventory["item_detail_discovery"] = {
        "status": "completed_with_errors" if detail_errors else "completed",
        "max_detail_items": max_detail_items,
        "items_selected_for_detail": len(prioritized),
        "items_with_detail_retrieved": retrieved,
        "detail_errors": detail_errors,
        "detail_fetch_is_metadata_only": True,
        "source_file_payloads_downloaded": 0,
    }
    summary = inventory.setdefault("summary", {})
    summary.update({
        "items_with_files": file_count,
        "items_with_spatial_metadata": spatial_count,
        "items_with_distribution_services": service_count,
        "items_with_detail_retrieved": retrieved,
        "item_detail_errors": len(detail_errors),
        "downloaded_source_datasets": 0,
        "verified_field_study_footprints": 0,
        "benchmark_labels_created": 0,
        "items_missing_verified_footprints": len(all_items),
    })
    return inventory


def query_sciencebase(
    session: requests.Session,
    query_term: str,
    *,
    page_size: int = PAGE_SIZE,
    max_pages: int = MAX_PAGES_PER_QUERY,
) -> dict[str, Any]:
    if not 5 <= page_size <= 1000 or page_size % 5:
        raise ValueError("ScienceBase page_size must be an increment of 5 between 5 and 1000")
    if not 1 <= max_pages <= 10:
        raise ValueError("max_pages must be between 1 and 10")
    offset = 0
    items_by_id: dict[str, dict[str, Any]] = {}
    total_reported = None
    page_results = []
    for page in range(1, max_pages + 1):
        response = session.get(
            SEARCH_URL,
            params={
                "q": query_term,
                "format": "json",
                "max": page_size,
                "offset": offset,
                "loadInstances": "true",
            },
            timeout=(15, 60),
        )
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
            raise ValueError("ScienceBase response was not a JSON object")
        page_items = extract_items(payload)
        if total_reported is None:
            total = payload.get("total")
            if isinstance(total, int) and not isinstance(total, bool):
                total_reported = total
        page_results.append({
            "page": page,
            "offset": offset,
            "result_count": len(page_items),
        })
        for item in page_items:
            summary = summarize_item(item, query_term)
            item_id = summary["item_id"]
            if item_id in items_by_id:
                terms = items_by_id[item_id]["query_terms"]
                if query_term not in terms:
                    terms.append(query_term)
            else:
                items_by_id[item_id] = summary
        if len(page_items) < page_size:
            break
        offset += page_size

    last_page_full = bool(
        page_results and page_results[-1]["result_count"] >= page_size
    )
    if total_reported is not None:
        truncated_by_bound: bool | None = total_reported > len(items_by_id)
    else:
        # ScienceBase did not disclose a total: neither a short last page nor
        # exhausting the requested pages proves catalog completeness.
        truncated_by_bound = None

    return {
        "query": query_term,
        "reported_total": total_reported,
        "records_observed": len(items_by_id),
        "pages": page_results,
        "truncated_by_bound": truncated_by_bound,
        "truncation_status": (
            "truncated" if truncated_by_bound is True
            else "not_truncated" if truncated_by_bound is False
            else "unknown_total_or_bound_reached"
        ),
        "items": list(items_by_id.values()),
    }


def build_inventory(
    results: list[dict[str, Any]],
    *,
    generated_at_utc: str | None = None,
) -> dict[str, Any]:
    merged: dict[str, dict[str, Any]] = {}
    errors = []
    for result in results:
        if result.get("error"):
            errors.append({
                "query": result.get("query"),
                "error": result["error"],
            })
        for item in result.get("items", []):
            item_id = item["item_id"]
            if item_id not in merged:
                merged[item_id] = dict(item)
            else:
                terms = merged[item_id]["query_terms"]
                for term in item.get("query_terms", []):
                    if term not in terms:
                        terms.append(term)
                for key in ("files", "distribution_links", "tags", "system_types", "browse_categories"):
                    for value in item.get(key, []):
                        if value not in merged[item_id].get(key, []):
                            merged[item_id].setdefault(key, []).append(value)
                merged[item_id]["file_count"] = len(merged[item_id].get("files", []))
                for key in ("distribution_links", "web_links"):
                    merged[item_id][key] = list({
                        json.dumps(value, sort_keys=True): value
                        for value in merged[item_id].get(key, []) + item.get(key, [])
                    }.values())

    complete_queries = sum(1 for result in results if not result.get("error"))
    truncated_queries = sum(
        1 for result in results
        if not result.get("error") and result.get("truncated_by_bound") is True
    )
    truncation_unknown_queries = sum(
        1 for result in results
        if not result.get("error") and result.get("truncated_by_bound") is None
    )
    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X",
        "status": (
            "bounded_metadata_discovery_completed_with_errors"
            if errors else
            "bounded_metadata_discovery_completed_truncated"
            if truncated_queries else
            "bounded_metadata_discovery_completeness_unknown"
            if truncation_unknown_queries else
            "bounded_metadata_discovery_completed"
        ),
        "generated_at_utc": generated_at_utc or datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "source": {
            "publisher": "U.S. Geological Survey / ScienceBase",
            "portal_context": "Terrestrial Analogs Data Portal (TADP) uses ScienceBase for catalogued research data and exposes OGC web services for geospatial items.",
            "search_api": SEARCH_URL,
            "documentation": [
                "https://www.usgs.gov/sciencebase-instructions-and-documentation/building-search-queries",
                "https://www.usgs.gov/sciencebase-instructions-and-documentation/api-and-web-services",
                "https://tadp.astrogeology.usgs.gov/how-to-contribute",
            ],
        },
        "search_policy": {
            "query_terms": [result.get("query") for result in results],
            "page_size": PAGE_SIZE,
            "max_pages_per_query": MAX_PAGES_PER_QUERY,
            "queries_attempted": len(results),
            "queries_completed": complete_queries,
            "query_errors": len(errors),
            "truncated_queries": truncated_queries,
            "truncation_unknown_queries": truncation_unknown_queries,
            "bounded_search": True,
        },
        "summary": {
            "unique_metadata_items": len(merged),
            "items_with_files": sum(1 for item in merged.values() if item.get("file_count", 0) > 0),
            "items_with_spatial_metadata": sum(
                1 for item in merged.values()
                if item.get("spatial") or item.get("extents")
            ),
            "items_with_distribution_services": sum(
                1 for item in merged.values()
                if any(_is_service_link(link) for link in item.get("distribution_links", []) + item.get("web_links", []))
            ),
            "truncated_queries": truncated_queries,
            "truncation_unknown_queries": truncation_unknown_queries,
            "downloaded_source_datasets": 0,
            "verified_field_study_footprints": 0,
            "benchmark_labels_created": 0,
            "items_missing_verified_footprints": len(merged),
        },
        "errors": errors,
        "queries": results,
        "items": list(merged.values()),
        "interpretation": [
            "ScienceBase search results are metadata leads; a matching place name does not establish a field-study footprint or analog label.",
            "This bounded search covers the named query terms and at most two result pages per term; it is not a complete crawl of the TADP catalog.",
            "Source files are not downloaded by this workflow. Each file/service must be inspected for licence, CRS, spatial support, methodology and field-provenance metadata before use.",
            "No positive/negative benchmark labels, candidate matches, AUC, or physical field observations are inferred from metadata search results.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--page-size", type=int, default=PAGE_SIZE)
    parser.add_argument("--max-pages", type=int, default=MAX_PAGES_PER_QUERY)

    parser.add_argument("--max-detail-items", type=int, default=MAX_DETAIL_ITEMS)
    args = parser.parse_args()

    session = make_session()
    try:
        results = []
        for query_term in QUERY_TERMS:
            try:
                results.append(query_sciencebase(
                    session,
                    query_term,
                    page_size=args.page_size,
                    max_pages=args.max_pages,
                ))
            except Exception as exc:
                results.append({"query": query_term, "error": f"{type(exc).__name__}: {exc}", "items": []})
        inventory = build_inventory(results)
        inventory = enrich_inventory_items(
            session, inventory, max_detail_items=args.max_detail_items
        )
    finally:
        session.close()

    inventory["search_policy"]["page_size"] = args.page_size
    inventory["search_policy"]["max_pages_per_query"] = args.max_pages
    inventory["search_policy"]["max_detail_items"] = args.max_detail_items
    if inventory["search_policy"]["queries_completed"] == 0:
        raise SystemExit("All ScienceBase queries failed; no inventory was written.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(inventory, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(args.output),
        "queries_completed": inventory["search_policy"]["queries_completed"],
        "queries_attempted": inventory["search_policy"]["queries_attempted"],
        "unique_metadata_items": inventory["summary"]["unique_metadata_items"],
        "items_with_files": inventory["summary"]["items_with_files"],
        "items_with_spatial_metadata": inventory["summary"]["items_with_spatial_metadata"],
        "items_with_distribution_services": inventory["summary"]["items_with_distribution_services"],
        "items_with_detail_retrieved": inventory["summary"].get("items_with_detail_retrieved", 0),
        "item_detail_errors": inventory["summary"].get("item_detail_errors", 0),
        "source_files_downloaded": 0,
        "benchmark_labels_created": 0,
    }, indent=2))


if __name__ == "__main__":
    main()
