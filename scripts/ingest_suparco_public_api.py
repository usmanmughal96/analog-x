#!/usr/bin/env python3
"""Safely sample read-only public SUPARCO geospatial APIs and record their schemas."""
from __future__ import annotations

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
SENSITIVE_PATH = re.compile(r"(/api/area/csv/)[^/]+(/)", re.I)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def safe_url(url: str) -> str:
    """Remove query tokens and redact known API-key path segments."""
    p = urlsplit(url)
    path = SENSITIVE_PATH.sub(r"\1[REDACTED]\2", p.path)
    return urlunsplit((p.scheme, p.netloc, path, "", ""))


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
    chunks = []
    total = 0
    for chunk in response.iter_content(chunk_size=65536):
        if not chunk:
            continue
        total += len(chunk)
        if total > limit:
            return None
        chunks.append(chunk)
    return b"".join(chunks)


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
