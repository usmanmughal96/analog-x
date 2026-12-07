#!/usr/bin/env python3
"""Summarize selected USGS aeolian field datasets without planetary over-interpretation."""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

FILES = {
    "paad": ("usgs_paad_2023", "Planetary Aeolian Analog Database_core attributes.csv"),
    "flux": ("usgs_colorado_plateau_aeolian_flux_2023", "Flux_Data.csv"),
    "plots": ("usgs_colorado_plateau_aeolian_flux_2023", "Plots_Data.csv"),
    "threshold": ("usgs_lees_ferry_aeolian_threshold_velocity_2022", "AeolianThresholdFrictionVelocity_Related_Data.csv"),
    "moisture": ("usgs_lees_ferry_aeolian_threshold_velocity_2022", "Moisture_Transect_Data.csv"),
    "wind": ("usgs_lees_ferry_aeolian_threshold_velocity_2022", "Wind_Data.csv"),
    "dsm": ("usgs_lees_ferry_dune_topographic_change_2024", "DSM_ChangeSummary.csv"),
    "tls": ("usgs_lees_ferry_dune_topographic_change_2024", "TLS_ChangeSummary.csv"),
    "dictionary": ("usgs_las_vegas_paleowetland_aeolian_2021", "0_Data_Dictionary_tusk_dust.csv"),
    "wetland": ("usgs_las_vegas_paleowetland_aeolian_2021", "1_wetland_sample_info.csv"),
    "alluvial": ("usgs_las_vegas_paleowetland_aeolian_2021", "2_alluvial_sample_info.csv"),
    "dust_traps": ("usgs_las_vegas_paleowetland_aeolian_2021", "3_dust_trap_info.csv"),
    "particle": ("usgs_las_vegas_paleowetland_aeolian_2021", "4_particle_size_summary.csv"),
    "particle_detail": ("usgs_las_vegas_paleowetland_aeolian_2021", "5_particle_size_detail.csv"),
    "mineral_wetland": ("usgs_las_vegas_paleowetland_aeolian_2021", "6_mineralogy_wetland_samples.csv"),
    "mineral_alluvial": ("usgs_las_vegas_paleowetland_aeolian_2021", "7_mineralogy_alluvial_samples.csv"),
    "magnetic": ("usgs_las_vegas_paleowetland_aeolian_2021", "8_magnetic_susceptibilty.csv"),
    "geochemistry": ("usgs_las_vegas_paleowetland_aeolian_2021", "9_geochemistry.csv"),
}
REQUIRED = {
    "paad": ("Country", "Field_Site", "Center_Latitude", "Center_Longitude"),
    "flux": ("PlotID", "Start_Seas_Date", "Coll_Seas_Date", "Flux_100cm"),
    "plots": ("PlotID", "UTM_Northing", "UTM_Easting"),
    "threshold": ("Location_ID", "Latitude_NAD83", "Longitude _NAD83", "Date", "Site", "PI-SWERL_u*t"),
    "moisture": ("Date", "Volumetric_Water", "Distance_from_shore"),
    "wind": ("RunTime", "Wind_Speed"),
    "dsm": ("Int_Lab", "Class"),
    "tls": ("Surv_Int", "Class"),
    "dictionary": ("Table Name", "Parameter", "Definition"),
    "wetland": ("Sample_no", "UTM_Zone", "Easting", "Northing"),
    "alluvial": ("Sample_no", "UTM_Zone", "Easting", "Northing"),
    "dust_traps": ("Dust_Trap_no", "Area"),
    "particle": ("Sample_no", "Sample_Type", "Sand_percent", "Silt_percent", "Clay_percent"),
    "particle_detail": ("Sample_no",),
    "mineral_wetland": ("Sample_no", "Quartz_percent", "Calcite_percent"),
    "mineral_alluvial": ("Sample_no", "Size_fraction", "Quartz_percent"),
    "magnetic": ("Sample_no", "MSlf_meters_cubed_per_kilogram"),
    "geochemistry": ("Sample_no", "Sample_Type"),
}


def read_table(
    root: Path,
    key: str,
    row_accounting: dict[str, dict[str, int]] | None = None,
) -> list[dict[str, str]]:
    folder, filename = FILES[key]
    path = root / folder / filename
    if not path.is_file():
        raise FileNotFoundError(f"Required source CSV is missing: {path}")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        headers = reader.fieldnames or []
        missing = sorted(set(REQUIRED[key]) - set(headers))
        if missing:
            raise ValueError(f"{key} CSV is missing required columns: {missing}")
        rows: list[dict[str, str]] = []
        empty_rows_excluded = 0
        for row in reader:
            # Some USGS source CSVs contain intentionally empty separator rows.
            # They must not inflate record counts or numeric summaries.
            has_data = any((row.get(header) or "").strip() for header in headers if header)
            if has_data:
                rows.append(row)
            else:
                empty_rows_excluded += 1
    if not rows:
        raise ValueError(f"{key} CSV contains no data rows")
    if row_accounting is not None:
        row_accounting[key] = {
            "records_retained": len(rows),
            "empty_rows_excluded": empty_rows_excluded,
        }
    return rows


def sample_ids(rows: list[dict[str, str]]) -> set[str]:
    return {(r.get("Sample_no") or "").strip() for r in rows if (r.get("Sample_no") or "").strip()}


def numeric_summary(rows: list[dict[str, str]], column: str) -> dict[str, Any]:
    values, missing, non_numeric = [], 0, 0
    for row in rows:
        raw = (row.get(column) or "").strip()
        if not raw:
            missing += 1
            continue
        try:
            value = float(raw)
        except ValueError:
            non_numeric += 1
            continue
        if not math.isfinite(value):
            non_numeric += 1
        else:
            values.append(value)
    return {
        "source_column": column,
        "numeric_count": len(values),
        "missing_count": missing,
        "non_numeric_or_censored_count": non_numeric,
        "minimum": round(min(values), 8) if values else None,
        "median": round(statistics.median(values), 8) if values else None,
        "mean": round(statistics.mean(values), 8) if values else None,
        "maximum": round(max(values), 8) if values else None,
        "unit_interpretation": "not inferred; retain source metadata and original column definition",
    }


def valid_wgs84(lat: Any, lon: Any) -> bool:
    try:
        lat_value, lon_value = float(lat), float(lon)
        return math.isfinite(lat_value) and math.isfinite(lon_value) and -90 <= lat_value <= 90 and -180 <= lon_value <= 180
    except (TypeError, ValueError):
        return False


def texture_summary(rows: list[dict[str, str]]) -> dict[str, Any]:
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        groups[(row.get("Sample_Type") or "UNSPECIFIED").strip()].append(row)
    result = {}
    for label, group in sorted(groups.items()):
        metrics = {}
        for column in ("Sand_percent", "Silt_percent", "Clay_percent"):
            vals = []
            for row in group:
                try:
                    value = float(row[column])
                    if math.isfinite(value):
                        vals.append(value)
                except (ValueError, TypeError):
                    pass
            metrics[column] = {
                "mean_percent": round(statistics.mean(vals), 3) if vals else None,
                "median_percent": round(statistics.median(vals), 3) if vals else None,
                "n": len(vals),
            }
        valid_sums = []
        for row in group:
            try:
                valid_sums.append(sum(float(row[c]) for c in ("Sand_percent", "Silt_percent", "Clay_percent")))
            except (ValueError, TypeError):
                pass
        result[label] = {
            "record_count": len(group),
            "texture_percentages": metrics,
            "rows_texture_sum_within_1_percent_of_100": sum(abs(v - 100) <= 1 for v in valid_sums),
            "rows_with_three_numeric_texture_fractions": len(valid_sums),
        }
    return result


def mineralogy_summary(rows: list[dict[str, str]], group_column: str | None = None) -> dict[str, Any]:
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        label = (row.get(group_column) or "UNSPECIFIED").strip() if group_column else "all_records"
        groups[label].append(row)
    result = {}
    for label, group in sorted(groups.items()):
        metrics = {}
        for column in ("Quartz_percent", "Calcite_percent", "Dolomite_percent", "Plagioclase_percent", "K-Feldspar_percent", "Mica_percent", "Amphibole_percent", "Gypsum_percent", "Montmorillonite_percent"):
            if column not in group[0]:
                continue
            vals = []
            missing = non_numeric = 0
            for row in group:
                raw = (row.get(column) or "").strip()
                if not raw:
                    missing += 1
                    continue
                try:
                    value = float(raw)
                except ValueError:
                    non_numeric += 1
                    continue
                if math.isfinite(value):
                    vals.append(value)
                else:
                    non_numeric += 1
            metrics[column] = {
                "mean_percent": round(statistics.mean(vals), 3) if vals else None,
                "median_percent": round(statistics.median(vals), 3) if vals else None,
                "n": len(vals),
                "missing": missing,
                "non_numeric": non_numeric,
            }
        result[label] = {"record_count": len(group), "mineral_percentages": metrics}
    return result


def particle_detail_qa(rows: list[dict[str, str]]) -> dict[str, Any]:
    totals = []
    for row in rows:
        values = []
        for column, raw in row.items():
            if column == "Sample_no" or not (raw or "").strip():
                continue
            try:
                value = float(raw)
            except ValueError:
                continue
            if math.isfinite(value):
                values.append(value)
        if values:
            totals.append(sum(values))
    return {
        "record_count": len(rows),
        "size_bin_count": max(0, len(rows[0]) - 1) if rows else 0,
        "rows_with_numeric_bins": len(totals),
        "row_percentage_total_minimum": round(min(totals), 3) if totals else None,
        "row_percentage_total_median": round(statistics.median(totals), 3) if totals else None,
        "row_percentage_total_maximum": round(max(totals), 3) if totals else None,
        "rows_total_within_1_percent_of_100": sum(abs(value - 100) <= 1 for value in totals),
        "interpretation": "Each bin is a source percentage by particle-size interval; no bin remapping or grain-size conversion is performed.",
    }


def crosswalk(tables: dict[str, list[dict[str, str]]]) -> dict[str, Any]:
    wet = sample_ids(tables["wetland"])
    alluvial = sample_ids(tables["alluvial"])
    result = {}
    for key in ("particle", "mineral_wetland", "mineral_alluvial", "magnetic", "geochemistry"):
        ids = sample_ids(tables[key])
        result[key] = {
            "unique_sample_ids": len(ids),
            "matches_wetland_sample_info": len(ids & wet),
            "matches_alluvial_sample_info": len(ids & alluvial),
            "unmatched_sample_ids": sorted(ids - wet - alluvial),
        }
    return result


def _finite_number(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _average_ranks(values: list[float]) -> list[float]:
    """Return one-based average ranks, preserving ties."""
    ordered = sorted(enumerate(values), key=lambda item: (item[1], item[0]))
    ranks = [0.0] * len(values)
    start = 0
    while start < len(ordered):
        end = start + 1
        while end < len(ordered) and ordered[end][1] == ordered[start][1]:
            end += 1
        average_rank = ((start + 1) + end) / 2.0
        for position in range(start, end):
            ranks[ordered[position][0]] = average_rank
        start = end
    return ranks


def _spearman_rank_correlation(first: list[float], second: list[float]) -> float | None:
    """Descriptive Spearman rho; no inferential p-value is computed."""
    if len(first) != len(second) or len(first) < 3:
        return None
    x = _average_ranks(first)
    y = _average_ranks(second)
    mean_x = statistics.mean(x)
    mean_y = statistics.mean(y)
    numerator = sum((a - mean_x) * (b - mean_y) for a, b in zip(x, y))
    denominator_x = sum((a - mean_x) ** 2 for a in x)
    denominator_y = sum((b - mean_y) ** 2 for b in y)
    denominator = math.sqrt(denominator_x * denominator_y)
    if denominator == 0:
        return None
    return round(numerator / denominator, 4)


def _endpoint_delta_association(moisture_deltas: list[float], threshold_deltas: list[float]) -> dict[str, Any]:
    """Describe rank association and its leave-one-location-out sensitivity."""
    rho = _spearman_rank_correlation(moisture_deltas, threshold_deltas)
    leave_one_out = [
        _spearman_rank_correlation(
            moisture_deltas[:index] + moisture_deltas[index + 1:],
            threshold_deltas[:index] + threshold_deltas[index + 1:],
        )
        for index in range(len(moisture_deltas))
    ]
    valid_loo = [value for value in leave_one_out if value is not None]
    return {
        "n_coordinate_locations": len(moisture_deltas),
        "spearman_rho_moisture_vs_empirical_threshold_endpoint_delta": rho,
        "leave_one_location_out_rho_min": round(min(valid_loo), 4) if valid_loo else None,
        "leave_one_location_out_rho_max": round(max(valid_loo), 4) if valid_loo else None,
        "leave_one_location_out_valid_fits": len(valid_loo),
        "inferential_p_value": None,
        "method": "Descriptive Spearman rank correlation between paired coordinate-location endpoint deltas within one source Site category; leave-one-location-out range is a sensitivity diagnostic.",
        "interpretation_limit": "Small, purposively located field samples may be spatially dependent and are not a randomized sample. No p-value, causal estimate, transferable threshold model or planetary validation is produced.",
    }


def paired_drying_response(rows: list[dict[str, str]]) -> dict[str, Any]:
    """Compare repeated Lees Ferry observations at identical NAD83 coordinates.

    Location_ID suffixes vary between survey days for some dune-field rows, so
    the pairing key is Site + published coordinate pair, not Location_ID.
    Within-day replicate rows are reduced to medians before endpoint differences
    are computed. Only rows with both moisture and empirical PI-SWERL threshold
    values contribute to a paired day.
    """
    grouped: dict[tuple[str, float, float], dict[int, list[tuple[float, float, str]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    excluded_invalid_coordinate = 0
    excluded_invalid_day = 0
    excluded_missing_pair_metric = 0

    for row in rows:
        lat = _finite_number(row.get("Latitude_NAD83"))
        lon = _finite_number(row.get("Longitude _NAD83"))
        if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180):
            excluded_invalid_coordinate += 1
            continue
        day_value = _finite_number(row.get("Day"))
        if day_value is None or not day_value.is_integer():
            excluded_invalid_day += 1
            continue
        moisture = _finite_number(row.get("Volumetric_Water"))
        threshold = _finite_number(row.get("PI-SWERL_u*t"))
        if moisture is None or threshold is None:
            excluded_missing_pair_metric += 1
            continue
        site = (row.get("Site") or "UNSPECIFIED").strip() or "UNSPECIFIED"
        # Source coordinates are published to eight decimal places. Rounding
        # only canonicalises floating-point representations; it is not a spatial
        # buffer, relocation or coordinate transformation.
        key = (site, round(lat, 8), round(lon, 8))
        grouped[key][int(day_value)].append(
            (moisture, threshold, (row.get("Location_ID") or "").strip())
        )

    location_results: list[dict[str, Any]] = []
    daily_by_site: dict[str, dict[int, list[dict[str, float]]]] = defaultdict(lambda: defaultdict(list))
    coordinate_locations_by_site: dict[str, set[tuple[float, float]]] = defaultdict(set)
    locations_with_multiple_days = 0
    for (site, lat, lon), day_records in sorted(grouped.items()):
        daily_values: dict[int, tuple[float, float]] = {}
        source_ids: set[str] = set()
        for day, records in sorted(day_records.items()):
            daily_values[day] = (
                statistics.median(record[0] for record in records),
                statistics.median(record[1] for record in records),
            )
            source_ids.update(record[2] for record in records if record[2])

        coordinate_locations_by_site[site].add((lat, lon))
        for day, (moisture, threshold) in daily_values.items():
            daily_by_site[site][day].append({"moisture": moisture, "threshold": threshold})

        days = sorted(daily_values)
        if len(days) < 2:
            continue
        locations_with_multiple_days += 1
        first_day, last_day = days[0], days[-1]
        first_moisture, first_threshold = daily_values[first_day]
        last_moisture, last_threshold = daily_values[last_day]
        delta_moisture = last_moisture - first_moisture
        delta_threshold = last_threshold - first_threshold
        location_results.append({
            "site": site,
            "latitude_nad83": lat,
            "longitude_nad83": lon,
            "source_location_ids": sorted(source_ids),
            "first_day_index": first_day,
            "last_day_index": last_day,
            "first_day_median_volumetric_water_raw": round(first_moisture, 8),
            "last_day_median_volumetric_water_raw": round(last_moisture, 8),
            "delta_volumetric_water_raw": round(delta_moisture, 8),
            "first_day_median_empirical_pi_swerl_u_star_t_raw": round(first_threshold, 8),
            "last_day_median_empirical_pi_swerl_u_star_t_raw": round(last_threshold, 8),
            "delta_empirical_pi_swerl_u_star_t_raw": round(delta_threshold, 8),
            "volumetric_water_decreased": delta_moisture < 0,
            "empirical_pi_swerl_threshold_decreased": delta_threshold < 0,
            "both_decreased": delta_moisture < 0 and delta_threshold < 0,
            "both_increased": delta_moisture > 0 and delta_threshold > 0,
        })

    summary_by_site: dict[str, Any] = {}
    sites = sorted({site for site, _, _ in grouped})
    for site in sites:
        location_group = [item for item in location_results if item["site"] == site]
        moisture_deltas = [item["delta_volumetric_water_raw"] for item in location_group]
        threshold_deltas = [item["delta_empirical_pi_swerl_u_star_t_raw"] for item in location_group]
        daily_series = []
        for day, location_values in sorted(daily_by_site[site].items()):
            daily_series.append({
                "day_index": day,
                "coordinate_locations_with_paired_measurements": len(location_values),
                "median_volumetric_water_raw_across_location_medians": round(
                    statistics.median(item["moisture"] for item in location_values), 8
                ),
                "median_empirical_pi_swerl_u_star_t_raw_across_location_medians": round(
                    statistics.median(item["threshold"] for item in location_values), 8
                ),
            })
        summary_by_site[site] = {
            "coordinate_locations_with_any_paired_day": len(coordinate_locations_by_site[site]),
            "eligible_paired_locations": len(location_group),
            "locations_with_volumetric_water_decreased": sum(
                item["volumetric_water_decreased"] for item in location_group
            ),
            "locations_with_empirical_pi_swerl_threshold_decreased": sum(
                item["empirical_pi_swerl_threshold_decreased"] for item in location_group
            ),
            "locations_with_both_decreased": sum(item["both_decreased"] for item in location_group),
            "locations_with_both_increased": sum(item["both_increased"] for item in location_group),
            "median_endpoint_delta_volumetric_water_raw": round(
                statistics.median(moisture_deltas), 8
            ) if moisture_deltas else None,
            "median_endpoint_delta_empirical_pi_swerl_u_star_t_raw": round(
                statistics.median(threshold_deltas), 8
            ) if threshold_deltas else None,
            "within_setting_endpoint_delta_association": _endpoint_delta_association(
                moisture_deltas, threshold_deltas
            ),
            "daily_series": daily_series,
        }

    return {
        "status": "computed_exploratory_paired_location_diagnostic",
        "pairing_unit": "same Site and published NAD83 latitude/longitude pair",
        "pairing_note": (
            "Location_ID is retained as source metadata but is not the pairing key: "
            "some dune-field IDs carry survey-day suffixes even when coordinates are identical."
        ),
        "endpoint_method": (
            "Within each coordinate location and Day index, take the median of rows "
            "with both Volumetric_Water and PI-SWERL_u*t; compare the earliest and "
            "latest days with complete paired values."
        ),
        "empirical_measurement_column": "PI-SWERL_u*t",
        "theoretical_estimate_columns_excluded": [
            "Fecan_u*td",
            "Bagnold_u*t",
            "FecanBagnold_u*tw",
            "ShaoLu_u*t",
            "FecanShaoLu_u*tw",
        ],
        "units": "Source-native values only; no unit conversion or unit inference is performed.",
        "input_rows": len(rows),
        "rows_excluded_invalid_coordinate": excluded_invalid_coordinate,
        "rows_excluded_invalid_day": excluded_invalid_day,
        "rows_excluded_missing_moisture_or_empirical_threshold": excluded_missing_pair_metric,
        "coordinate_locations_with_multiple_complete_days": locations_with_multiple_days,
        "eligible_paired_locations": len(location_results),
        "summary_by_site": summary_by_site,
        "paired_location_details": location_results,
        "interpretation": (
            "A repeated-location descriptive check of the published Lees Ferry dry-down "
            "experiment. Endpoint differences are not independent samples, a causal "
            "effect estimate, a transferable threshold model or an Earth-Mars validation."
        ),
    }


def build_report(input_dir: Path) -> dict[str, Any]:
    csv_row_accounting: dict[str, dict[str, int]] = {}
    tables = {key: read_table(input_dir, key, csv_row_accounting) for key in FILES}
    flux_ids = {r["PlotID"].strip() for r in tables["flux"] if r.get("PlotID", "").strip()}
    plot_ids = {r["PlotID"].strip() for r in tables["plots"] if r.get("PlotID", "").strip()}
    threshold = tables["threshold"]
    sites = Counter((r.get("Site") or "UNSPECIFIED").strip() for r in threshold)
    site_summaries = {}
    for site in sorted(sites):
        group = [row for row in threshold if (row.get("Site") or "UNSPECIFIED").strip() == site]
        site_summaries[site] = {
            "record_count": len(group),
            "raw_column_summaries": {
                column: numeric_summary(group, column)
                for column in ("PI-SWERL_u*t", "Volumetric_Water", "Gravimetric_Water", "D50_Grain_Size", "Sand_Fraction", "Fine_Silt_Clay_Fraction")
                if column in group[0]
            },
        }
    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X",
        "status": "usgs_aeolian_process_reference_descriptives_computed",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "scope": "Descriptive audit of selected CC0 USGS aeolian datasets; no planetary transferability model.",
        "measurement_metadata": {
            "lees_ferry_2021": {
                "study_period": {
                    "start": "2021-03-15T15:00:00",
                    "end": "2021-03-20T09:00:00",
                    "timezone": "Local study time, as described by the publication",
                },
                "study_design": {
                    "context": "Five-day low steady Colorado River flow experiment exposing a sandbar and adjacent aeolian dunefield",
                    "sandbar_area_m2": 18000,
                    "sandbar_measurements": "Eight repeated PI-SWERL locations, measured on Days 1-4",
                    "dunefield_measurements": "Four repeated PI-SWERL locations, measured on Days 0 and 2",
                    "threshold_table_rows": len(threshold),
                    "unique_site_coordinate_locations": len({
                        ((row.get("Site") or "UNSPECIFIED").strip(), round(float(row["Latitude_NAD83"]), 8), round(float(row["Longitude _NAD83"]), 8))
                        for row in threshold
                        if _finite_number(row.get("Latitude_NAD83")) is not None
                        and _finite_number(row.get("Longitude _NAD83")) is not None
                    }),
                },
                "catalog_spatial_extent": {
                    "west_longitude": -111.605023,
                    "south_latitude": 36.85446746,
                    "east_longitude": -111.5971766,
                    "north_latitude": 36.86146798,
                    "extent_type": "USGS Science Data Catalog bounding extent; not a surveyed field polygon",
                    "source_url": "https://data.usgs.gov/datacatalog/data/USGS%3A634d6e85d34e47431c14d371",
                },
                "coordinate_fields": {
                    "latitude_column": "Latitude_NAD83",
                    "longitude_column": "Longitude _NAD83",
                    "crs_interpretation": "Source columns are labelled NAD83; no EPSG code is assigned by this report.",
                    "support": "Repeated PI-SWERL measurement points, not complete sandbar or dune-field coverage.",
                },
                "variables": {
                    "Volumetric_Water": {
                        "definition": "Volumetric water content of the sand surface measured coincident with PI-SWERL using an SM150 sensor; calibrated against laboratory samples using an empirical linear regression.",
                        "unit": "percent by volume",
                        "source_url": "https://doi.org/10.1029/2022JF006816",
                    },
                    "PI-SWERL_u*t": {
                        "definition": "Empirical threshold friction velocity derived from PI-SWERL rotational speed and surface-roughness correction; the threshold was identified when PM10 vertical flux exceeded the pre-rotation background. Optical gate sensors corroborated saltation at the threshold.",
                        "unit": "m s-1",
                        "source_url": "https://doi.org/10.1029/2022JF006816",
                        "interpretation_limit": "Instrument-derived threshold under the campaign's test conditions; not a direct natural-wind transport rate or a Mars threshold.",
                    },
                    "Day": {
                        "definition": "Study day index; Day 0 began at 15:00 on 15 March 2021, with subsequent days indexed from that start.",
                        "unit": "day index",
                        "source_url": "https://doi.org/10.1029/2022JF006816",
                    },
                },
                "source_release_url": "https://doi.org/10.5066/P91WBUYO",
                "publication_url": "https://doi.org/10.1029/2022JF006816",
                "metadata_limit": "Published catalog extent and repeated measurement points do not define a complete surveyed field polygon; no polygon intersection is inferred.",
            },
        },
        "csv_row_accounting": csv_row_accounting,
        "source_release_summary": {
            "paad": {
                "records": len(tables["paad"]),
                "unique_countries": len({r["Country"].strip() for r in tables["paad"]}),
                "valid_center_coordinate_rows": sum(valid_wgs84(r.get("Center_Latitude"), r.get("Center_Longitude")) for r in tables["paad"]),
            },
            "colorado_plateau_flux": {
                "flux_records": len(tables["flux"]),
                "plot_metadata_records": len(tables["plots"]),
                "unique_flux_plot_ids": len(flux_ids),
                "flux_plot_ids_with_metadata": len(flux_ids & plot_ids),
                "flux_plot_ids_without_metadata": sorted(flux_ids - plot_ids),
                "flux_100cm": numeric_summary(tables["flux"], "Flux_100cm"),
                "note": "Flux_100cm is summarized as a raw source column; no unit is inferred or converted.",
            },
            "lees_ferry_process": {
                "threshold_observation_records": len(threshold),
                "site_counts": dict(sorted(sites.items())),
                "site_level_process_summaries": site_summaries,
                "threshold_coordinate_records": sum(valid_wgs84(r.get("Latitude_NAD83"), r.get("Longitude _NAD83")) for r in threshold),
                "threshold_pi_swerl": numeric_summary(threshold, "PI-SWERL_u*t"),
                "paired_location_drying_response": paired_drying_response(threshold),
                "threshold_volumetric_water": numeric_summary(threshold, "Volumetric_Water"),
                "moisture_transect_records": len(tables["moisture"]),
                "moisture_volumetric_water": numeric_summary(tables["moisture"], "Volumetric_Water"),
                "wind_records": len(tables["wind"]),
                "wind_speed": numeric_summary(tables["wind"], "Wind_Speed"),
                "note": "Raw source columns are summarized without unit conversion or conflating theoretical estimates with observed measurements.",
            },
            "lees_ferry_topographic_change": {
                "dsm_interval_records": len(tables["dsm"]),
                "tls_interval_records": len(tables["tls"]),
                "dsm_intervals": sorted({r["Int_Lab"].strip() for r in tables["dsm"] if r.get("Int_Lab", "").strip()}),
                "tls_intervals": sorted({r["Surv_Int"].strip() for r in tables["tls"] if r.get("Surv_Int", "").strip()}),
                "note": "Interval summaries are retained without inferring units from column names.",
            },
            "las_vegas_paleowetland": {
                "data_dictionary_rows": len(tables["dictionary"]),
                "wetland_sample_info_records": len(tables["wetland"]),
                "alluvial_sample_info_records": len(tables["alluvial"]),
                "dust_trap_metadata_records": len(tables["dust_traps"]),
                "particle_size_summary_records": len(tables["particle"]),
                "particle_size_detail_records": len(tables["particle_detail"]),
                "particle_size_detail_qa": particle_detail_qa(tables["particle_detail"]),
                "particle_size_by_sample_type": texture_summary(tables["particle"]),
                "wetland_mineralogy_records": len(tables["mineral_wetland"]),
                "wetland_mineralogy_summary": mineralogy_summary(tables["mineral_wetland"]),
                "alluvial_mineralogy_records": len(tables["mineral_alluvial"]),
                "alluvial_mineralogy_by_size_fraction": mineralogy_summary(tables["mineral_alluvial"], "Size_fraction"),
                "magnetic_susceptibility_records": len(tables["magnetic"]),
                "geochemistry_records": len(tables["geochemistry"]),
                "sample_id_crosswalk": crosswalk(tables),
                "note": "Sample joins use trimmed Sample_no identifiers; mismatches remain explicit. Percentages are summarized only for columns explicitly named as percentages.",
            },
        },
        "governance": {
            "external_usgs_research_data": True,
            "analogx_physical_field_observations_created": 0,
            "independent_review_labels_created": 0,
            "benchmark_labels_created": 0,
            "auc_eligible_labels": 0,
            "candidate_window_intersections_created": 0,
            "rover_suitability_claims_created": 0,
        },
        "interpretation_limits": [
            "These are published terrestrial reference datasets, not measurements collected at ANALOG-X candidate sites.",
            "The releases represent different environments, campaigns, sampling designs and spatial/temporal supports; they are not pooled into one normalized physical model.",
            "Source columns without an explicit verified unit are summarized as raw numeric fields only; no unit conversion is performed.",
            "Lees Ferry theoretical threshold estimates are not conflated with observed field measurements.",
            "PAAD coordinates are representative site centres, not field-study polygons or complete dune-field boundaries.",
            "No result validates an Earth-to-Moon/Mars analogy, candidate ranking, rover route or mission safety envelope.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = build_report(args.input_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "paad_sites": report["source_release_summary"]["paad"]["records"],
        "colorado_flux_records": report["source_release_summary"]["colorado_plateau_flux"]["flux_records"],
        "lees_ferry_threshold_records": report["source_release_summary"]["lees_ferry_process"]["threshold_observation_records"],
        "lvf_wetland_samples": report["source_release_summary"]["las_vegas_paleowetland"]["wetland_sample_info_records"],
        "benchmark_labels_created": report["governance"]["benchmark_labels_created"],
    }, indent=2))


if __name__ == "__main__":
    main()
