#!/usr/bin/env python3
"""Safely sample read-only public SUPARCO geospatial APIs and record their schemas."""
from __future__ import annotations

import csv
import io
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
import xml.etree.ElementTree as ET

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/suparco/api_responses"
REPORT = ROOT / "data/suparco/api_ingest_report.json"
BASE = "https://saccs.sgs-suparco.gov.pk"
TIMEOUT = (8, 20)
MAX_BYTES = 5 * 1024 * 1024
HEADERS = {"User-Agent": "ANALOG-X read-only SUPARCO public API audit/1.0",
           "Accept": "application/json, application/geo+json, application/xml, image/tiff, */*"}
JSON_ENDPOINTS = [
    ("glacier_basins", BASE + "/api/glaciers/basins"),
    ("lake_basins", BASE + "/api/lakes/basins"),
    ("district_boundaries", BASE + "/api/boundaries/district"),
    ("forest_coverage_stats", BASE + "/api/stats/forest-coverage"),
    ("forest_top_districts", BASE + "/api/stats/top-districts"),
]
CAPABILITIES_ENDPOINTS = [
    ("emis_wms_capabilities", BASE + "/emis/api/geoserver.php", {"service": "WMS", "request": "GetCapabilities"}),
    ("emis_wfs_capabilities", BASE + "/emis/api/geoserver.php", {"service": "WFS", "request": "GetCapabilities"}),
    ("emis_wcs_capabilities", BASE + "/emis/api/geoserver.php", {"service": "WCS", "request": "GetCapabilities"}),
]
RASTER_PROBE = BASE + "/data/Lahore_1985-2015.tif"
PUBLIC_GIS_PROBES = [
    ("geoforestry_forest_coverage_stats", BASE + "/geoforestry/api/stats/forest-coverage"),
    ("geoforestry_forest_coverage_balochistan", BASE + "/geoforestry/api/stats/forest-coverage",
     {"province": "Balochistan"}),
    ("geoforestry_top_districts_2025", BASE + "/geoforestry/api/stats/top-districts",
     {"metric": "cover_2025", "limit": "10"}),
    ("geoforestry_top_districts_balochistan_2025", BASE + "/geoforestry/api/stats/top-districts",
     {"metric": "cover_2025", "limit": "10", "province": "Balochistan"}),
    ("geoforestry_top_districts_sindh_2025", BASE + "/geoforestry/api/stats/top-districts",
     {"metric": "cover_2025", "limit": "10", "province": "Sindh"}),
    ("geoforestry_district_boundaries_chagai", BASE + "/geoforestry/api/boundaries/district",
     {"district": "Chagai"}),
    ("geoforestry_district_boundaries_washuk", BASE + "/geoforestry/api/boundaries/district",
     {"district": "Washuk"}),
    ("geoforestry_forest_cover_2025_vector_tile",
     BASE + "/geoforestry/api/tiles/forest_cover_choropleth_2025/0/0/0.pbf"),
    ("geoforestry_raster_biomass_2025_tile",
     BASE + "/geoforestry/api/raster/raster_biomass_2025/0/0/0.png"),
    ("waterways_embankments_vector_tile_world_overview",
     BASE + "/vector-api/api/v1/waterways/tiles/embankments/0/0/0.pbf"),
    ("waterways_exposed_settlement_chagai_washuk_z7",
     BASE + "/vector-api/api/v1/waterways/tiles/exposed_settlement/7/86/53.pbf"),
    ("waterways_flood_2025_chagai_washuk_z7",
     BASE + "/vector-api/api/v1/waterways/tiles/flood_2025/7/86/53.pbf"),
    ("waterways_embankments_chagai_washuk_z7",
     BASE + "/vector-api/api/v1/waterways/tiles/embankments/7/86/53.pbf"),
    ("waterways_flood_2025_guddu_z8",
     BASE + "/vector-api/api/v1/waterways/tiles/flood_2025/8/177/106.pbf"),
    ("waterways_flood_2022_swat_z8",
     BASE + "/vector-api/api/v1/waterways/tiles/flood_2022/8/179/101.pbf"),
    ("waterways_exposed_settlement_larkana_z8",
     BASE + "/vector-api/api/v1/waterways/tiles/exposed_settlement/8/176/107.pbf"),
    ("waterways_embankments_indus_z8",
     BASE + "/vector-api/api/v1/waterways/tiles/embankments/8/176/107.pbf"),
    ("waterways_flood_2025_guddu_z9",
     BASE + "/vector-api/api/v1/waterways/tiles/flood_2025/9/355/213.pbf"),
    ("waterways_flood_2025_guddu_z10",
     BASE + "/vector-api/api/v1/waterways/tiles/flood_2025/10/710/427.pbf"),
    ("waterways_flood_2022_swat_z9",
     BASE + "/vector-api/api/v1/waterways/tiles/flood_2022/9/358/202.pbf"),
    ("waterways_flood_2022_swat_z10",
     BASE + "/vector-api/api/v1/waterways/tiles/flood_2022/10/717/404.pbf"),
    ("waterways_exposed_settlement_larkana_z9",
     BASE + "/vector-api/api/v1/waterways/tiles/exposed_settlement/9/353/215.pbf"),
    ("waterways_embankments_indus_z9",
     BASE + "/vector-api/api/v1/waterways/tiles/embankments/9/353/215.pbf"),
]
SENSITIVE_PATH = re.compile(r"(/api/area/csv/)[^/]+(/)", re.I)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def safe_url(url: str) -> str:
    """Remove query tokens and redact known API-key path segments."""
    p = urlsplit(url)
    path = SENSITIVE_PATH.sub(r"\1[REDACTED]\2", p.path)
    return urlunsplit((p.scheme, p.netloc, path, "", ""))


def summarize_vector_tile(decoded: dict) -> dict:
    def point_count(value) -> int:
        if isinstance(value, (list, tuple)):
            if len(value) >= 2 and isinstance(value[0], (int, float)) and isinstance(value[1], (int, float)):
                return 1
            return sum(point_count(item) for item in value)
        return 0

    layers = {}
    total_features = 0
    for layer_name, layer in (decoded or {}).items():
        features = layer.get("features", []) if isinstance(layer, dict) else []
        total_features += len(features)
        geometry_types = dict(Counter(
            (feature.get("geometry") or {}).get("type", "null")
            for feature in features if isinstance(feature, dict)
        ))
        property_names = sorted({
            key for feature in features if isinstance(feature, dict)
            for key in (feature.get("properties") or {})
        })
        names = sorted({
            str((feature.get("properties") or {}).get("name")).strip()
            for feature in features if isinstance(feature, dict)
            and (feature.get("properties") or {}).get("name") not in (None, "")
        })
        sample_properties = []
        for feature in features[:5]:
            if not isinstance(feature, dict):
                continue
            properties = feature.get("properties") or {}
            sample = {}
            for key, value in properties.items():
                key_lower = str(key).lower()
                if key_lower in ("geom", "geometry", "geom_3857", "wkb", "the_geom"):
                    continue
                if isinstance(value, str) and len(value) > 240:
                    sample[key] = {"type": "string", "length": len(value)}
                else:
                    sample[key] = value
            sample_properties.append(sample)
        coordinate_count = sum(
            point_count((feature.get("geometry") or {}).get("coordinates"))
            for feature in features if isinstance(feature, dict)
        )
        layers[layer_name] = {
            "feature_count": len(features),
            "extent": layer.get("extent"),
            "version": layer.get("version"),
            "geometry_types": geometry_types,
            "geometry_coordinate_count": coordinate_count,
            "property_names": property_names,
            "unique_name_count": len(names),
            "name_examples": names[:30],
            "sample_properties": sample_properties
        }
    return {"layer_count": len(layers), "feature_count": total_features, "layers": layers}


def extract_waterways_client_config(js_text: str) -> dict:
    """Extract non-secret URL literals and base-URL hints from the public Waterways bundle."""
    assignments = []
    assignment_pattern = re.compile(
        r"""(?:const|let|var)\s+V\s*=\s*["']([^"']+)["']"""
    )
    for match in assignment_pattern.finditer(js_text):
        value = re.sub(r"\s+", " ", match.group(1)).strip()
        value = re.sub(
            r"""(?i)((?:api[_-]?key|token|access[_-]?token)\s*[:=]\s*)[^\s,;]+""",
            r"\1[REDACTED]",
            value,
        )
        if value and value not in assignments:
            assignments.append(value[:240])
        if len(assignments) >= 12:
            break
    url_pattern = re.compile(r"""["'](https?://[^'"\s]+)["']""")
    urls = sorted(set(url_pattern.findall(js_text)))
    runtime_base_candidates = sorted(set(re.findall(
        r"""\bV\s*=\s*window\.location\.origin\s*\+\s*["']([^"']+)["']""",
        js_text
    )))
    variable_contexts = []
    for match in list(re.finditer(r"\bV\b", js_text))[:18]:
        start, end = max(0, match.start() - 170), min(len(js_text), match.end() + 280)
        variable_contexts.append(re.sub(r"\s+", " ", js_text[start:end])[:460])
    parameter_contexts = []
    parameter_patterns = (
        r"""function\s*\([^)]*\bV\b[^)]*\)""",
        r"""\([^)]*\bV\b[^)]*\)\s*=>""",
    )
    for pattern in parameter_patterns:
        for match in re.finditer(pattern, js_text):
            parameter_contexts.append(re.sub(r"\s+", " ", match.group(0))[:300])
            if len(parameter_contexts) >= 12:
                break
        if len(parameter_contexts) >= 12:
            break
    origin_contexts = []
    for match in list(re.finditer(r"window\.location\.origin", js_text))[:12]:
        start, end = max(0, match.start() - 200), min(len(js_text), match.end() + 260)
        origin_contexts.append(re.sub(r"\s+", " ", js_text[start:end])[:460])
    safe_urls = []
    for url in urls:
        cleaned = safe_url(url)
        if any(term in cleaned.lower() for term in ("suparco", "waterway", "api-aks")):
            safe_urls.append(cleaned)
    return {
        "script_bytes": len(js_text.encode("utf-8", "replace")),
        "V_assignments": assignments,
        "runtime_base_candidates": runtime_base_candidates,
        "related_https_urls": safe_urls[:60],
        "V_token_contexts": variable_contexts,
        "V_parameter_contexts": parameter_contexts,
        "origin_reference_contexts": origin_contexts,
        "tile_route_references": len(re.findall(r"/api/v1/waterways/tiles/", js_text)),
        "uses_window_location_origin": "window.location.origin" in js_text,
        "uses_import_meta_env": "import.meta.env" in js_text,
    }


def summarize_json(payload) -> dict:
    """Describe record and GeoJSON structure without changing the source payload."""
    summary = {"top_level_type": type(payload).__name__}
    if isinstance(payload, list):
        summary["record_count"] = len(payload)
        if payload and isinstance(payload[0], dict):
            summary["property_names"] = sorted({k for row in payload if isinstance(row, dict) for k in row})
    elif isinstance(payload, dict):
        summary["top_level_keys"] = sorted(payload.keys())
        features = payload.get("features")
        if isinstance(features, list):
            summary["feature_count"] = len(features)
            summary["geometry_types"] = dict(Counter(
                (f.get("geometry") or {}).get("type", "null")
                for f in features if isinstance(f, dict)
            ))
            summary["property_names"] = sorted({k for f in features if isinstance(f, dict)
                                                  for k in (f.get("properties") or {})})
        for key in ("count", "total", "total_count", "record_count"):
            if isinstance(payload.get(key), (int, float)):
                summary["reported_" + key] = payload[key]
    return summary


def summarize_atmospheric_features(features: list[dict]) -> dict:
    dates = sorted({str((f.get("properties") or {}).get("reading_date")) for f in features
                    if (f.get("properties") or {}).get("reading_date")})
    cities = sorted({str((f.get("properties") or {}).get("city")) for f in features
                     if (f.get("properties") or {}).get("city")})
    property_names = sorted({k for f in features for k in (f.get("properties") or {})})
    null_counts = {name: sum((f.get("properties") or {}).get(name) is None for f in features)
                   for name in property_names}
    city_counts = dict(sorted(Counter(
        str((f.get("properties") or {}).get("city"))
        for f in features if (f.get("properties") or {}).get("city")
    ).items()))
    city_month_keys = [
        (str((f.get("properties") or {}).get("city")),
         str((f.get("properties") or {}).get("reading_date"))[:7])
        for f in features
        if (f.get("properties") or {}).get("city")
        and (f.get("properties") or {}).get("reading_date")
    ]
    unique_city_month_keys = set(city_month_keys)
    duplicate_city_month_records = len(city_month_keys) - len(unique_city_month_keys)
    unique_months = sorted({month for _, month in unique_city_month_keys})
    reading_dates = sorted({
        str((f.get("properties") or {}).get("reading_date"))
        for f in features if (f.get("properties") or {}).get("reading_date")
    })
    reading_day_counts = dict(sorted(Counter(
        date[8:10] for date in reading_dates if len(date) >= 10
    ).items()))
    records_per_city_counts = sorted(city_counts.values())
    year_counts = dict(sorted(Counter(
        str((f.get("properties") or {}).get("reading_date"))[:4]
        for f in features if (f.get("properties") or {}).get("reading_date")
    ).items()))
    numeric_summary = {}
    for name in property_names:
        values = sorted((f.get("properties") or {}).get(name) for f in features
                        if isinstance((f.get("properties") or {}).get(name), (int, float))
                        and (f.get("properties") or {}).get(name) is not None)
        if values:
            numeric_summary[name] = {
                "n": len(values), "missing": len(features) - len(values),
                "min": values[0], "median": values[len(values) // 2],
                "mean": sum(values) / len(values), "max": values[-1]
            }
    coords = [f.get("geometry", {}).get("coordinates", []) for f in features]
    coords = [c for c in coords if isinstance(c, list) and len(c) >= 2]
    return {
        "feature_count": len(features),
        "date_min": dates[0] if dates else None,
        "date_max": dates[-1] if dates else None,
        "unique_city_count": len(cities),
        "cities": cities[:200],
        "city_counts": city_counts,
        "year_counts": year_counts,
        "unique_month_count": len(unique_months),
        "city_month_pair_count": len(unique_city_month_keys),
        "duplicate_city_month_records": duplicate_city_month_records,
        "records_per_city_min": records_per_city_counts[0] if records_per_city_counts else 0,
        "records_per_city_max": records_per_city_counts[-1] if records_per_city_counts else 0,
        "unique_reading_date_count": len(reading_dates),
        "reading_day_of_month_counts": reading_day_counts,
        "record_cadence_interpretation": "one record per location label per calendar month in this collection" if duplicate_city_month_records == 0 and len(unique_city_month_keys) == len(features) and len(records_per_city_counts) > 0 and records_per_city_counts[0] == records_per_city_counts[-1] == len(unique_months) else "non-uniform or duplicate location-month structure; inspect records before assuming monthly cadence",
        "property_names": property_names,
        "null_counts": null_counts,
        "numeric_summary": numeric_summary,
        "coordinate_bounds_wgs84": {
            "west": min(c[0] for c in coords), "east": max(c[0] for c in coords),
            "south": min(c[1] for c in coords), "north": max(c[1] for c in coords)
        } if coords else None,
        "measurement_provenance_fields_present": sorted(
            name for name in property_names
            if any(term in name.lower() for term in ("station", "instrument", "sensor", "calibration", "uncertainty", "method", "source"))
        ),
        "classification": "dated geospatial atmospheric portal records; underlying measurement origin is not specified by this feature schema"
    }


def save_atmospheric_csv(features: list[dict]) -> str:
    names = sorted({k for f in features for k in (f.get("properties") or {})})
    output = io.StringIO(newline="")
    fields = ["feature_id", "longitude", "latitude", *names]
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for feature in features:
        coordinates = (feature.get("geometry") or {}).get("coordinates") or [None, None]
        row = {"feature_id": feature.get("id"),
               "longitude": coordinates[0] if len(coordinates) > 0 else None,
               "latitude": coordinates[1] if len(coordinates) > 1 else None}
        row.update(feature.get("properties") or {})
        writer.writerow(row)
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / "emis_atmospheric_data_2363.csv"
    path.write_text(output.getvalue(), encoding="utf-8")
    return str(path.relative_to(ROOT))


def parse_capabilities(xml_bytes: bytes) -> dict:
    root = ET.fromstring(xml_bytes)
    names = []
    titles = []
    for el in root.iter():
        local = el.tag.rsplit("}", 1)[-1].lower()
        if local == "name" and el.text:
            names.append(el.text.strip())
        elif local == "title" and el.text:
            titles.append(el.text.strip())
    return {"root_element": root.tag.rsplit("}", 1)[-1],
            "named_layers_or_features": sorted(set(names)),
            "titles": sorted(set(titles))[:100]}


def read_bounded(response: requests.Response, limit: int = MAX_BYTES) -> bytes | None:
    """Read a bounded response and always release the underlying connection."""
    chunks = []
    total = 0
    try:
        for chunk in response.iter_content(chunk_size=65536):
            if not chunk:
                continue
            total += len(chunk)
            if total > limit:
                return None
            chunks.append(chunk)
        return b"".join(chunks)
    finally:
        response.close()


def save_response(name: str, body: bytes, suffix: str) -> str:
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / f"{name}.{suffix}"
    path.write_bytes(body)
    return str(path.relative_to(ROOT))


def main() -> None:
    session = requests.Session()
    session.headers.update(HEADERS)
    records = []

    for name, url in JSON_ENDPOINTS:
        row = {"id": name, "url": safe_url(url), "request_method": "GET",
               "retrieved_at_utc": utc_now(), "status": "not_retrieved"}
        try:
            response = session.get(url, timeout=TIMEOUT, stream=True)
            row.update(http_status=response.status_code, final_url=safe_url(response.url),
                       content_type=response.headers.get("Content-Type", "").split(";")[0],
                       content_length=response.headers.get("Content-Length"))
            if not response.ok:
                row["status"] = "http_error"
            else:
                body = read_bounded(response)
                if body is None:
                    row["status"] = "response_exceeds_5_mib_not_saved"
                elif "json" not in row.get("content_type", "").lower() and not body.lstrip().startswith((b"{", b"[")):
                    row["status"] = "non_json_response"
                    row["body_prefix"] = body[:160].decode("utf-8", "replace")
                else:
                    payload = json.loads(body.decode("utf-8-sig"))
                    row["status"] = "retrieved_json"
                    row["summary"] = summarize_json(payload)
                    row["artifact"] = save_response(name, body, "json")
        except (requests.RequestException, json.JSONDecodeError, UnicodeDecodeError, ET.ParseError) as exc:
            row["error"] = f"{type(exc).__name__}: {str(exc)[:500]}"
        records.append(row)

    for name, url, params in CAPABILITIES_ENDPOINTS:
        row = {"id": name, "url": safe_url(url), "request_method": "GET",
               "query": params, "retrieved_at_utc": utc_now(), "status": "not_retrieved"}
        try:
            response = session.get(url, params=params, timeout=TIMEOUT, stream=True)
            row.update(http_status=response.status_code, final_url=safe_url(response.url),
                       content_type=response.headers.get("Content-Type", "").split(";")[0],
                       content_length=response.headers.get("Content-Length"))
            if not response.ok:
                row["status"] = "http_error"
            else:
                body = read_bounded(response)
                if body is None:
                    row["status"] = "response_exceeds_5_mib_not_saved"
                else:
                    try:
                        row["summary"] = parse_capabilities(body)
                        row["status"] = "retrieved_capabilities"
                        row["artifact"] = save_response(name, body, "xml")
                    except ET.ParseError:
                        row["status"] = "non_xml_response"
                        row["body_prefix"] = body[:160].decode("utf-8", "replace")
        except requests.RequestException as exc:
            row["error"] = f"{type(exc).__name__}: {str(exc)[:500]}"
        records.append(row)

    # Inspect the public Geo-Waterways client bundle to resolve its tile API base.
    waterways_js_url = BASE + "/geo-waterways/static/js/main.d26ee0e0.js"
    waterways_js_row = {
        "id": "waterways_client_script_config",
        "url": safe_url(waterways_js_url),
        "request_method": "GET",
        "retrieved_at_utc": utc_now(),
        "status": "not_retrieved",
        "purpose": "extract public client-side base URL clues only; do not execute JavaScript",
    }
    try:
        js_response = session.get(waterways_js_url, timeout=TIMEOUT, stream=True)
        waterways_js_row.update(
            http_status=js_response.status_code,
            content_type=js_response.headers.get("Content-Type", "").split(";")[0],
        )
        js_body = read_bounded(js_response, 3 * 1024 * 1024)
        if js_response.ok and js_body is not None:
            js_text = js_body.decode("utf-8", "replace")
            waterways_js_row["status"] = "retrieved_client_config"
            waterways_js_row["config"] = extract_waterways_client_config(js_text)
    except requests.RequestException as exc:
        waterways_js_row["error"] = f"{type(exc).__name__}: {str(exc)[:300]}"
    records.append(waterways_js_row)

    # Read-only WFS schema discovery and tiny GeoJSON samples. No WFS Transaction requests.
    wfs_url = BASE + "/emis/api/geoserver.php"
    feature_types = ["emis:atmospheric_data", "emis:wind_direction_2025_01_shp", "emis:pak_neibours"]
    for feature_type in feature_types:
        safe_name = feature_type.replace(":", "_")
        for request_name, params, suffix in [
            ("describe", {"service": "WFS", "version": "2.0.0", "request": "DescribeFeatureType", "typeNames": feature_type}, "xml"),
            ("sample", {"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": feature_type, "count": "3", "startIndex": "0", "outputFormat": "application/json", "srsName": "EPSG:4326"}, "json"),
        ]:
            row = {"id": f"emis_wfs_{request_name}_{safe_name}", "url": safe_url(wfs_url),
                   "request_method": "GET", "query": params, "retrieved_at_utc": utc_now(),
                   "status": "not_retrieved"}
            try:
                response = session.get(wfs_url, params=params, timeout=TIMEOUT, stream=True)
                row.update(http_status=response.status_code, final_url=safe_url(response.url),
                           content_type=response.headers.get("Content-Type", "").split(";")[0],
                           content_length=response.headers.get("Content-Length"))
                if not response.ok:
                    row["status"] = "http_error"
                    row["body_prefix"] = response.text[:160]
                else:
                    body = read_bounded(response)
                    if body is None:
                        row["status"] = "response_exceeds_5_mib_not_saved"
                    elif suffix == "json":
                        parsed = json.loads(body.decode("utf-8-sig"))
                        row["summary"] = summarize_json(parsed)
                        row["status"] = "retrieved_feature_sample"
                        row["artifact"] = save_response(row["id"], body, "geojson")
                    else:
                        root = ET.fromstring(body)
                        schema_elements = []
                        for element in root.iter():
                            local = element.tag.rsplit("}", 1)[-1]
                            if local in ("element", "complexType", "simpleType", "sequence"):
                                attrs = {k: v for k, v in element.attrib.items() if k in ("name", "type", "minOccurs", "maxOccurs")}
                                if attrs:
                                    schema_elements.append({"element": local, **attrs})
                        row["summary"] = {"root_element": root.tag.rsplit("}", 1)[-1],
                                          "schema_elements": schema_elements[:250]}
                        row["status"] = "retrieved_feature_schema"
                        row["artifact"] = save_response(row["id"], body, "xsd")
            except (requests.RequestException, json.JSONDecodeError, UnicodeDecodeError, ET.ParseError) as exc:
                row["error"] = f"{type(exc).__name__}: {str(exc)[:500]}"
            records.append(row)

    # Probe the public GeoForestry/Waterways read-only endpoints exposed by their
    # portal JavaScript. Only one low-zoom tile per layer is sampled; no tile crawl.
    for probe in PUBLIC_GIS_PROBES:
        name, url = probe[0], probe[1]
        params = probe[2] if len(probe) > 2 else None
        row = {"id": name, "url": safe_url(url), "request_method": "GET",
               "retrieved_at_utc": utc_now(), "status": "not_retrieved",
               "purpose": "bounded read-only portal endpoint probe; single tile only where applicable"}
        try:
            response = session.get(url, params=params, timeout=TIMEOUT, stream=True)
            row.update(http_status=response.status_code,
                       final_url=safe_url(response.url),
                       content_type=response.headers.get("Content-Type", "").split(";")[0],
                       content_length=response.headers.get("Content-Length"))
            if not response.ok:
                row["status"] = "http_error"
                row["body_prefix"] = response.text[:240]
            else:
                body = read_bounded(response)
                if body is None:
                    row["status"] = "response_exceeds_5_mib_not_saved"
                else:
                    row["response_bytes"] = len(body)
                    content_type = row.get("content_type", "").lower()
                    if "json" in content_type or body.lstrip().startswith((b"{", b"[")):
                        parsed = json.loads(body.decode("utf-8-sig"))
                        row["status"] = "retrieved_json"
                        row["summary"] = summarize_json(parsed)
                        row["artifact"] = save_response(name, body, "json")
                    elif name.endswith("_png") or name.endswith("_tile") and content_type.startswith("image/"):
                        is_png = body.startswith(b"\x89PNG\r\n\x1a\n")
                        row["status"] = "retrieved_map_tile" if is_png else "non_png_tile_response"
                        row["png_signature_valid"] = is_png
                        if is_png and len(body) >= 24:
                            import struct
                            row["image_width"], row["image_height"] = struct.unpack(">II", body[16:24])
                        row["artifact"] = save_response(name, body, "png" if is_png else "bin")
                    elif body.lstrip().lower().startswith((b"<!doctype html", b"<html")):
                        row["status"] = "html_fallback_not_tile"
                        row["body_prefix"] = body[:180].decode("utf-8", "replace")
                        row["artifact"] = save_response(name, body, "html")
                    elif "application/vnd.mapbox-vector-tile" in content_type:
                        row["status"] = "retrieved_vector_tile_sample"
                        row["gzip_compressed"] = body.startswith(b"\x1f\x8b")
                        row["artifact"] = save_response(name, body, "pbf")
                        try:
                            import mapbox_vector_tile
                            decoded = mapbox_vector_tile.decode(body)
                            row["vector_tile_summary"] = summarize_vector_tile(decoded)
                        except ImportError:
                            row["vector_tile_decode_status"] = "decoder_not_installed"
                        except Exception as exc:
                            row["vector_tile_decode_status"] = f"decode_error: {type(exc).__name__}: {str(exc)[:240]}"
                    else:
                        is_gzip = body.startswith(b"\x1f\x8b")
                        row["status"] = "retrieved_binary_response"
                        row["gzip_compressed"] = is_gzip
                        row["body_prefix_hex"] = body[:32].hex()
                        row["artifact"] = save_response(name, body, "bin")
        except (requests.RequestException, json.JSONDecodeError, UnicodeDecodeError) as exc:
            row["status"] = "request_or_parse_error"
            row["error"] = f"{type(exc).__name__}: {str(exc)[:500]}"
        records.append(row)

    # Retrieve the complete atmospheric_data feature collection using bounded WFS paging.
    full_row = {"id": "emis_wfs_full_atmospheric_data", "url": safe_url(wfs_url),
                "request_method": "GET", "type_name": "emis:atmospheric_data",
                "page_size": 500, "retrieved_at_utc": utc_now(), "status": "not_retrieved",
                "classification": "portal atmospheric geospatial records; field-instrument provenance not present in schema"}
    all_features = []
    number_matched = None
    first_geojson = None
    try:
        for start_index in range(0, 5000, 500):
            params = {"service": "WFS", "version": "2.0.0", "request": "GetFeature",
                      "typeNames": "emis:atmospheric_data", "count": "500",
                      "startIndex": str(start_index), "outputFormat": "application/json",
                      "srsName": "EPSG:4326"}
            response = session.get(wfs_url, params=params, timeout=TIMEOUT, stream=True)
            if not response.ok:
                full_row.update(status="http_error", http_status=response.status_code,
                                failed_start_index=start_index, body_prefix=response.text[:160])
                break
            body = read_bounded(response)
            if body is None:
                full_row.update(status="page_exceeds_5_mib_not_saved", failed_start_index=start_index)
                break
            page = json.loads(body.decode("utf-8-sig"))
            if first_geojson is None:
                first_geojson = {k: v for k, v in page.items() if k not in ("features", "links")}
                number_matched = int(page.get("numberMatched") or page.get("totalFeatures") or 0)
                full_row.update(http_status=response.status_code, number_matched=number_matched,
                                server_timestamp=page.get("timeStamp"), crs=page.get("crs"))
                if number_matched > 5000:
                    full_row.update(status="safety_limit_exceeded", safety_limit=5000)
                    break
            batch = page.get("features") or []
            if not batch:
                break
            all_features.extend(batch)
            if len(all_features) >= (number_matched or 0):
                break
        if number_matched is not None and len(all_features) == number_matched:
            combined = dict(first_geojson or {})
            combined.update(type="FeatureCollection", features=all_features,
                            numberMatched=number_matched, numberReturned=len(all_features))
            serialized = json.dumps(combined, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            if len(serialized) > 20 * 1024 * 1024:
                full_row.update(status="aggregate_exceeds_20_mib_not_saved",
                                downloaded_features=len(all_features), aggregate_bytes=len(serialized))
            else:
                full_row["artifact"] = save_response("emis_atmospheric_data_2363", serialized, "geojson")
                full_row["csv_artifact"] = save_atmospheric_csv(all_features)
                full_row["aggregate_bytes"] = len(serialized)
                full_row["summary"] = summarize_atmospheric_features(all_features)
                full_row["status"] = "retrieved_full_feature_collection"
        elif full_row.get("status") == "not_retrieved":
            full_row.update(status="retrieved_partial_feature_collection",
                            downloaded_features=len(all_features), declared_features=number_matched)
    except (requests.RequestException, json.JSONDecodeError, UnicodeDecodeError) as exc:
        full_row.update(status="request_or_parse_error",
                        downloaded_features=len(all_features),
                        error=f"{type(exc).__name__}: {str(exc)[:500]}")
    records.append(full_row)

    raster = {"id": "waterways_lahore_1985_2015_geotiff", "url": RASTER_PROBE,
              "request_method": "HEAD_then_range_GET", "retrieved_at_utc": utc_now(),
              "status": "not_retrieved"}
    try:
        head = session.head(RASTER_PROBE, timeout=TIMEOUT, allow_redirects=True)
        raster.update(http_status=head.status_code, final_url=safe_url(head.url),
                      content_type=head.headers.get("Content-Type", "").split(";")[0],
                      content_length=head.headers.get("Content-Length"),
                      etag=head.headers.get("ETag"), last_modified=head.headers.get("Last-Modified"),
                      accept_ranges=head.headers.get("Accept-Ranges"))
        if head.ok:
            probe = session.get(RASTER_PROBE, headers={"Range": "bytes=0-16383"}, timeout=TIMEOUT,
                                allow_redirects=True, stream=True)
            prefix = read_bounded(probe, 16384)
            raster["range_http_status"] = probe.status_code
            raster["range_content_type"] = probe.headers.get("Content-Type", "").split(";")[0]
            raster["range_content_length"] = probe.headers.get("Content-Length")
            raster["range_supported"] = probe.status_code == 206
            raster["geotiff_signature"] = bool(prefix and prefix[:4] in (b"II*\x00", b"MM\x00*"))
            raster["status"] = "metadata_and_range_probe_passed" if probe.ok else "range_probe_failed"
    except requests.RequestException as exc:
        raster["error"] = f"{type(exc).__name__}: {str(exc)[:500]}"
    records.append(raster)

    payload = {
        "schema_version": "1.0.0",
        "generated_at_utc": utc_now(),
        "purpose": "Read-only metadata and bounded-response audit of public SUPARCO APIs. No authentication bypass, write request, cache-clear, tile crawl or bulk raster download.",
        "results": records,
        "counts": {
            "retrieved_json": sum(x["status"] == "retrieved_json" for x in records),
            "retrieved_capabilities": sum(x["status"] == "retrieved_capabilities" for x in records),
            "raster_probe_passed": sum(x["status"] == "metadata_and_range_probe_passed" for x in records),
            "http_errors": sum(x["status"] == "http_error" for x in records),
            "other_or_unavailable": sum(x["status"] not in ("retrieved_json", "retrieved_capabilities", "metadata_and_range_probe_passed", "http_error") for x in records),
        },
        "interpretation_policy": "Retrieved portal GeoJSON/statistics are SUPARCO portal products. Unless the source schema demonstrates GNSS/instrument/sample provenance and field-measurement timestamps, they are not classified as in-situ field observations. No record is spatially joined unless it includes authoritative geometry or coordinates.",
        "reuse_license_verified": False
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("SUPARCO public API intake:", json.dumps(payload["counts"], sort_keys=True))
    for record in records:
        print(record["id"], record["status"], record.get("http_status"), record.get("artifact", ""))


if __name__ == "__main__":
    main()
