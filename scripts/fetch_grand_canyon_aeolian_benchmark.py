#!/usr/bin/env python3
"""Download a narrowly allowlisted set of 2026 USGS Grand Canyon aeolian files for review.

The 58-site environmental CSV and the 24-site tabular/polygon archives are fetched
with source identity, CC0, byte-count and SHA-256 checks. The 449 MB raster archive
is deliberately excluded. No labels or analogue verdicts are created.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
import statistics
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import urlparse

import requests
import shapefile
from pyproj import CRS
from shapely import make_valid
from shapely.geometry import shape as shapely_shape
from shapely.validation import explain_validity
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

MAX_FILE_BYTES = 15 * 1024 * 1024
MAX_TOTAL_BYTES = 15 * 1024 * 1024
MAX_ZIP_ENTRIES = 2000
MAX_ZIP_UNCOMPRESSED_BYTES = 250 * 1024 * 1024
KM_PER_MILE = 1.609344
GLEN_CANYON_DAM_LEES_FERRY_RM_OFFSET_MILES = 15.85
COLORADO_RIVER_MILE_SYSTEM_DOI = "10.5066/P9L1XEZO"
COLORADO_RIVER_MILE_SYSTEM_URL = "https://www.usgs.gov/data/colorado-river-milage-system-and-ancillary-attribute-data-connecting-hydrodynamic-model-output"
ALLOWED_HOST_SUFFIXES = (".sciencebase.gov", ".usgs.gov")
USER_AGENT = "ANALOG-X/1.0 (USGS Grand Canyon aeolian data integrity review)"

SOURCES: list[dict[str, Any]] = [
    {
        "source_id": "usgs_grand_canyon_58_sbd_environmental_2026",
        "item_id": "6a8de9511ba49bbf954e505e",
        "expected_title": "Environmental data at source-bordering aeolian dunefields in the Grand Canyon Dune Atlas",
        "doi": "10.5066/P14VEMDV",
        "expected_files": [
            "GC_Dune_Atlas_Environmental_Variables.csv",
            "Metadata_EnvironmentalAttributesForSBDs.xml",
        ],
        "role": "58-row environmental predictor table for source-bordering aeolian dunefields",
        "official_landing_page": "https://www.usgs.gov/data/environmental-data-source-bordering-aeolian-dunefields-grand-canyon-dune-atlas",
    },
    {
        "source_id": "usgs_grand_canyon_24_dunefield_change_2026",
        "item_id": "6924db3fd4be022d9b2fdf26",
        "expected_title": "Imagery, topography, and landscape change derived from data collected between 1984 and 2021 for Colorado River-sourced aeolian dunefields within Grand Canyon National Park, Arizona",
        "doi": "10.5066/P133VS88",
        "expected_files": [
            "Tabular_datasets.zip",
            "Shapefile_datasets.zip",
            "FluvialAeolianGeomorph_Metadata.xml",
        ],
        "role": "24-site topographic-change tables and 2021 land-cover polygon archive",
        "official_landing_page": "https://www.usgs.gov/data/imagery-topography-and-landscape-change-derived-data-collected-between-1984-and-2021-colorado",
        "deliberately_excluded_large_files": ["Raster_datasets.zip"],
    },
]


def make_session() -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=4,
        connect=4,
        read=4,
        backoff_factor=0.6,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset(["GET"]),
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.headers.update({"User-Agent": USER_AGENT})
    return session


def allowed_url(url: str) -> bool:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    return parsed.scheme == "https" and any(
        host == suffix.lstrip(".") or host.endswith(suffix)
        for suffix in ALLOWED_HOST_SUFFIXES
    )


def select_source_item(discovery: dict[str, Any], source: dict[str, Any]) -> dict[str, Any]:
    item = next(
        (row for row in discovery.get("items", []) if isinstance(row, dict) and row.get("item_id") == source["item_id"]),
        None,
    )
    if item is None:
        raise ValueError(f"Required ScienceBase item missing: {source['item_id']}")
    if item.get("title") != source["expected_title"]:
        raise ValueError(f"ScienceBase title mismatch for {source['source_id']}")
    if item.get("item_detail_status") != "retrieved":
        raise ValueError(f"Full ScienceBase item details missing for {source['source_id']}")
    if source["doi"].lower() not in str(item.get("citation") or "").lower():
        raise ValueError(f"ScienceBase citation DOI mismatch for {source['source_id']}")
    rights = str(item.get("rights") or "").lower()
    if "creative commons zero" not in rights and "cc0" not in rights:
        raise ValueError(f"CC0 rights evidence missing for {source['source_id']}")
    files = item.get("files")
    if not isinstance(files, list):
        raise ValueError(f"ScienceBase files array missing for {source['source_id']}")
    return item


def select_asset(item: dict[str, Any], filename: str) -> dict[str, Any]:
    matches = [row for row in item["files"] if isinstance(row, dict) and row.get("name") == filename]
    if len(matches) != 1:
        raise ValueError(f"Expected one allowlisted file {filename}; found {len(matches)}")
    row = matches[0]
    url = row.get("url")
    size = row.get("size")
    if not isinstance(url, str) or not allowed_url(url):
        raise ValueError(f"Refusing non-USGS or invalid file URL for {filename}")
    if not isinstance(size, int) or isinstance(size, bool) or size < 1 or size > MAX_FILE_BYTES:
        raise ValueError(f"File size outside approved safety range for {filename}: {size}")
    return {
        "filename": filename,
        "url": url,
        "content_type": str(row.get("content_type") or ""),
        "declared_size_bytes": size,
        "original_metadata": bool(row.get("original_metadata")),
    }


def download_asset(session: requests.Session, asset: dict[str, Any], max_bytes: int) -> tuple[bytes, dict[str, Any]]:
    response = session.get(asset["url"], stream=True, timeout=(20, 120))
    try:
        response.raise_for_status()
        final_url = response.url
        if not allowed_url(final_url):
            raise ValueError(f"Redirect left approved USGS domains: {final_url}")
        header_size = response.headers.get("Content-Length")
        if header_size and int(header_size) > max_bytes:
            raise ValueError(f"HTTP Content-Length exceeds safety cap for {asset['filename']}")
        payload = bytearray()
        for chunk in response.iter_content(chunk_size=65536):
            if chunk:
                payload.extend(chunk)
                if len(payload) > max_bytes:
                    raise ValueError(f"Downloaded asset exceeds safety cap: {asset['filename']}")
        raw = bytes(payload)
        if len(raw) != asset["declared_size_bytes"]:
            raise ValueError(
                f"Byte-count mismatch for {asset['filename']}: {len(raw)} != {asset['declared_size_bytes']}"
            )
        return raw, {
            "url": asset["url"],
            "final_url": final_url,
            "http_status": response.status_code,
            "content_type": response.headers.get("Content-Type"),
            "content_length_header": header_size,
            "bytes_read": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        }
    finally:
        response.close()


def csv_summary(raw: bytes) -> dict[str, Any]:
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("CSV header missing")
    rows = list(reader)
    nonempty = [row for row in rows if any(str(v or "").strip() for v in row.values())]
    headers = [str(h).strip() for h in reader.fieldnames]
    duplicates = sorted({h for h in headers if headers.count(h) > 1})
    return {
        "header": headers,
        "record_count": len(nonempty),
        "empty_rows": len(rows) - len(nonempty),
        "duplicate_headers": duplicates,
        "first_two_records_preview": nonempty[:2],
    }


def safe_zip_inventory(raw: bytes, filename: str) -> dict[str, Any]:
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = [info for info in archive.infolist() if not info.is_dir()]
        if len(infos) > MAX_ZIP_ENTRIES:
            raise ValueError(f"ZIP contains too many files: {filename}")
        total_uncompressed = sum(info.file_size for info in infos)
        if total_uncompressed > MAX_ZIP_UNCOMPRESSED_BYTES:
            raise ValueError(f"ZIP uncompressed size exceeds cap: {filename}")
        names = []
        shapefile_parts: dict[str, set[str]] = {}
        csv_tables = []
        for info in infos:
            name = info.filename
            path = PurePosixPath(name)
            mode = (info.external_attr >> 16) & 0o170000
            if path.is_absolute() or ".." in path.parts or "\\" in name or mode == 0o120000:
                raise ValueError(f"Unsafe ZIP member path or link: {name}")
            names.append(name)
            suffix = path.suffix.lower()
            if suffix in {".shp", ".shx", ".dbf", ".prj"}:
                shapefile_parts.setdefault(str(path.with_suffix("")), set()).add(suffix)
            if suffix == ".csv":
                raw_csv = archive.read(info)
                csv_tables.append({"member": name, **csv_summary(raw_csv)})
        shapefiles = []
        for stem, parts in sorted(shapefile_parts.items()):
            shapefiles.append({
                "stem": stem,
                "components": sorted(parts),
                "has_shp_shx_dbf": {".shp", ".shx", ".dbf"}.issubset(parts),
                "has_prj": ".prj" in parts,
            })
        return {
            "member_count": len(infos),
            "uncompressed_bytes": total_uncompressed,
            "members": sorted(names),
            "shapefile_groups": shapefiles,
            "csv_tables": csv_tables,
            "interpretation_limit": "Archive member inventory only; polygon topology, CRS semantics and field-label validity require separate review.",
        }


def parse_fgdc_domains(raw: bytes, attribute_name: str) -> dict[str, Any]:
    root = ET.fromstring(raw)
    result = {
        "title": root.findtext(".//idinfo/citation/citeinfo/title"),
        "abstract": root.findtext(".//idinfo/descript/abstract"),
        "attribute": None,
    }
    for attr in root.findall(".//attr"):
        if (attr.findtext("attrlabl") or "").strip() == attribute_name:
            result["attribute"] = {
                "definition": (attr.findtext("attrdef") or "").strip(),
                "domains": [
                    {
                        "value": (domain.findtext("edomv") or "").strip(),
                        "definition": (domain.findtext("edomvd") or "").strip(),
                    }
                    for domain in attr.findall(".//edom")
                ],
                "numeric_domains": [
                    {
                        "minimum": (domain.findtext("rdommin") or "").strip() or None,
                        "maximum": (domain.findtext("rdommax") or "").strip() or None,
                        "unit": (domain.findtext(".//attrunit") or "").strip() or None,
                        "resolution": (domain.findtext("attrmres") or "").strip() or None,
                    }
                    for domain in attr.findall(".//rdom")
                ],
            }
            break
    return result


def environmental_table_qa(raw: bytes) -> dict[str, Any]:
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    rows = list(reader)
    fields = list(reader.fieldnames or [])
    if len(rows) != 58:
        raise ValueError(f"Expected 58 Grand Canyon Dune Atlas rows, found {len(rows)}")
    ids = [str(row.get("DunefieldI") or "").strip() for row in rows]
    names = [str(row.get("Dunefield") or "").strip() for row in rows]
    if len(set(ids)) != 58 or len(set(names)) != 58 or any(not x for x in ids + names):
        raise ValueError("Grand Canyon Dune Atlas IDs/names are missing or duplicated")
    missing = {
        field: sum(not str(row.get(field) or "").strip() for row in rows)
        for field in fields
    }
    river_chainage_records = []
    for row in rows:
        raw_mile = str(row.get("TENTH_MILE") or "").strip()
        try:
            river_mile = float(raw_mile)
        except ValueError:
            raise ValueError(f"Invalid TENTH_MILE chainage for Dune Atlas ID {row.get('DunefieldI')}: {raw_mile!r}") from None
        if not math.isfinite(river_mile):
            raise ValueError(f"Non-finite TENTH_MILE chainage for Dune Atlas ID {row.get('DunefieldI')}")
        river_chainage_records.append({
            "dunefield_id": str(row["DunefieldI"]).strip(),
            "dunefield": str(row["Dunefield"]).strip(),
            "river_mile_from_lees_ferry": river_mile,
        })
    return {
        "record_count": len(rows),
        "column_count": len(fields),
        "columns": fields,
        "unique_dunefield_ids": len(set(ids)),
        "unique_dunefield_names": len(set(names)),
        "missing_values_per_column": missing,
        "all_columns_complete": all(value == 0 for value in missing.values()),
        "river_chainage_record_count": len(river_chainage_records),
        "river_chainage_records": sorted(river_chainage_records, key=lambda row: row["river_mile_from_lees_ferry"]),
        "interpretation": "58 site-level environmental records; TENTH_MILE values are source-defined Lees Ferry river-mile chainages, not ANALOG-X benchmark labels.",
    }


def environmental_metadata_qa(raw: bytes) -> dict[str, Any]:
    root = ET.fromstring(raw)
    attributes = []
    missing_unit_fields = []
    for attr in root.findall(".//attr"):
        label = (attr.findtext("attrlabl") or "").strip()
        definition = (attr.findtext("attrdef") or "").strip()
        source_unit = (attr.findtext(".//attrunit") or "").strip() or None
        if source_unit:
            unit_interpretation = source_unit
            unit_basis = "FGDC attrunit"
        elif label == "Area_m2" and "square meters" in definition.lower():
            unit_interpretation = "square metres"
            unit_basis = "explicitly stated in source definition"
        elif label == "TENTH_MILE" and "river mile" in definition.lower():
            unit_interpretation = "river miles in the GCMRC river-mile system"
            unit_basis = "explicitly stated in source definition"
        elif label == "RiverFlowDirection" and "degrees" in definition.lower():
            unit_interpretation = "degrees"
            unit_basis = "explicitly stated in source definition"
        elif label in {"RiverFlowDirection_sine", "RiverFlowDirection_cosine"}:
            unit_interpretation = "unitless trigonometric component"
            unit_basis = "mathematical definition in source metadata"
        elif label in {"DunefieldI", "Dunefield", "DASTD", "RFDirectionCat", "RF_DASTD_cat", "GeomorphGroup", "Climate"}:
            unit_interpretation = "not applicable (identifier, name or categorical field)"
            unit_basis = "source field definition/domain"
        else:
            unit_interpretation = "not specified by source metadata; do not infer"
            unit_basis = "no FGDC attrunit or explicit unit in definition"
            missing_unit_fields.append(label)
        attributes.append({
            "name": label,
            "definition": definition,
            "source_attrunit": source_unit,
            "unit_interpretation": unit_interpretation,
            "unit_basis": unit_basis,
            "domains": [
                {
                    "value": (domain.findtext("edomv") or "").strip(),
                    "definition": (domain.findtext("edomvd") or "").strip(),
                }
                for domain in attr.findall(".//edom")
            ],
            "numeric_domains": [
                {
                    "minimum": (domain.findtext("rdommin") or "").strip() or None,
                    "maximum": (domain.findtext("rdommax") or "").strip() or None,
                    "unit": (domain.findtext(".//attrunit") or "").strip() or None,
                    "resolution": (domain.findtext("attrmres") or "").strip() or None,
                }
                for domain in attr.findall(".//rdom")
            ],
        })
    return {
        "title": root.findtext(".//idinfo/citation/citeinfo/title"),
        "attribute_count": len(attributes),
        "attributes": attributes,
        "fields_with_unspecified_units": missing_unit_fields,
        "unit_policy": "Units are recorded only when explicit in FGDC metadata or the source field definition; column-name suffixes are not treated as proof.",
    }


def paired_landcover_change_diagnostic(
    rows: list[dict[str, Any]],
    interval_code: str,
) -> dict[str, Any]:
    """Summarise paired active/inactive change metrics within the same source site."""
    interval_rows = [row for row in rows if str(row.get("Surv_Int") or "").strip() == interval_code]
    by_site: dict[int, dict[str, float]] = {}
    for row in interval_rows:
        raw_site_id = str(row.get("Site_No") or "").strip()
        try:
            if not raw_site_id:
                raise ValueError
            site_id = int(raw_site_id)
        except (TypeError, ValueError):
            raise ValueError(
                f"Missing or invalid Site_No {raw_site_id!r} in survey interval {interval_code}"
            ) from None
        if site_id in by_site:
            raise ValueError(f"Duplicate Site_No {site_id} in survey interval {interval_code}")
        values = by_site.setdefault(site_id, {})
        for state, field in (
            ("active", "Dune_Act_Ztot"),
            ("inactive", "Dune_Inact_Ztot"),
            ("active_net", "Dune_Act_Znet"),
            ("inactive_net", "Dune_Inact_Znet"),
        ):
            raw_value = str(row.get(field) or "").strip()
            if raw_value.upper() in {"", "NA", "N/A", "NULL"}:
                continue
            try:
                value = float(raw_value)
            except ValueError:
                raise ValueError(
                    f"Invalid numeric value for {field} at Site_No {site_id} in {interval_code}: {raw_value!r}"
                ) from None
            if not math.isfinite(value):
                raise ValueError(
                    f"Non-finite value for {field} at Site_No {site_id} in {interval_code}: {raw_value!r}"
                )
            values[state] = value

    total_pairs = [
        (site, values["active"], values["inactive"])
        for site, values in sorted(by_site.items())
        if "active" in values and "inactive" in values
    ]
    net_pairs = [
        (site, values["active_net"], values["inactive_net"])
        for site, values in sorted(by_site.items())
        if "active_net" in values and "inactive_net" in values
    ]

    def summarize(pairs: list[tuple[int, float, float]], ratio: bool = False) -> dict[str, Any]:
        differences = [active - inactive for _, active, inactive in pairs]
        ratios = [active / inactive for _, active, inactive in pairs if ratio and inactive > 0]
        active_greater = sum(active > inactive for _, active, inactive in pairs)
        inactive_greater = sum(active < inactive for _, active, inactive in pairs)
        equal = len(pairs) - active_greater - inactive_greater
        return {
            "paired_site_count": len(pairs),
            "active_greater_site_count": active_greater,
            "inactive_greater_site_count": inactive_greater,
            "equal_site_count": equal,
            "median_active": statistics.median([active for _, active, _ in pairs]) if pairs else None,
            "median_inactive": statistics.median([inactive for _, _, inactive in pairs]) if pairs else None,
            "median_active_minus_inactive": statistics.median(differences) if differences else None,
            "positive_denominator_ratio_site_count": len(ratios),
            "median_active_to_inactive_ratio": statistics.median(ratios) if ratios else None,
            "site_ids": [site for site, _, _ in pairs],
        }

    return {
        "interval_code": interval_code,
        "paired_total_change": summarize(total_pairs, ratio=True),
        "paired_net_change": summarize(net_pairs, ratio=False),
        "interpretation_limit": "Within-site descriptive comparison of source-published land-cover classes; Ztot is total vertical surface change (deposition plus erosion), not direct aeolian mass flux, and runoff or other geomorphic agents can contribute. This is not an independent label set or Earth-to-Mars validation.",
    }


def validate_site_interval_uniqueness(rows: list[dict[str, Any]]) -> int:
    """Reject malformed identifiers and duplicate (site, survey-interval) records."""
    seen: set[tuple[int, str]] = set()
    for row in rows:
        raw_site_id = str(row.get("Site_No") or "").strip()
        interval = str(row.get("Surv_Int") or "").strip()
        try:
            if not raw_site_id:
                raise ValueError
            site_id = int(raw_site_id)
        except (TypeError, ValueError):
            raise ValueError(f"Missing or invalid Site_No {raw_site_id!r} in source table") from None
        if not interval:
            raise ValueError(f"Missing Surv_Int for Site_No {site_id} in source table")
        key = (site_id, interval)
        if key in seen:
            raise ValueError(f"Duplicate (Site_No, Surv_Int) record: {key!r}")
        seen.add(key)
    return len(seen)


PUBLISHED_RIVER_KM_TABLE1: dict[int, int] = {
    1: 24, 2: 42, 3: 64, 4: 105, 5: 117, 6: 121,
    7: 134, 8: 137, 9: 138, 10: 148, 11: 175, 12: 220,
    13: 221, 14: 222, 15: 225, 16: 248, 17: 301, 18: 330,
    19: 349, 20: 359, 21: 364, 22: 365, 23: 381, 24: 383,
}


def crosscheck_river_km_against_published_table1(
    site_chainage_records: list[dict[str, Any]],
    distance_reference_field: dict[str, Any],
) -> dict[str, Any]:
    """Compare source KM with integer River KM in the paper, preserving discrepancies."""
    definition = str(distance_reference_field.get("definition") or "")
    domains = distance_reference_field.get("numeric_domains") or []
    units = {str(domain.get("unit") or "").strip().lower() for domain in domains}
    if "glen canyon dam" not in definition.lower() or "kilometers" not in units:
        raise ValueError("KM comparison origin/units are not confirmed by the USGS FGDC metadata")
    try:
        source_resolution_km = float(domains[0].get("resolution"))
    except (IndexError, TypeError, ValueError):
        raise ValueError("KM source resolution is missing or non-numeric") from None
    if not math.isfinite(source_resolution_km) or source_resolution_km <= 0:
        raise ValueError(f"Invalid KM source resolution: {source_resolution_km!r}")

    observed: dict[int, float] = {}
    for row in site_chainage_records:
        try:
            site_no = int(row["site_no"])
            value = float(row["km_from_glen_canyon_dam"])
        except (KeyError, TypeError, ValueError):
            raise ValueError(f"Malformed source KM record: {row!r}") from None
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"Invalid source KM value for Site_No {site_no}: {value!r}")
        if site_no in observed:
            raise ValueError(f"Duplicate Site_No {site_no} in source KM comparison input")
        observed[site_no] = value

    expected_sites = set(PUBLISHED_RIVER_KM_TABLE1)
    observed_sites = set(observed)
    if observed_sites != expected_sites:
        raise ValueError(
            "Source KM site IDs do not match peer-reviewed Table 1: "
            f"missing={sorted(expected_sites - observed_sites)}, unexpected={sorted(observed_sites - expected_sites)}"
        )

    comparisons = []
    for site_no in sorted(expected_sites):
        source_value = observed[site_no]
        published_value = float(PUBLISHED_RIVER_KM_TABLE1[site_no])
        difference = source_value - published_value
        comparisons.append({
            "site_no": site_no,
            "source_km_from_glen_canyon_dam": source_value,
            "published_table1_river_km_integer": int(published_value),
            "source_minus_published_km": difference,
            "absolute_difference_km": abs(difference),
        })

    # Table 1 is integer-km; the USGS FGDC field is reported to 0.1 km.
    tolerance_km = 0.5 + source_resolution_km / 2.0
    outside_tolerance = [
        row for row in comparisons
        if row["absolute_difference_km"] > tolerance_km
    ]

    by_source_km: dict[float, list[int]] = {}
    for row in comparisons:
        by_source_km.setdefault(row["source_km_from_glen_canyon_dam"], []).append(row["site_no"])
    duplicate_source_km_groups = []
    for source_km, site_nos in sorted(by_source_km.items()):
        if len(site_nos) > 1:
            duplicate_source_km_groups.append({
                "source_km_from_glen_canyon_dam": source_km,
                "site_nos": sorted(site_nos),
                "published_table1_river_km_by_site": [
                    {
                        "site_no": site_no,
                        "published_table1_river_km_integer": PUBLISHED_RIVER_KM_TABLE1[site_no],
                    }
                    for site_no in sorted(site_nos)
                ],
            })

    return {
        "status": (
            "two_site_values_differ_beyond_integer_table_and_source_resolution"
            if outside_tolerance
            else "all_site_values_within_integer_table_and_source_resolution"
        ),
        "source_field": "KM",
        "published_comparison": {
            "citation": "Caster et al. (2026), Journal of Geophysical Research: Earth Surface, Table 1",
            "doi": "10.1029/2025JF009087",
            "url": "https://doi.org/10.1029/2025JF009087",
            "published_column": "River KM",
            "published_units": "kilometers downstream from Glen Canyon Dam",
            "published_precision_decimal_places": 0,
        },
        "source_definition": definition,
        "source_resolution_km": source_resolution_km,
        "comparison_tolerance_km": tolerance_km,
        "tolerance_rule": "0.5 km half-width for integer Table 1 values plus half the 0.1 km USGS source resolution",
        "site_count_compared": len(comparisons),
        "site_count_within_tolerance": len(comparisons) - len(outside_tolerance),
        "site_count_outside_tolerance": len(outside_tolerance),
        "maximum_absolute_difference_km": max(row["absolute_difference_km"] for row in comparisons),
        "mean_absolute_difference_km": statistics.mean(row["absolute_difference_km"] for row in comparisons),
        "sites_outside_tolerance": outside_tolerance,
        "duplicate_source_chainage_groups": duplicate_source_km_groups,
        "site_comparisons": comparisons,
        "interpretation_limit": (
            "Both sources define downstream distance from Glen Canyon Dam, but their rounded site values do not "
            "fully reproduce one another. The deviations at Sites 13 and 16 are retained as source-to-paper "
            "consistency flags, not silently corrected or attributed to a specific cause. The source KM field "
            "also assigns 220.4 km to both Sites 12 and 13 while Table 1 lists 220 and 221 km. This audit does "
            "not decide which published/source value is more accurate, establish site-position uncertainty, or "
            "create a new site-identity crosswalk."
        ),
    }


PUBLISHED_INACTIVE_COVER_TABLE1_PERCENT: dict[int, float] = {
    1: 8.1, 2: 0.0, 3: 15.4, 4: 58.5, 5: 57.6, 6: 12.5,
    7: 77.7, 8: 22.2, 9: 79.5, 10: 43.8, 11: 15.1, 12: 39.4,
    13: 34.8, 14: 20.9, 15: 10.3, 16: 60.4, 17: 69.9, 18: 42.6,
    19: 52.0, 20: 72.3, 21: 56.3, 22: 50.8, 23: 39.6, 24: 40.6,
}


def crosscheck_inactive_cover_against_published_table1(
    site_values: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compare the raw USGS field against the paper's one-decimal Table 1 values."""
    observed = {
        int(row["site_no"]): float(row["dunefield_inactive_area_percent"])
        for row in site_values
    }
    expected_sites = set(PUBLISHED_INACTIVE_COVER_TABLE1_PERCENT)
    observed_sites = set(observed)
    if observed_sites != expected_sites:
        raise ValueError(
            "Dune_Inact_Cover site IDs do not match peer-reviewed Table 1: "
            f"missing={sorted(expected_sites - observed_sites)}, unexpected={sorted(observed_sites - expected_sites)}"
        )

    comparisons = []
    for site_no in sorted(expected_sites):
        source_value = observed[site_no]
        published_value = PUBLISHED_INACTIVE_COVER_TABLE1_PERCENT[site_no]
        difference = source_value - published_value
        absolute_difference = abs(difference)
        comparisons.append({
            "site_no": site_no,
            "source_dunefield_inactive_area_percent": source_value,
            "published_table1_inactive_sand_cover_percent_1dp": published_value,
            "source_minus_published_percentage_points": difference,
            "absolute_difference_percentage_points": absolute_difference,
        })

    max_difference = max(row["absolute_difference_percentage_points"] for row in comparisons)
    rounding_tolerance = 0.051
    if max_difference > rounding_tolerance:
        outliers = [
            row for row in comparisons
            if row["absolute_difference_percentage_points"] > rounding_tolerance
        ]
        raise ValueError(
            "Dune_Inact_Cover does not reproduce published Table 1 within the one-decimal rounding tolerance: "
            f"{outliers!r}"
        )

    return {
        "status": "all_24_site_values_reproduce_published_table1_within_one_decimal_rounding",
        "source_field": "Dune_Inact_Cover",
        "published_comparison": {
            "citation": "Caster et al. (2026), Journal of Geophysical Research: Earth Surface, Table 1",
            "doi": "10.1029/2025JF009087",
            "url": "https://doi.org/10.1029/2025JF009087",
            "published_column": "Inactive sand cover (%)",
            "published_precision_decimal_places": 1,
            "tolerance_percentage_points": rounding_tolerance,
        },
        "site_count_compared": len(comparisons),
        "sites_within_tolerance": len(comparisons),
        "maximum_absolute_difference_percentage_points": max_difference,
        "mean_absolute_difference_percentage_points": statistics.mean(
            row["absolute_difference_percentage_points"] for row in comparisons
        ),
        "site_comparisons": comparisons,
        "interpretation_limit": (
            "This reproduces the paper's rounded whole-dunefield inactive-sand area shares from the source CSV. "
            "It does not compare or validate polygon-level vegetation/biocrust percentages and does not resolve "
            "the exact-20% polygon classification boundary."
        ),
    }


def summarize_inactive_cover_by_site(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize Dune_Inact_Cover without confusing it with polygon vegetation cover."""
    values_by_site: dict[int, float] = {}
    for row in rows:
        try:
            site_no = int(row["Site_No"])
            value = float(row["Dune_Inact_Cover"])
        except (KeyError, TypeError, ValueError):
            raise ValueError(f"Missing or invalid Dune_Inact_Cover value in row: {row!r}") from None
        if not math.isfinite(value) or value < 0 or value > 100:
            raise ValueError(f"Dune_Inact_Cover outside 0-100 percent for Site_No {site_no}: {value!r}")
        previous = values_by_site.setdefault(site_no, value)
        if not math.isclose(previous, value, rel_tol=0, abs_tol=1e-9):
            raise ValueError(
                f"Dune_Inact_Cover changes across survey intervals for Site_No {site_no}: {previous} vs {value}"
            )

    site_values = [
        {"site_no": site_no, "dunefield_inactive_area_percent": value}
        for site_no, value in sorted(values_by_site.items())
    ]
    numeric_values = [row["dunefield_inactive_area_percent"] for row in site_values]
    exact_twenty = [
        row["site_no"] for row in site_values
        if math.isclose(row["dunefield_inactive_area_percent"], 20.0, rel_tol=0, abs_tol=1e-9)
    ]
    nearest = sorted(
        site_values,
        key=lambda row: (
            abs(row["dunefield_inactive_area_percent"] - 20.0),
            row["site_no"],
        ),
    )
    return {
        "source_field": "Dune_Inact_Cover",
        "source_record_count": len(rows),
        "unique_site_count": len(site_values),
        "site_value_count": len(numeric_values),
        "minimum_percent": min(numeric_values) if numeric_values else None,
        "median_percent": statistics.median(numeric_values) if numeric_values else None,
        "maximum_percent": max(numeric_values) if numeric_values else None,
        "site_count_exactly_20_percent": len(exact_twenty),
        "site_nos_exactly_20_percent": exact_twenty,
        "closest_sites_to_20_percent": [
            {
                **row,
                "absolute_difference_from_20_percentage_points": abs(
                    row["dunefield_inactive_area_percent"] - 20.0
                ),
            }
            for row in nearest[:3]
        ],
        "site_values": site_values,
        "is_polygon_level_vegetation_or_biocrust_cover": False,
        "interpretation_limit": (
            "Dune_Inact_Cover is the percentage of the entire dunefield mapped as inactive sand. "
            "It is not the vegetation/biocrust cover percentage within each polygon and cannot resolve "
            "whether a polygon at exactly 20% cover belongs to the ActiveSand or InactiveSand class."
        ),
    }


def build_landcover_classification_semantics_audit(
    tabular_qa: dict[str, Any],
    shapefile_qa: dict[str, Any],
) -> dict[str, Any]:
    """Cross-reference source metadata and the published method without recoding source classes."""
    class_domains = (
        shapefile_qa.get("published_class_definitions") or {}
    ).get("domains") or {}
    active_definition = str(class_domains.get("ActiveSand") or "")
    inactive_definition = str(class_domains.get("InactiveSand") or "")
    inactive_cover = tabular_qa.get("inactive_sand_cover_definition") or {}
    tabular_definition = str(inactive_cover.get("definition") or "")
    inactive_area_summary = tabular_qa.get("inactive_cover_site_summary") or {}

    if not active_definition or not inactive_definition or not tabular_definition:
        raise ValueError("Required ActiveSand/InactiveSand class definitions are missing from source metadata")

    shapefile_says_ge = "20% or more" in inactive_definition.lower()
    tabular_says_gt = "greater than 20%" in tabular_definition.lower()
    if not shapefile_says_ge or not tabular_says_gt:
        raise ValueError(
            "Expected source threshold wording was not found: shapefile should state '20% or more' "
            "and Dune_Inact_Cover metadata should state 'greater than 20%'"
        )

    return {
        "status": "source_metadata_threshold_wording_mismatch_multi_criterion_paper_method_preserved_no_reclassification",
        "source_classes_preserved_without_reclassification": True,
        "analogue_or_benchmark_labels_created": 0,
        "threshold_wording_comparison": {
            "shapefile_class_field": "Class",
            "shapefile_inactive_sand_domain": inactive_definition,
            "shapefile_threshold_interpretation": "20% or more (>=20%)",
            "tabular_field": "Dune_Inact_Cover",
            "tabular_field_definition": tabular_definition,
            "tabular_threshold_interpretation": "greater than 20% (>20%) plus no visible indicators of aeolian transport",
            "wording_differs_at_exactly_20_percent": True,
            "boundary_status": "unresolved_in_source_metadata; exact-20 polygon-level cover observations are not supplied",
        },
        "published_peer_reviewed_method": {
            "title": "Fluvially Sourced Sediment Supply and Climate Modulate Morphodynamics and State Transitions in Bistable Aeolian Dunefields",
            "doi": "10.1029/2025JF009087",
            "url": "https://doi.org/10.1029/2025JF009087",
            "method_summary": (
                "The paper mapped active aeolian sand as highly reflective sand with unvegetated, "
                "non-biocrusted dune morphology and/or field evidence of recent aeolian transport "
                "(including wind ripples, lee sand shadows, or observed transport); vegetation within the "
                "active portion was below 20%. Inactive sand was mapped where the dominant substrate was "
                "sand and one of the paper's inactivity cues applied: vegetation/biocrust cover above 20%; "
                "dune morphology without evidence of recent aeolian transport; or sand surrounding active "
                "patches within a defined dunefield. The paper therefore describes a multi-criterion field "
                "interpretation, not a universal binary threshold based only on vegetation percentage."
            ),
            "method_is_single_threshold_only": False,
        },
        "dune_inactive_cover_site_summary": inactive_area_summary,
        "why_the_site_field_cannot_resolve_the_boundary": (
            "Dune_Inact_Cover measures the share of each whole dunefield mapped as InactiveSand, based on "
            "the shapefile classes. It is not the percentage of vegetation/biocrust cover within an individual "
            "polygon. An absence of site-level values exactly equal to 20% is therefore not evidence that no "
            "polygon has exactly 20% vegetation/biocrust cover."
        ),
        "required_before_numeric_class_reinterpretation": [
            "Obtain source-author clarification of the >=20% versus >20% metadata wording.",
            "Obtain polygon-level vegetation/biocrust cover observations or an authoritative per-polygon decision rule.",
            "Preserve the published ActiveSand/InactiveSand feature labels as external source categories until clarification.",
            "Do not infer a binary label from Dune_Inact_Cover or silently change the exact-20% boundary.",
        ],
        "interpretation_limit": (
            "This is a source-definition consistency audit, not evidence that any polygon is misclassified. "
            "It does not create a project benchmark label set or validate Earth-Mars transferability."
        ),
    }


def tabular_archive_qa(raw: bytes) -> dict[str, Any]:
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        csv_names = [name for name in archive.namelist() if name.lower().endswith(".csv")]
        xml_names = [name for name in archive.namelist() if name.lower().endswith(".xml")]
        if len(csv_names) != 1 or len(xml_names) != 1:
            raise ValueError("Unexpected Grand Canyon tabular archive contents")
        rows = list(csv.DictReader(io.StringIO(archive.read(csv_names[0]).decode("utf-8-sig"))))
        if len(rows) != 88:
            raise ValueError(f"Expected 88 topographic-change rows, found {len(rows)}")
        site_interval_record_count = validate_site_interval_uniqueness(rows)
        sites = sorted({int(row["Site_No"]) for row in rows})
        km_by_site: dict[int, float] = {}
        for row in rows:
            site_id = int(row["Site_No"])
            raw_km = str(row.get("KM") or "").strip()
            try:
                km_value = float(raw_km)
            except ValueError:
                raise ValueError(f"Invalid KM linear-reference value for Site_No {site_id}: {raw_km!r}") from None
            if not math.isfinite(km_value) or km_value <= 0:
                raise ValueError(f"Non-finite or non-positive KM linear-reference value for Site_No {site_id}: {raw_km!r}")
            previous = km_by_site.setdefault(site_id, km_value)
            if not math.isclose(previous, km_value, rel_tol=0, abs_tol=1e-9):
                raise ValueError(f"KM chainage changes across intervals for Site_No {site_id}: {previous} vs {km_value}")
        site_chainage_records = [
            {"site_no": site_id, "km_from_glen_canyon_dam": km_by_site[site_id]}
            for site_id in sorted(km_by_site)
        ]
        intervals: dict[str, int] = {}
        for row in rows:
            interval = str(row.get("Surv_Int") or "").strip()
            intervals[interval] = intervals.get(interval, 0) + 1
        if len(sites) != 24 or intervals != {"T1": 16, "T2": 24, "T3": 24, "T4": 24}:
            raise ValueError(f"Unexpected site/interval structure: sites={len(sites)}, intervals={intervals}")
        t3 = [row for row in rows if row["Surv_Int"] == "T3"]
        paired_t3 = paired_landcover_change_diagnostic(rows, "T3")

        def mean(field: str) -> dict[str, Any]:
            values = []
            for row in t3:
                raw_value = str(row.get(field) or "").strip()
                if raw_value.upper() in {"", "NA", "N/A", "NULL"}:
                    continue
                value = float(raw_value)
                if math.isfinite(value):
                    values.append(value)
            return {"n": len(values), "mean": sum(values) / len(values) if values else None}

        reproduced = {
            "Dune_Ztot": {"computed": mean("Dune_Ztot"), "published_mean_mm_per_year": 4.8},
            "Dune_Act_Ztot": {"computed": mean("Dune_Act_Ztot"), "published_mean_mm_per_year": 6.56},
            "Dune_Inact_Ztot": {"computed": mean("Dune_Inact_Ztot"), "published_mean_mm_per_year": 1.51},
            "Dune_Act_Znet": {"computed": mean("Dune_Act_Znet"), "published_mean_mm_per_year": -1.98},
            "Dune_Inact_Znet": {"computed": mean("Dune_Inact_Znet"), "published_mean_mm_per_year": 0.05},
        }
        for name, values in reproduced.items():
            observed = values["computed"]["mean"]
            if observed is None or abs(observed - values["published_mean_mm_per_year"]) > 0.05:
                raise ValueError(f"Downloaded topographic table does not reproduce published T3 mean for {name}")
        tabular_metadata = archive.read(xml_names[0])
        interval_metadata = parse_fgdc_domains(tabular_metadata, "Surv_Int")
        interval_domains = (interval_metadata.get("attribute") or {}).get("domains", [])
        t3_definition = next(
            (domain.get("definition") for domain in interval_domains if domain.get("value") == "T3"),
            None,
        )
        if not t3_definition or "2013" not in t3_definition or "2021" not in t3_definition:
            raise ValueError(f"Source metadata does not verify T3 as 2013-2021: {t3_definition!r}")
        paired_t3["interval_definition"] = t3_definition
        inactive_cover_metadata = parse_fgdc_domains(tabular_metadata, "Dune_Inact_Cover")
        inactive_cover_site_summary = summarize_inactive_cover_by_site(rows)
        inactive_cover_site_summary["published_table1_crosscheck"] = (
            crosscheck_inactive_cover_against_published_table1(
                inactive_cover_site_summary["site_values"]
            )
        )
        km_reference_metadata = parse_fgdc_domains(tabular_metadata, "KM")
        km_reference = km_reference_metadata.get("attribute") or {}
        river_km_table1_crosscheck = crosscheck_river_km_against_published_table1(
            site_chainage_records,
            km_reference,
        )
        km_definition = str(km_reference.get("definition") or "")
        km_numeric_domains = km_reference.get("numeric_domains") or []
        km_units = {str(domain.get("unit") or "").strip().lower() for domain in km_numeric_domains}
        if "glen canyon dam" not in km_definition.lower() or "kilometers" not in km_units:
            raise ValueError("KM linear-reference origin/unit not verified from tabular FGDC metadata")
        return {
            "csv_member": csv_names[0],
            "metadata_member": xml_names[0],
            "record_count": len(rows),
            "site_interval_record_count": site_interval_record_count,
            "unique_site_ids": len(sites),
            "site_ids": sites,
            "site_chainage_record_count": len(site_chainage_records),
            "site_chainage_records": site_chainage_records,
            "river_km_published_table1_crosscheck": river_km_table1_crosscheck,
            "survey_interval_counts": intervals,
            "survey_interval_definitions": interval_metadata["attribute"],
            "inactive_sand_cover_definition": inactive_cover_metadata["attribute"],
            "inactive_cover_site_summary": inactive_cover_site_summary,
            "distance_reference_field": km_reference,
            "classification_boundary_note": "The shapefile Class domain describes InactiveSand as 20% or more vegetation/biocrust, while the tabular Dune_Inact_Cover definition says greater than 20% and no visible aeolian indicators. The peer-reviewed mapping method is multi-criterion: inactivity can also be assigned where recent aeolian-transport indicators are absent or where inactive sand surrounds active patches. Dune_Inact_Cover is the share of the entire dunefield mapped as inactive, not polygon-level vegetation/biocrust cover. Preserve source-published categories and do not reclassify the exact 20% boundary without source-author clarification.",
            "t3_2013_2021_published_summary_reproduction": reproduced,
            "t3_paired_site_diagnostic": paired_t3,
            "published_units": "mm yr-1, as defined in the peer-reviewed paper",
            "publication_doi": "10.1029/2025JF009087",
            "publication_reproduction_passed": True,
            "interpretation_limit": "This reproduces published Earth-study summaries; Ztot is total vertical surface change (deposition plus erosion), not a direct aeolian mass-flux measurement. Runoff and other geomorphic agents can contribute to surface change, especially in inactive cover. This is not an Earth-to-Mars transferability test.",
        }


def build_geometry_issue_ledger(feature_rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Create a reviewer-facing issue ledger without changing source geometries."""
    from collections import Counter, defaultdict

    invalid_features = []
    invalid_reason_counts: Counter[str] = Counter()
    invalid_by_site: Counter[int] = Counter()
    invalid_by_class: Counter[str] = Counter()
    invalid_by_zone: Counter[str] = Counter()
    repaired_rows = []
    area_delta = 0.0

    for feature in feature_rows:
        geometry = feature["geometry"]
        repaired = make_valid(geometry)
        repaired_rows.append((feature, repaired))
        area_delta += abs(repaired.area - geometry.area)
        if not geometry.is_valid:
            full_reason = explain_validity(geometry)
            reason_type = full_reason.split("[")[0]
            invalid_reason_counts[reason_type] += 1
            invalid_by_site[feature["site_no"]] += 1
            invalid_by_class[feature["class"]] += 1
            invalid_by_zone[feature["zone"]] += 1
            invalid_features.append({
                "source_feature_index_0_based": feature["source_feature_index_0_based"],
                "source_record_number_1_based": feature["source_record_number_1_based"],
                "site_no": feature["site_no"],
                "class": feature["class"],
                "zone": feature["zone"],
                "geometry_type": geometry.geom_type,
                "validity_reason": full_reason,
                "validity_reason_type": reason_type,
            })

    grouped: dict[tuple[int, str], list[tuple[dict[str, Any], Any]]] = defaultdict(list)
    for feature, repaired in repaired_rows:
        grouped[(feature["site_no"], feature["zone"])].append((feature, repaired))

    overlap_pairs = []
    overlap_area_sum = 0.0
    max_overlap_area = 0.0
    for (site_no, zone), rows in sorted(grouped.items()):
        rows.sort(key=lambda item: item[0]["source_feature_index_0_based"])
        for i in range(len(rows)):
            left_feature, left_geometry = rows[i]
            for j in range(i + 1, len(rows)):
                right_feature, right_geometry = rows[j]
                if left_feature["class"] == right_feature["class"]:
                    continue
                overlap_area = left_geometry.intersection(right_geometry).area
                if overlap_area <= 0.1:
                    continue
                overlap_pairs.append({
                    "site_no": site_no,
                    "zone": zone,
                    "left_source_feature_index_0_based": left_feature["source_feature_index_0_based"],
                    "left_source_record_number_1_based": left_feature["source_record_number_1_based"],
                    "left_class": left_feature["class"],
                    "right_source_feature_index_0_based": right_feature["source_feature_index_0_based"],
                    "right_source_record_number_1_based": right_feature["source_record_number_1_based"],
                    "right_class": right_feature["class"],
                    "overlap_area_m2_after_in_memory_make_valid": overlap_area,
                })
                overlap_area_sum += overlap_area
                max_overlap_area = max(max_overlap_area, overlap_area)

    def counts_as_rows(
        counter: Counter[Any],
        key: str,
        count_label: str = "invalid_feature_count",
    ) -> list[dict[str, Any]]:
        return [
            {key: value, count_label: count}
            for value, count in sorted(counter.items(), key=lambda item: item[0])
        ]

    overlap_by_site: Counter[int] = Counter(row["site_no"] for row in overlap_pairs)
    overlap_by_zone: Counter[str] = Counter(row["zone"] for row in overlap_pairs)

    return {
        "invalid_geometry_count": len(invalid_features),
        "invalid_geometry_reasons": dict(sorted(invalid_reason_counts.items())),
        "invalid_geometry_counts_by_site": counts_as_rows(invalid_by_site, "site_no"),
        "invalid_geometry_counts_by_class": counts_as_rows(invalid_by_class, "class"),
        "invalid_geometry_counts_by_zone": counts_as_rows(invalid_by_zone, "zone"),
        "invalid_feature_ledger": sorted(
            invalid_features,
            key=lambda row: row["source_feature_index_0_based"],
        ),
        "make_valid_area_delta_total_m2_diagnostic_only": area_delta,
        "cross_class_overlap_pair_count_over_0_1_m2": len(overlap_pairs),
        "cross_class_overlap_pair_counts_by_site": counts_as_rows(overlap_by_site, "site_no", "overlap_pair_count"),
        "cross_class_overlap_pair_counts_by_zone": counts_as_rows(overlap_by_zone, "zone", "overlap_pair_count"),
        "cross_class_overlap_area_sum_m2_pairwise_diagnostic": overlap_area_sum,
        "cross_class_overlap_max_area_m2_pairwise_diagnostic": max_overlap_area,
        "cross_class_overlap_pair_ledger": overlap_pairs,
        "raw_geometries_modified_or_rewritten": False,
        "feature_identifier_note": (
            "The source shapefile has no persistent feature-ID attribute. The zero-based feature index "
            "and one-based shapefile record number identify row order within the supplied source archive; "
            "SiteNo, Class and Zone are retained as the source attributes. In-memory make_valid output "
            "is used only for diagnostic overlap calculations and is never written back."
        ),
    }


def shapefile_archive_qa(raw: bytes) -> dict[str, Any]:
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = [info for info in archive.infolist() if not info.is_dir()]
        safe_zip_inventory(raw, "Shapefile_datasets.zip")
        shp_names = [info.filename for info in infos if info.filename.lower().endswith(".shp")]
        csv_names = [info.filename for info in infos if info.filename.lower().endswith(".csv")]
        xml_names = [info.filename for info in infos if info.filename.lower().endswith("_metadata.xml")]
        if len(shp_names) != 1 or len(csv_names) != 1 or not xml_names:
            raise ValueError("Unexpected 2021 land-cover shapefile archive structure")
        with tempfile.TemporaryDirectory() as temp:
            archive.extractall(temp)
            shp_path = Path(temp) / shp_names[0]
            reader = shapefile.Reader(str(shp_path))
            fields = [field[0] for field in reader.fields[1:]]
            if not {"Class", "Zone", "SiteNo"}.issubset(fields):
                raise ValueError(f"Unexpected land-cover shapefile fields: {fields}")
            records = reader.records()
            shapes = reader.shapes()
            if len(records) != 331 or len(shapes) != 331:
                raise ValueError(f"Expected 331 land-cover features, found {len(shapes)}")
            prj_path = shp_path.with_suffix(".prj")
            if not prj_path.exists():
                raise ValueError("Land-cover shapefile is missing its .prj")
            crs = CRS.from_wkt(prj_path.read_text(encoding="utf-8"))
            class_counts: dict[str, int] = {}
            zone_counts: dict[str, int] = {}
            site_ids = set()
            shapefile_attributes = []
            feature_rows = []
            raw_geometries = []
            for index, (shp, record) in enumerate(zip(shapes, records)):
                props = dict(zip(fields, record))
                site_no = int(props["SiteNo"])
                class_name = str(props["Class"])
                zone_name = str(props["Zone"])
                site_ids.add(site_no)
                class_counts[class_name] = class_counts.get(class_name, 0) + 1
                zone_counts[zone_name] = zone_counts.get(zone_name, 0) + 1
                shapefile_attributes.append((class_name, zone_name, site_no))
                geometry = shapely_shape(shp.__geo_interface__)
                raw_geometries.append(geometry)
                feature_rows.append({
                    "source_feature_index_0_based": index,
                    "source_record_number_1_based": index + 1,
                    "site_no": site_no,
                    "class": class_name,
                    "zone": zone_name,
                    "geometry": geometry,
                })

            sidecar = list(csv.DictReader(io.StringIO(archive.read(csv_names[0]).decode("utf-8-sig"))))
            sidecar_attributes = [
                (str(row["Class"]), str(row["Zone"]), int(row["SiteNo"]))
                for row in sidecar
            ]
            from collections import Counter
            attribute_match = Counter(shapefile_attributes) == Counter(sidecar_attributes)
            if not attribute_match:
                raise ValueError("Land-cover CSV sidecar does not match shapefile attributes")
            sidecar_row_order_match = shapefile_attributes == sidecar_attributes

            geometry_ledger = build_geometry_issue_ledger(feature_rows)
            xml_root = ET.fromstring(archive.read(xml_names[0]))
            class_definitions = {}
            zone_definitions = {}
            for attr in xml_root.findall(".//attr"):
                label = (attr.findtext("attrlabl") or "").strip()
                if label in {"Class", "Zone"}:
                    target = class_definitions if label == "Class" else zone_definitions
                    target["definition"] = (attr.findtext("attrdef") or "").strip()
                    target["domains"] = {
                        (domain.findtext("edomv") or "").strip(): (domain.findtext("edomvd") or "").strip()
                        for domain in attr.findall(".//edom")
                    }
            authority = crs.to_authority()
            return {
                "shapefile_member": shp_names[0],
                "feature_count": len(shapes),
                "geometry_type": sorted({geom.geom_type for geom in raw_geometries}),
                "field_names": fields,
                "crs_name": crs.name,
                "crs_authority": authority,
                "axis_units": [axis.unit_name for axis in crs.axis_info],
                "site_count": len(site_ids),
                "site_ids": sorted(site_ids),
                "class_counts": class_counts,
                "zone_counts": zone_counts,
                "csv_sidecar_member": csv_names[0],
                "csv_sidecar_record_count": len(sidecar),
                "csv_sidecar_matches_shapefile_attributes": attribute_match,
                "csv_sidecar_row_order_matches_shapefile": sidecar_row_order_match,
                "valid_geometry_count": len(shapes) - geometry_ledger["invalid_geometry_count"],
                **geometry_ledger,
                "same_site_zone_cross_class_overlap_pairs_over_0_1_m2_after_in_memory_make_valid": (
                    geometry_ledger["cross_class_overlap_pair_count_over_0_1_m2"]
                ),
                "same_site_zone_cross_class_overlap_area_sum_m2_pairwise_diagnostic": (
                    geometry_ledger["cross_class_overlap_area_sum_m2_pairwise_diagnostic"]
                ),
                "same_site_zone_max_cross_class_overlap_m2_pairwise_diagnostic": (
                    geometry_ledger["cross_class_overlap_max_area_m2_pairwise_diagnostic"]
                ),
                "published_class_definitions": class_definitions,
                "published_zone_definitions": zone_definitions,
                "interpretation_limit": (
                    "Invalid raw feature records and diagnostic cross-class overlaps are listed by source "
                    "feature index, one-based shapefile record number, SiteNo, Class and Zone. The source "
                    "archive has no persistent polygon feature ID. make_valid is used only in memory for "
                    "diagnostic area/overlap checks; original geometries remain unchanged. CSV sidecar "
                    "attribute order is checked separately. Source-author review is required before "
                    "polygon-area ranking or candidate-window intersection."
                ),
            }


def inspect_asset(raw: bytes, filename: str) -> dict[str, Any]:
    lower = filename.lower()
    if lower.endswith(".csv"):
        result = {"kind": "csv", **csv_summary(raw)}
        if filename == "GC_Dune_Atlas_Environmental_Variables.csv":
            result["environmental_table_qa"] = environmental_table_qa(raw)
        return result
    if lower.endswith(".zip"):
        result = {"kind": "zip", **safe_zip_inventory(raw, filename)}
        if filename == "Tabular_datasets.zip":
            result["tabular_qa"] = tabular_archive_qa(raw)
        elif filename == "Shapefile_datasets.zip":
            result["shapefile_qa"] = shapefile_archive_qa(raw)
        return result
    if lower.endswith(".xml"):
        ET.fromstring(raw)
        result = {"kind": "xml", "well_formed": True, "bytes": len(raw)}
        if filename == "Metadata_EnvironmentalAttributesForSBDs.xml":
            result["environmental_metadata_qa"] = environmental_metadata_qa(raw)
        return result
    raise ValueError(f"Unexpected allowlisted asset type: {filename}")


def build_linear_reference_crosswalk_gate(
    environmental_metadata: dict[str, Any],
    environmental_table_qa_report: dict[str, Any],
    tabular_qa: dict[str, Any],
) -> dict[str, Any]:
    """Normalize source-defined chainages and quantify ambiguity without asserting identity."""
    env_attributes = environmental_metadata.get("attributes") or []
    tenth_mile = next(
        (row for row in env_attributes if row.get("name") == "TENTH_MILE"),
        None,
    )
    km_reference = tabular_qa.get("distance_reference_field") or {}
    if tenth_mile is None or not km_reference:
        raise ValueError("Required river-distance metadata is missing for crosswalk assessment")

    tenth_definition = str(tenth_mile.get("definition") or "")
    tenth_numeric_domains = tenth_mile.get("numeric_domains") or []
    tenth_units = sorted({
        str(row.get("unit") or "").strip()
        for row in tenth_numeric_domains
        if row.get("unit")
    })
    km_definition = str(km_reference.get("definition") or "")
    km_domains = km_reference.get("numeric_domains") or []
    km_units = sorted({
        str(row.get("unit") or "").strip()
        for row in km_domains
        if row.get("unit")
    })
    if "river mile zero" not in tenth_definition.lower() or "lees ferry" not in tenth_definition.lower():
        raise ValueError("TENTH_MILE origin is not verified as the Lees Ferry gage in source metadata")
    if "river miles" not in {unit.lower() for unit in tenth_units}:
        raise ValueError("TENTH_MILE units are not verified as river miles in FGDC numeric metadata")
    if "glen canyon dam" not in km_definition.lower() or "kilometers" not in {unit.lower() for unit in km_units}:
        raise ValueError("KM origin/unit is not verified as Glen Canyon Dam / kilometers")

    env_chainage = environmental_table_qa_report.get("river_chainage_records") or []
    site_chainage = tabular_qa.get("site_chainage_records") or []
    if len(env_chainage) != 58 or len(site_chainage) != 24:
        raise ValueError(
            "Expected 58 environmental and 24 topographic chainage records before normalized proximity analysis"
        )

    env_ids = [str(row.get("dunefield_id") or "").strip() for row in env_chainage]
    if len(set(env_ids)) != len(env_ids) or any(not value for value in env_ids):
        raise ValueError("Environmental river-chainage IDs are missing or duplicated")
    site_ids = [str(row.get("site_no") or "").strip() for row in site_chainage]
    if len(set(site_ids)) != len(site_ids) or any(not value for value in site_ids):
        raise ValueError("Topographic Site_No chainage records are missing or duplicated")

    def numeric_bounds(domains: list[dict[str, Any]], field_name: str) -> tuple[float, float]:
        if not domains:
            raise ValueError(f"Missing FGDC numeric domain for {field_name}")
        try:
            lower = float(domains[0]["minimum"])
            upper = float(domains[0]["maximum"])
        except (KeyError, TypeError, ValueError):
            raise ValueError(f"Malformed FGDC numeric domain for {field_name}") from None
        if not math.isfinite(lower) or not math.isfinite(upper) or lower > upper:
            raise ValueError(f"Invalid FGDC numeric range for {field_name}: {lower!r}..{upper!r}")
        return lower, upper

    env_lower, env_upper = numeric_bounds(tenth_numeric_domains, "TENTH_MILE")
    km_lower, km_upper = numeric_bounds(km_domains, "KM")
    try:
        km_resolution_km = float(km_domains[0].get("resolution"))
    except (TypeError, ValueError):
        raise ValueError("KM source resolution is missing or non-numeric in FGDC metadata") from None
    if not math.isfinite(km_resolution_km) or km_resolution_km <= 0:
        raise ValueError(f"Invalid KM source resolution: {km_resolution_km!r}")
    km_resolution_miles = km_resolution_km / KM_PER_MILE

    environmental_reference_sites = []
    for row in env_chainage:
        try:
            chainage = float(row["river_mile_from_lees_ferry"])
        except (KeyError, TypeError, ValueError):
            raise ValueError(f"Malformed TENTH_MILE chainage row: {row!r}") from None
        if not math.isfinite(chainage) or chainage < env_lower or chainage > env_upper:
            raise ValueError(f"TENTH_MILE value outside FGDC domain: {chainage!r}")
        name = str(row.get("dunefield") or "").strip()
        if not name:
            raise ValueError(f"Missing Dunefield name for environmental ID {row.get('dunefield_id')!r}")
        environmental_reference_sites.append({
            "dunefield_id": str(row["dunefield_id"]).strip(),
            "dunefield": name,
            "river_mile_from_lees_ferry": chainage,
        })

    normalized_sites = []
    for row in site_chainage:
        try:
            site_no = int(row["site_no"])
            km_from_dam = float(row["km_from_glen_canyon_dam"])
        except (KeyError, TypeError, ValueError):
            raise ValueError(f"Malformed topographic site-chainage record: {row!r}") from None
        if not math.isfinite(km_from_dam) or km_from_dam < km_lower or km_from_dam > km_upper:
            raise ValueError(f"KM chainage outside FGDC domain for Site_No {site_no}: {km_from_dam!r}")

        # USGS standard river-mile coordinates place Glen Canyon Dam at RM -15.85
        # when Lees Ferry is RM 0. KM is distance downstream from the dam.
        normalized_rm = km_from_dam / KM_PER_MILE - GLEN_CANYON_DAM_LEES_FERRY_RM_OFFSET_MILES
        ranked_references = sorted(
            environmental_reference_sites,
            key=lambda candidate: (
                abs(normalized_rm - candidate["river_mile_from_lees_ferry"]),
                candidate["dunefield_id"],
            ),
        )
        if len(ranked_references) < 2:
            raise ValueError("At least two environmental chainage references are required for ambiguity analysis")
        nearest = ranked_references[0]
        second_nearest = ranked_references[1]
        nearest_difference = abs(normalized_rm - nearest["river_mile_from_lees_ferry"])
        second_difference = abs(normalized_rm - second_nearest["river_mile_from_lees_ferry"])
        normalized_sites.append({
            "site_no": site_no,
            "km_from_glen_canyon_dam": km_from_dam,
            "normalized_river_mile_from_lees_ferry": normalized_rm,
            "nearest_environmental_reference_by_chainage_only": nearest,
            "absolute_chainage_difference_miles": nearest_difference,
            "second_nearest_environmental_reference_by_chainage_only": second_nearest,
            "second_nearest_absolute_chainage_difference_miles": second_difference,
            "nearest_candidate_margin_miles": second_difference - nearest_difference,
            "nearest_candidate_margin_at_or_below_one_km_source_resolution": (
                second_difference - nearest_difference
            ) <= km_resolution_miles,
        })

    # A nearest reference reused by multiple topographic records is not a one-to-one match.
    sites_by_nearest_reference: dict[str, list[int]] = {}
    reference_by_id: dict[str, dict[str, Any]] = {}
    for row in normalized_sites:
        nearest = row["nearest_environmental_reference_by_chainage_only"]
        reference_id = nearest["dunefield_id"]
        sites_by_nearest_reference.setdefault(reference_id, []).append(row["site_no"])
        reference_by_id[reference_id] = nearest

    reused_nearest_references = []
    for reference_id, assigned_sites in sorted(sites_by_nearest_reference.items()):
        assigned_sites.sort()
        if len(assigned_sites) > 1:
            reused_nearest_references.append({
                "dunefield_id": reference_id,
                "dunefield": reference_by_id[reference_id]["dunefield"],
                "topographic_site_nos": assigned_sites,
                "topographic_site_count": len(assigned_sites),
            })

    for row in normalized_sites:
        reference_id = row["nearest_environmental_reference_by_chainage_only"]["dunefield_id"]
        row["nearest_reference_topographic_site_count"] = len(sites_by_nearest_reference[reference_id])
        row["nearest_reference_reused"] = len(sites_by_nearest_reference[reference_id]) > 1

    # Repeated KM values can arise from the source field's 0.1-km resolution;
    # preserve them as a warning rather than treating equal chainage as site identity.
    sites_by_km: dict[float, list[int]] = {}
    for row in normalized_sites:
        sites_by_km.setdefault(row["km_from_glen_canyon_dam"], []).append(row["site_no"])
    duplicate_site_chainages = [
        {"km_from_glen_canyon_dam": km, "site_nos": sorted(site_nos)}
        for km, site_nos in sorted(sites_by_km.items())
        if len(site_nos) > 1
    ]

    differences = [row["absolute_chainage_difference_miles"] for row in normalized_sites]
    candidate_margins = [row["nearest_candidate_margin_miles"] for row in normalized_sites]
    normalized_sites.sort(key=lambda row: row["site_no"])

    def range_summary(values: list[float]) -> dict[str, Any]:
        return {
            "minimum_miles": min(values) if values else None,
            "median_miles": statistics.median(values) if values else None,
            "maximum_miles": max(values) if values else None,
        }

    return {
        "status": "origin_offset_source_verified_normalized_chainage_available_site_identity_unvalidated",
        "direct_raw_numeric_join_permitted": False,
        "normalized_chainage_comparison_permitted": True,
        "site_identity_crosswalk_created": False,
        "confirmed_site_matches_created": 0,
        "environmental_dataset_field": {
            "name": "TENTH_MILE",
            "definition": tenth_definition,
            "units": tenth_units,
            "numeric_domains": tenth_numeric_domains,
            "reference_origin": "GCMRC river-mile zero at the USGS Colorado River at Lees Ferry, Arizona gage 09380000",
        },
        "topographic_dataset_field": {
            "name": "KM",
            "definition": km_definition,
            "units": km_units,
            "numeric_domains": km_domains,
            "reference_origin": "Glen Canyon Dam, measured downstream along the Colorado River",
        },
        "published_table1_chainage_comparison": (
            tabular_qa.get("river_km_published_table1_crosscheck")
        ),
        "reference_conversion": {
            "source_title": "Colorado River milage system and ancillary attribute data for connecting to hydrodynamic model output in Glen Canyon, AZ",
            "source_doi": COLORADO_RIVER_MILE_SYSTEM_DOI,
            "source_url": COLORADO_RIVER_MILE_SYSTEM_URL,
            "lees_ferry_river_mile": 0.0,
            "glen_canyon_dam_river_mile": -GLEN_CANYON_DAM_LEES_FERRY_RM_OFFSET_MILES,
            "glen_canyon_dam_to_lees_ferry_along_channel_miles": GLEN_CANYON_DAM_LEES_FERRY_RM_OFFSET_MILES,
            "km_per_mile": KM_PER_MILE,
            "formula": "Lees_Ferry_RM = KM_from_Glen_Canyon_Dam / 1.609344 - 15.85",
            "evidence": "USGS 2024 release documents the standard Colorado River mileage system from Lees Ferry RM 0 to Glen Canyon Dam RM -15.85. The topographic source defines KM as downstream distance from Glen Canyon Dam.",
            "topographic_km_source_resolution_km": km_resolution_km,
            "topographic_km_source_resolution_miles": km_resolution_miles,
            "environmental_tenth_mile_source_resolution": tenth_numeric_domains[0].get("resolution"),
            "precision_note": "The topographic FGDC metadata records KM resolution as 0.1 km (converted to miles for the threshold diagnostic); no TENTH_MILE attrmres is supplied in the environmental FGDC metadata. A nearest-versus-second-nearest margin at or below one converted KM reporting increment is flagged as resolution-scale ambiguity only. This threshold is not a positional-error estimate, accuracy bound, or confidence interval.",
        },
        "normalized_chainage_proximity_diagnostic": {
            "status": "computed_nearest_and_second_nearest_chainage_context_only_not_site_matches",
            "environmental_reference_site_count": len(environmental_reference_sites),
            "topographic_site_count": len(normalized_sites),
            "nearest_chainage_difference_miles": range_summary(differences),
            "nearest_candidate_margin_miles": range_summary(candidate_margins),
            "topographic_km_source_resolution_miles": km_resolution_miles,
            "sites_with_margin_at_or_below_one_km_source_resolution_count": sum(
                row["nearest_candidate_margin_at_or_below_one_km_source_resolution"]
                for row in normalized_sites
            ),
            "site_nos_with_margin_at_or_below_one_km_source_resolution": [
                row["site_no"]
                for row in normalized_sites
                if row["nearest_candidate_margin_at_or_below_one_km_source_resolution"]
            ],
            "unique_nearest_environmental_reference_count": len(sites_by_nearest_reference),
            "reused_nearest_environmental_reference_count": len(reused_nearest_references),
            "topographic_sites_assigned_to_reused_reference_count": sum(
                len(row["topographic_site_nos"]) for row in reused_nearest_references
            ),
            "reused_nearest_references": reused_nearest_references,
            "duplicate_topographic_chainage_groups": duplicate_site_chainages,
            "topographic_sites": normalized_sites,
            "interpretation_limit": "One-dimensional chainage proximity, second-nearest margins and reference-reuse counts are screening diagnostics only. They do not establish that two records describe the same physical dunefield, prove polygon overlap, quantify positional uncertainty or validate field-study footprints. Do not join DunefieldI to Site_No without independent spatial/footprint confirmation.",
        },
        "required_before_site_crosswalk": [
            "Confirm source-centerline conventions and measurement support are compatible for both releases.",
            "Obtain or validate georeferenced field-study footprints for the 58-site and 24-site products.",
            "Use polygon/coordinate overlap and source-author review to confirm candidate site correspondences.",
            "Preserve the original source identifiers and all unmatched/ambiguous records.",
        ],
        "interpretation_limit": "Raw TENTH_MILE and KM values have different units and zero points, so direct numeric joins remain invalid. A source-backed affine normalization allows chainage proximity analysis, but nearest/second-nearest proximity and reuse counts do not validate site identity.",
    }


def build_report(discovery: dict[str, Any], output_dir: Path, session: requests.Session | None = None) -> dict[str, Any]:
    if discovery.get("search_policy", {}).get("bounded_search") is not True:
        raise ValueError("ScienceBase discovery input is not marked bounded")
    own_session = session is None
    session = session or make_session()
    total_bytes = 0
    source_reports = []
    try:
        for source in SOURCES:
            item = select_source_item(discovery, source)
            source_dir = output_dir / source["source_id"]
            source_dir.mkdir(parents=True, exist_ok=True)
            files = []
            for filename in source["expected_files"]:
                asset = select_asset(item, filename)
                remaining = MAX_TOTAL_BYTES - total_bytes
                if remaining <= 0:
                    raise ValueError("Total source-data safety cap exhausted")
                raw, download = download_asset(session, asset, min(MAX_FILE_BYTES, remaining))
                total_bytes += len(raw)
                (source_dir / filename).write_bytes(raw)
                files.append({
                    **asset,
                    "download": download,
                    "local_path": (Path(source["source_id"]) / filename).as_posix(),
                    "inspection": inspect_asset(raw, filename),
                })
            excluded = []
            for filename in source.get("deliberately_excluded_large_files", []):
                matches = [row for row in item["files"] if isinstance(row, dict) and row.get("name") == filename]
                if matches:
                    excluded.append({"filename": filename, "declared_size_bytes": matches[0].get("size"), "reason": "Large raster archive excluded from this bounded first intake."})
            source_reports.append({
                "source_id": source["source_id"],
                "item_id": source["item_id"],
                "title": source["expected_title"],
                "doi": source["doi"],
                "official_landing_page": source["official_landing_page"],
                "source_citation": item.get("citation"),
                "source_rights": item.get("rights"),
                "source_spatial_metadata": item.get("spatial"),
                "source_contacts": item.get("contacts", []),
                "data_role": source["role"],
                "files_downloaded": len(files),
                "files": files,
                "excluded_files": excluded,
            })
        environmental_source_report = next(
            row for row in source_reports
            if row["source_id"] == "usgs_grand_canyon_58_sbd_environmental_2026"
        )
        topographic_source_report = next(
            row for row in source_reports
            if row["source_id"] == "usgs_grand_canyon_24_dunefield_change_2026"
        )
        environmental_metadata = next(
            file["inspection"]["environmental_metadata_qa"]
            for file in environmental_source_report["files"]
            if file["filename"] == "Metadata_EnvironmentalAttributesForSBDs.xml"
        )
        tabular_qa = next(
            file["inspection"]["tabular_qa"]
            for file in topographic_source_report["files"]
            if file["filename"] == "Tabular_datasets.zip"
        )
        environmental_table_qa_report = next(
            file["inspection"]["environmental_table_qa"]
            for file in environmental_source_report["files"]
            if file["filename"] == "GC_Dune_Atlas_Environmental_Variables.csv"
        )
        shapefile_qa_report = next(
            file["inspection"]["shapefile_qa"]
            for file in topographic_source_report["files"]
            if file["filename"] == "Shapefile_datasets.zip"
        )
        classification_semantics_audit = build_landcover_classification_semantics_audit(
            tabular_qa,
            shapefile_qa_report,
        )
        crosswalk_gate = build_linear_reference_crosswalk_gate(
            environmental_metadata,
            environmental_table_qa_report,
            tabular_qa,
        )
        return {
            "schema_version": "1.4.0",
            "project": "ANALOG-X",
            "status": "downloaded_for_integrity_review_not_scientifically_validated",
            "linear_reference_crosswalk": crosswalk_gate,
            "landcover_classification_semantics_audit": classification_semantics_audit,
            "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "total_files_downloaded": sum(row["files_downloaded"] for row in source_reports),
            "total_bytes_downloaded": total_bytes,
            "sources": source_reports,
            "governance": {
                "external_usgs_research_data": True,
                "benchmark_labels_created": 0,
                "independent_review_labels_created": 0,
                "analogx_physical_field_observations_created": 0,
                "field_study_footprints_verified": 0,
                "candidate_window_intersections_created": 0,
                "earth_mars_transferability_claims_created": 0,
                "rover_suitability_claims_created": 0,
            },
            "interpretation_limits": [
                "The 58-row table is a published site-level environmental dataset, not a project-created sample or independent Mars analogue label set.",
                "The 2021 land-cover shapefile CRS is verified from its .prj as EPSG:6404 (NAD83(2011) / Arizona Central, metres); 78 of 331 raw features are flagged for ring self-intersections. No geometry repair is persisted, and source-author review is required before polygon-area or candidate-intersection use.",
                "The 58-table DunefieldI identifiers and 24-site table Site_No identifiers are not assumed to share a namespace; no crosswalk is created.",
                "The 449 MB raster archive is intentionally excluded from this first intake.",
                "Source-published ActiveSand/InactiveSand classes are preserved as external reference categories, not converted into ANALOG-X benchmark labels.",
                "The USGS shapefile and tabular definitions differ at the exact 20% vegetation/biocrust boundary; the peer-reviewed mapping method is multi-criterion, and Dune_Inact_Cover is a whole-dunefield inactive-area share rather than polygon-level vegetation cover. Do not recode the source classes without source-author clarification.",
            ],
        }
    finally:
        if own_session:
            session.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--discovery-json", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    discovery = json.loads(args.discovery_json.read_text(encoding="utf-8"))
    report = build_report(discovery, args.output_dir)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "files_downloaded": report["total_files_downloaded"],
        "bytes_downloaded": report["total_bytes_downloaded"],
        "sources": [{"source_id": s["source_id"], "files": s["files_downloaded"]} for s in report["sources"]],
        "benchmark_labels_created": report["governance"]["benchmark_labels_created"],
    }, indent=2))


if __name__ == "__main__":
    main()
