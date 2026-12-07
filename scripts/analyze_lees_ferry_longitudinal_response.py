#!/usr/bin/env python3
"""Analyze all-days Lees Ferry moisture and empirical PI-SWERL observations.

This is a descriptive within-study analysis, not a causal, planetary-transfer,
or ANALOG-X candidate-site validation.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, math, statistics
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable

EXPECTED_SOURCE_SHA256 = "b58b83f28cb0f9d2868d04b992ec5b70e739639657bd9158905e53cf794950f7"
REQUIRED = {"Latitude_NAD83", "Longitude _NAD83", "Day", "Site", "Location_ID", "Volumetric_Water", "PI-SWERL_u*t"}

def finite(raw: Any) -> float | None:
    try:
        value = float(str(raw).strip())
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None

def median(values: Iterable[float]) -> float | None:
    items = sorted(float(v) for v in values)
    if not items: return None
    m = len(items)//2
    return items[m] if len(items)%2 else (items[m-1]+items[m])/2

def quantile(values: Iterable[float], p: float) -> float | None:
    items = sorted(float(v) for v in values)
    if not items: return None
    if not 0 <= p <= 1: raise ValueError("p must be in [0, 1]")
    pos=(len(items)-1)*p; lo=math.floor(pos); hi=math.ceil(pos)
    return items[lo]+(items[hi]-items[lo])*(pos-lo)

def direction(value: float) -> str:
    if value < -1e-12: return "decreasing"
    if value > 1e-12: return "increasing"
    return "flat"

def theil_sen(points: list[dict[str, float]], key: str) -> float:
    slopes=[]
    for i,left in enumerate(points):
        for right in points[i+1:]:
            dx=right["day"]-left["day"]
            if dx: slopes.append((right[key]-left[key])/dx)
    result=median(slopes)
    if result is None: raise ValueError("At least two distinct days are required")
    return result

def slope_summary(values: list[float]) -> dict[str, Any]:
    loo=[median(values[:i]+values[i+1:]) for i in range(len(values))] if len(values)>=3 else []
    loo=[v for v in loo if v is not None]
    return {
        "median_per_location_theil_sen_slope": round(median(values),8) if values else None,
        "q1_per_location_slope": round(quantile(values,.25),8) if values else None,
        "q3_per_location_slope": round(quantile(values,.75),8) if values else None,
        "minimum_per_location_slope": round(min(values),8) if values else None,
        "maximum_per_location_slope": round(max(values),8) if values else None,
        "decreasing_locations": sum(direction(v)=="decreasing" for v in values),
        "increasing_locations": sum(direction(v)=="increasing" for v in values),
        "flat_locations": sum(direction(v)=="flat" for v in values),
        "leave_one_location_out_median_slope_range": (
            {"minimum":round(min(loo),8),"maximum":round(max(loo),8),"fits":len(loo)}
            if loo else None
        ),
    }

def analyze_rows(rows: list[dict[str,str]], source_path: str, source_sha256: str) -> dict[str,Any]:
    groups=defaultdict(lambda: defaultdict(list)); ids=defaultdict(set)
    excluded={"invalid_coordinate":0,"invalid_day":0,"missing_paired_metric":0}
    for row in rows:
        lat,lon=finite(row.get("Latitude_NAD83")),finite(row.get("Longitude _NAD83"))
        if lat is None or lon is None or not -90<=lat<=90 or not -180<=lon<=180:
            excluded["invalid_coordinate"]+=1; continue
        day=finite(row.get("Day"))
        if day is None or not day.is_integer():
            excluded["invalid_day"]+=1; continue
        moisture,threshold=finite(row.get("Volumetric_Water")),finite(row.get("PI-SWERL_u*t"))
        if moisture is None or threshold is None:
            excluded["missing_paired_metric"]+=1; continue
        site=(row.get("Site") or "UNSPECIFIED").strip() or "UNSPECIFIED"
        # Round to source-published coordinate precision; no distance-based join.
        key=(site,round(lat,8),round(lon,8))
        groups[key][int(day)].append((moisture,threshold))
        if (row.get("Location_ID") or "").strip(): ids[key].add(row["Location_ID"].strip())

    locations=[]
    for (site,lat,lon),day_groups in sorted(groups.items()):
        points=[]; counts=[]
        for day,records in sorted(day_groups.items()):
            points.append({"day":float(day),"moisture":median(x[0] for x in records),
                           "threshold":median(x[1] for x in records)})
            counts.append(len(records))
        if len(points)<2: continue
        ms,ts=theil_sen(points,"moisture"),theil_sen(points,"threshold")
        md,td=direction(ms),direction(ts)
        locations.append({
            "site":site,"latitude_nad83":lat,"longitude_nad83":lon,
            "source_location_ids":sorted(ids[(site,lat,lon)]),
            "day_indices":[int(p["day"]) for p in points],"paired_day_count":len(points),
            "paired_row_counts_by_day":counts,
            "daily_paired_medians":[
                {"day_index":int(p["day"]),"volumetric_water_raw":round(p["moisture"],8),
                 "empirical_pi_swerl_u_star_t_raw":round(p["threshold"],8),
                 "paired_source_rows":counts[i]} for i,p in enumerate(points)
            ],
            "theil_sen_moisture_slope_per_day":round(ms,8),
            "theil_sen_empirical_threshold_slope_per_day":round(ts,8),
            "moisture_trend":md,"empirical_threshold_trend":td,
            "trend_direction_concordant":md==td,
            "endpoint_delta_moisture_raw":round(points[-1]["moisture"]-points[0]["moisture"],8),
            "endpoint_delta_empirical_threshold_raw":round(points[-1]["threshold"]-points[0]["threshold"],8),
        })

    sites={}
    for site in sorted({x["site"] for x in locations}):
        chosen=[x for x in locations if x["site"]==site]
        ms=[x["theil_sen_moisture_slope_per_day"] for x in chosen]
        ts=[x["theil_sen_empirical_threshold_slope_per_day"] for x in chosen]
        sites[site]={
            "eligible_coordinate_locations":len(chosen),
            "paired_day_count_by_location":[x["paired_day_count"] for x in chosen],
            "moisture":slope_summary(ms),"empirical_threshold":slope_summary(ts),
            "locations_with_concordant_trend_directions":sum(x["trend_direction_concordant"] for x in chosen),
        }

    return {
        "schema_version":"1.0.0","project":"ANALOG-X",
        "status":"exploratory_within_setting_repeated_measurement_trend_diagnostic",
        "source":{
            "publisher":"U.S. Geological Survey",
            "dataset":"Threshold friction velocities for aeolian transport of river-sourced sand, with related moisture content, grain size, topographic, and wind data from Lees Ferry, Arizona",
            "publication_doi":"10.1029/2022JF006816","data_release_doi":"10.5066/P91WBUYO",
            "license":"CC0 1.0 Universal","source_csv":source_path,
            "source_file_sha256":source_sha256,"source_record_count":len(rows),
            "study_period":"2021-03-15 to 2021-03-20",
        },
        "method":{
            "analysis_unit":"Published coordinate location nested within the source Site setting",
            "coordinate_pairing":"Site + NAD83 latitude/longitude rounded to 8 decimals; no spatial buffer, relocation or cross-setting pooling.",
            "within_day_aggregation":"Median of rows with both Volumetric_Water and PI-SWERL_u*t at each Site, coordinate pair and source Day index.",
            "trend_estimator":"Per-location Theil-Sen slope: median of all pairwise slopes between daily paired medians, using the source Day index as time.",
            "units":{"moisture":"source percent-by-volume per study-day index","empirical_threshold":"m s-1 per study-day index"},
            "theoretical_threshold_columns_excluded":["Fecan_u*td","Bagnold_u*t","FecanBagnold_u*tw","ShaoLu_u*t","FecanShaoLu_u*tw"],
            "site_aggregation":"Compute one slope per coordinate location, then summarize slopes within each source Site setting.",
            "sensitivity":"Leave-one-coordinate-location-out range of the median site-level slope; a sensitivity diagnostic, not a confidence interval or inferential test.",
        },
        "quality_accounting":{
            "input_rows":len(rows),"excluded_rows":excluded,
            "eligible_coordinate_locations_with_two_or_more_paired_days":len(locations),
            "settings_kept_separate":sorted(sites),
        },
        "sites":sites,"location_trends":locations,
        "interpretation_limits":[
            "One five-day low-steady-flow Lees Ferry campaign; four Dunefield and eight Sandbar locations are purposively sampled and spatially clustered.",
            "Theil-Sen slopes summarize within-location temporal co-variation; they do not establish a causal moisture effect on threshold or a transferable physical law.",
            "Source Day index and instrument-derived PI-SWERL threshold are campaign-specific; no conversion to natural-wind transport rates or Mars thresholds is attempted.",
            "This external USGS study is not an ANALOG-X candidate-site field observation, independent planetary label, or Earth-to-Moon/Mars validation.",
            "Leave-one-location-out ranges measure sensitivity to individual coordinate locations and are not confidence intervals.",
        ],
    }

def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--expected-sha256",default=EXPECTED_SOURCE_SHA256)
    args=parser.parse_args()
    raw=args.input.read_bytes(); digest=hashlib.sha256(raw).hexdigest()
    if args.expected_sha256 and digest!=args.expected_sha256:
        raise SystemExit(f"Source SHA-256 mismatch: expected {args.expected_sha256}, got {digest}")
    with args.input.open("r",encoding="utf-8-sig",newline="") as stream:
        reader=csv.DictReader(stream)
        missing=sorted(REQUIRED-set(reader.fieldnames or []))
        if missing: raise SystemExit(f"Source CSV missing columns: {missing}")
        rows=list(reader)
    report=analyze_rows(rows,args.input.as_posix(),digest)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps({
        "status":report["status"],"source_rows":report["source"]["source_record_count"],
        "eligible_locations":report["quality_accounting"]["eligible_coordinate_locations_with_two_or_more_paired_days"],
        "sites":{k:{"locations":v["eligible_coordinate_locations"],
          "median_moisture_slope":v["moisture"]["median_per_location_theil_sen_slope"],
          "median_empirical_threshold_slope":v["empirical_threshold"]["median_per_location_theil_sen_slope"]}
          for k,v in report["sites"].items()}
    },indent=2))

if __name__=="__main__":
    main()
