#!/usr/bin/env python3
"""Audit SUPARCO EMIS public WFS export completeness and provenance limits.

This is a metadata/quality audit of the portal CSV, not a validation of the
underlying measurements and not a field-observation importer.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import statistics
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "data/suparco/api_responses/emis_atmospheric_data_2363.csv"
XSD_PATH = ROOT / "data/suparco/api_responses/emis_wfs_describe_emis_atmospheric_data.xsd"
OUTPUT_PATH = ROOT / "data/suparco/emis_quality_audit.json"
CATALOG_PATH = ROOT / "data/agents/candidate_catalog.json"
TARGET_SITE_IDS = {"chagai_small_playas", "hamun_i_mashkel", "koh_i_sultan", "hispar_glacier"}
SPATIAL_EARTH_RADIUS_KM = 6371.0088


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_reading_date(value: str) -> date:
    raw = value.strip()
    if raw.endswith("Z"):
        raw = raw[:-1]
    return date.fromisoformat(raw)


def month_key(value: date) -> tuple[int, int]:
    return (value.year, value.month)


def expected_month_keys(start: date, end: date) -> list[tuple[int, int]]:
    keys: list[tuple[int, int]] = []
    year, month = start.year, start.month
    while (year, month) <= (end.year, end.month):
        keys.append((year, month))
        month += 1
        if month > 12:
            year += 1
            month = 1
    return keys


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radians = math.radians
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(radians(lat1)) * math.cos(radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    return SPATIAL_EARTH_RADIUS_KM * 2 * math.asin(min(1.0, math.sqrt(a)))


def parse_xsd_schema(xsd_text: str) -> dict[str, Any]:
    root = ET.fromstring(xsd_text)
    ns = {"xsd": "http://www.w3.org/2001/XMLSchema"}
    elements = []
    for element in root.findall(".//xsd:complexType/xsd:complexContent/xsd:extension/xsd:sequence/xsd:element", ns):
        elements.append({
            "name": element.attrib.get("name"),
            "type": element.attrib.get("type"),
            "min_occurs": element.attrib.get("minOccurs", "1"),
            "max_occurs": element.attrib.get("maxOccurs", "1"),
            "nillable": element.attrib.get("nillable", "false").lower() == "true",
        })
    by_name = {str(row["name"]): row for row in elements if row.get("name")}
    return {
        "feature_type": "emis:atmospheric_data",
        "element_count": len(elements),
        "elements": elements,
        "units_declared_in_xsd": False,
        "station_or_instrument_fields_declared": any(
            token in name.lower()
            for name in by_name
            for token in ("station", "instrument", "sensor", "calibration", "uncertainty", "quality", "qa")
        ),
        "source_or_method_fields_declared": any(
            token in name.lower() for name in by_name for token in ("source", "method", "provenance")
        ),
        "note": "XSD field types and nullability do not specify measurement units, sensor/platform, station IDs, calibration, QA flags or uncertainty.",
    }


def _parse_float(value: str) -> float | None:
    if value is None or value.strip() == "":
        return None
    try:
        parsed = float(value)
    except ValueError:
        return None
    return parsed if math.isfinite(parsed) else None


def audit_csv_text(
    csv_text: str,
    xsd_text: str,
    candidate_sites: list[dict[str, Any]],
    *,
    source_sha256: str | None = None,
) -> dict[str, Any]:
    reader = csv.DictReader(io.StringIO(csv_text))
    headers = reader.fieldnames or []
    if not headers:
        raise ValueError("EMIS CSV has no header row")
    rows = list(reader)
    if any(None in row for row in rows):
        raise ValueError("EMIS CSV has rows with more cells than the header")

    required_columns = {"feature_id", "longitude", "latitude", "city", "reading_date"}
    missing_columns = sorted(required_columns - set(headers))
    if missing_columns:
        raise ValueError(f"EMIS CSV is missing required columns: {missing_columns}")

    schema = parse_xsd_schema(xsd_text)
    schema_names = {row["name"] for row in schema["elements"]}
    schema_name_match = sorted(schema_names & set(headers))
    schema_fields_missing_from_csv = sorted(schema_names - set(headers))
    csv_fields_not_in_xsd = sorted(set(headers) - schema_names - {"feature_id", "longitude", "latitude"})

    city_rows: dict[str, list[dict[str, str]]] = defaultdict(list)
    date_counter: Counter[str] = Counter()
    city_month_record_counts: Counter[tuple[str, tuple[int, int]]] = Counter()
    feature_ids: list[str] = []
    invalid_date_rows = []
    invalid_coordinate_rows = []
    coordinate_by_city: dict[str, set[tuple[float, float]]] = defaultdict(set)
    all_dates_by_city: dict[str, list[date]] = defaultdict(list)
    numeric_summary: dict[str, dict[str, Any]] = {}
    numeric_columns = [
        column for column in headers
        if column not in {"feature_id", "city", "reading_date", "longitude", "latitude"}
    ]

    parsed_numeric: dict[str, list[float]] = {column: [] for column in numeric_columns}
    negative_counts: Counter[str] = Counter()
    per_city_months: dict[str, set[tuple[int, int]]] = defaultdict(set)
    day_of_month_counts: Counter[int] = Counter()

    for row_number, row in enumerate(rows, start=2):
        feature_ids.append(row.get("feature_id", ""))
        city = (row.get("city") or "").strip()
        city_rows[city].append(row)
        raw_date = row.get("reading_date", "")
        try:
            reading = parse_reading_date(raw_date)
            all_dates_by_city[city].append(reading)
            per_city_months[city].add(month_key(reading))
            city_month_record_counts[(city, month_key(reading))] += 1
            date_counter[raw_date] += 1
            day_of_month_counts[reading.day] += 1
        except Exception:
            invalid_date_rows.append({"csv_row": row_number, "reading_date": raw_date, "city": city})

        lat = _parse_float(row.get("latitude", ""))
        lon = _parse_float(row.get("longitude", ""))
        if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180):
            invalid_coordinate_rows.append({
                "csv_row": row_number,
                "city": city,
                "latitude": row.get("latitude"),
                "longitude": row.get("longitude"),
            })
        else:
            coordinate_by_city[city].add((lat, lon))

        for column in numeric_columns:
            value = _parse_float(row.get(column, ""))
            if value is None:
                continue
            parsed_numeric[column].append(value)
            if value < 0:
                negative_counts[column] += 1

    duplicate_feature_ids = len(feature_ids) - len(set(feature_ids))
    city_summaries = []
    for city in sorted(city_rows):
        dates = sorted(all_dates_by_city.get(city, []))
        unique_months = per_city_months.get(city, set())
        missing_months = []
        if dates:
            expected = expected_month_keys(dates[0], dates[-1])
            missing_months = [
                f"{year:04d}-{month:02d}"
                for year, month in expected
                if (year, month) not in unique_months
            ]
        coords = sorted(coordinate_by_city.get(city, set()))
        city_summaries.append({
            "city_label": city,
            "record_count": len(city_rows[city]),
            "distinct_reading_dates": len(set(row.get("reading_date", "") for row in city_rows[city])),
            "first_reading_date": dates[0].isoformat() if dates else None,
            "last_reading_date": dates[-1].isoformat() if dates else None,
            "unique_month_count": len(unique_months),
            "missing_months_within_observed_span": missing_months,
            "coordinate_count": len(coords),
            "coordinate_fixed_within_export": len(coords) == 1,
            "coordinates_lat_lon": [coords[0][0], coords[0][1]] if len(coords) == 1 else None,
        })

    all_parsed_dates: list[date] = []
    for row in rows:
        try:
            all_parsed_dates.append(parse_reading_date(row.get("reading_date", "")))
        except Exception:
            continue
    all_parsed_dates.sort()
    overall_months = {
        month_key(parse_reading_date(row["reading_date"]))
        for row in rows
        if row.get("reading_date")
    }

    for column in numeric_columns:
        values = parsed_numeric[column]
        numeric_summary[column] = {
            "present_count": len(values),
            "missing_or_non_numeric_count": len(rows) - len(values),
            "missing_pct": round((len(rows) - len(values)) / max(len(rows), 1) * 100, 3),
            "minimum": round(min(values), 8) if values else None,
            "median": round(float(statistics.median(values)), 8) if values else None,
            "maximum": round(max(values), 8) if values else None,
            "negative_value_count": negative_counts[column],
            "negative_values_are_review_flags_not_automatic_rejections": True,
        }

    candidate_proximity = []
    fixed_city_coords = {
        city["city_label"]: city["coordinates_lat_lon"]
        for city in city_summaries
        if city["coordinates_lat_lon"] is not None
    }
    for site in candidate_sites:
        if site.get("id") not in TARGET_SITE_IDS:
            continue
        lat, lon = site.get("latitude"), site.get("longitude")
        if not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
            continue
        near = []
        for city, coords in fixed_city_coords.items():
            city_lat, city_lon = coords
            near.append({
                "portal_location_label": city,
                "distance_km": round(haversine_km(float(lat), float(lon), city_lat, city_lon), 3),
            })
        near.sort(key=lambda row: row["distance_km"])
        candidate_proximity.append({
            "candidate_site_id": site["id"],
            "candidate_site_name": site.get("name"),
            "nearest_portal_coordinates": near[:3],
            "nearest_portal_distance_km": near[0]["distance_km"] if near else None,
            "interpretation": "Geographic proximity to a fixed portal city coordinate; not evidence that EMIS measured the candidate site or a nearby field station.",
        })

    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X",
        "source": {
            "publisher": "SUPARCO public EMIS WFS",
            "source_path": "data/suparco/api_responses/emis_atmospheric_data_2363.csv",
            "schema_path": "data/suparco/api_responses/emis_wfs_describe_emis_atmospheric_data.xsd",
            "sha256": source_sha256,
            "record_count": len(rows),
            "field_count": len(headers),
            "csv_columns": headers,
        },
        "record_integrity": {
            "duplicate_feature_id_count": duplicate_feature_ids,
            "duplicate_city_month_record_count": sum(max(count - 1, 0) for count in city_month_record_counts.values()),
            "invalid_date_row_count": len(invalid_date_rows),
            "invalid_coordinate_row_count": len(invalid_coordinate_rows),
            "unique_city_label_count": len(city_rows),
            "unique_reading_date_strings_across_all_series": len(date_counter),
            "unique_year_month_count_across_all_series": len(overall_months),
            "date_day_of_month_frequency": dict(sorted(day_of_month_counts.items())),
            "invalid_date_examples": invalid_date_rows[:20],
            "invalid_coordinate_examples": invalid_coordinate_rows[:20],
        },
        "schema_provenance": {
            **schema,
            "schema_fields_present_in_csv": schema_name_match,
            "schema_fields_missing_from_csv": schema_fields_missing_from_csv,
            "csv_columns_not_declared_in_xsd": csv_fields_not_in_xsd,
            "station_id_present": any("station" in field.lower() for field in headers),
            "instrument_id_present": any("instrument" in field.lower() for field in headers),
            "calibration_field_present": any("calibrat" in field.lower() for field in headers),
            "uncertainty_field_present": any("uncert" in field.lower() for field in headers),
            "qa_field_present": any(field.lower() in {"qa", "quality", "qa_flag", "quality_flag"} for field in headers),
            "units_supplied_in_csv_or_xsd": False,
        },
        "temporal_and_spatial_coverage": {
            "first_reading_date": all_parsed_dates[0].isoformat() if all_parsed_dates else None,
            "last_reading_date": all_parsed_dates[-1].isoformat() if all_parsed_dates else None,
            "city_series": city_summaries,
            "city_series_month_count_min": min((row["unique_month_count"] for row in city_summaries), default=0),
            "city_series_month_count_max": max((row["unique_month_count"] for row in city_summaries), default=0),
            "city_series_with_month_gaps": sum(1 for row in city_summaries if row["missing_months_within_observed_span"]),
            "cities_with_fixed_single_coordinate": sum(1 for row in city_summaries if row["coordinate_fixed_within_export"]),
            "candidate_site_proximity": candidate_proximity,
        },
        "numeric_field_quality": numeric_summary,
        "classification": {
            "record_type": "public atmospheric portal feature series",
            "measurement_origin": "unverified_from_exposed_schema",
            "in_situ_field_observation": False,
            "analogue_geology_ground_truth": False,
            "rover_safety_evidence": False,
            "allow_in_physical_field_ledger": False,
            "allow_as_regional_environmental_context": True,
            "notes": [
                "The WFS schema identifies city, date, numeric environmental fields and point geometry, but does not expose station IDs, instrument IDs, sensor/platform, method, units, calibration, QA flags or uncertainties.",
                "Each city label uses one fixed coordinate in this export; those coordinates are not shown by the schema to be instrument locations.",
                "A national 'Pakistan' aggregate coordinate is not a city or site measurement coordinate.",
                "Negative values and extreme values are flagged for review only because units, processing semantics and valid ranges are not supplied; they are not silently clipped or discarded.",
                "The portal series is suitable only as external atmospheric/environmental context until data origin, units and measurement provenance are confirmed.",
            ],
        },
        "candidate_site_match_summary": {
            "status": "no_direct_site_observation_link",
            "sites_with_portal_coordinate_within_50km": sum(
                1 for row in candidate_proximity
                if row["nearest_portal_distance_km"] is not None and row["nearest_portal_distance_km"] <= 50
            ),
            "site_count": len(candidate_proximity),
            "interpretation": "No nearest portal coordinate is treated as a station observation or a validated site match.",
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=Path, default=CSV_PATH)
    parser.add_argument("--xsd", type=Path, default=XSD_PATH)
    parser.add_argument("--catalog", type=Path, default=CATALOG_PATH)
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    args = parser.parse_args()
    csv_bytes = args.csv.read_bytes()
    xsd_text = args.xsd.read_text(encoding="utf-8")
    catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
    report = audit_csv_text(
        csv_bytes.decode("utf-8-sig"),
        xsd_text,
        catalog.get("candidate_sites", []),
        source_sha256=sha256_bytes(csv_bytes),
    )
    report["generated_at_utc"] = __import__("datetime").datetime.now(
        __import__("datetime").timezone.utc
    ).replace(microsecond=0).isoformat()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(args.output),
        "records": report["source"]["record_count"],
        "cities": report["record_integrity"]["unique_city_label_count"],
        "dates": report["record_integrity"]["unique_reading_date_strings_across_all_series"],
        "duplicate_feature_ids": report["record_integrity"]["duplicate_feature_id_count"],
        "invalid_date_rows": report["record_integrity"]["invalid_date_row_count"],
        "invalid_coordinate_rows": report["record_integrity"]["invalid_coordinate_row_count"],
        "city_series_with_month_gaps": report["temporal_and_spatial_coverage"]["city_series_with_month_gaps"],
        "site_matches_within_50km": report["candidate_site_match_summary"]["sites_with_portal_coordinate_within_50km"],
        "in_situ_field_observation": False,
    }, indent=2))


if __name__ == "__main__":
    main()
