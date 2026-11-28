#!/usr/bin/env python3
"""Diagnose NASA PGDA Site04 LOLA 5 m access and verify the published science artifact.

A successful run means either the live PGDA inputs were readable or the already
published 5 m analysis artifact passes structural/data-integrity checks. Live
HTTP access is reported separately and is never implied by fallback success.
"""
from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path
import rasterio
from rasterio.windows import Window

BASE = "https://pgda.gsfc.nasa.gov/data/LOLA_5mpp/Site04/"
FILES = {
    "elevation": "Site04_final_adj_5mpp_surf.tif",
    "counts": "Site04_final_adj_5mpp_ldec.tif",
    "slope": "Site04_final_adj_5mpp_slp.tif",
    "z_uncertainty": "Site04_final_adj_5mpp_toterr.tif",
    "slope_uncertainty": "Site04_final_adj_5mpp_slperr.tif",
}
ENV = {
    "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
    "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif",
    "GDAL_HTTP_MAX_RETRY": "3",
    "GDAL_HTTP_RETRY_DELAY": "2",
    "GDAL_HTTP_TIMEOUT": "60",
    "GDAL_CACHEMAX": 128,
    "GDAL_HTTP_USERAGENT": "ANALOG-X/1.1 NASA LOLA science data diagnostic",
}
ROOT = Path(__file__).resolve().parents[1]
SCIENCE_REPORT = ROOT / "data/moon/shackleton_rim_lola.json"


def verify_published_artifact():
    """Check that the already-generated 5 m report is complete and internally coherent."""
    if not SCIENCE_REPORT.exists():
        return {"status": "missing", "path": str(SCIENCE_REPORT.relative_to(ROOT))}
    try:
        report = json.loads(SCIENCE_REPORT.read_text(encoding="utf-8"))
        expected = {
            "elevation_m_moon_me_de421": 10_240_000,
            "slope_deg_source_lola_product": 10_240_000,
            "elevation_rms_uncertainty_m": 10_240_000,
            "slope_rms_uncertainty_deg": 10_240_000,
        }
        metrics = report.get("terrain_metrics", {})
        checks = {
            name: metrics.get(name, {}).get("count") == count
            for name, count in expected.items()
        }
        coverage = report.get("grid_coverage", {})
        checks["grid_coverage"] = (
            coverage.get("valid_interpolated_terrain_pixels") == 10_240_000
            and coverage.get("total_pixels") == 10_240_000
            and coverage.get("valid_elevation_rms_uncertainty_pixels") == 10_240_000
            and coverage.get("valid_slope_rms_uncertainty_pixels") == 10_240_000
        )
        checks["source_products"] = all(
            key in report.get("source_products", {})
            for key in ("elevation", "counts", "slope", "elevation_uncertainty", "slope_uncertainty")
        )
        return {
            "status": "verified" if all(checks.values()) else "invalid",
            "path": str(SCIENCE_REPORT.relative_to(ROOT)),
            "generated_at_utc": report.get("generated_at_utc"),
            "native_pixel_scale_m": report.get("native_pixel_scale_m"),
            "checks": checks,
            "limitations": [
                "This verifies the committed analysis manifest and reported pixel counts, not the original raw raster bytes.",
                "Terrain descriptors do not establish landing safety, rover traversability, illumination, or resource abundance.",
            ],
        }
    except Exception as exc:
        return {"status": "invalid", "error": repr(exc)}


def main():
    out = {
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "provider": "NASA GSFC PGDA LOLA 5 m Site04",
        "live_source_status": "partial",
        "files": {},
    }
    with rasterio.Env(**ENV):
        for key, name in FILES.items():
            url = BASE + name
            rec = {"url": url, "status": "open_failed"}
            try:
                with rasterio.open("/vsicurl/" + url) as ds:
                    rec.update({
                        "status": "opened",
                        "width": ds.width,
                        "height": ds.height,
                        "crs": str(ds.crs),
                        "bounds": [ds.bounds.left, ds.bounds.bottom, ds.bounds.right, ds.bounds.top],
                        "transform": [ds.transform.a, ds.transform.b, ds.transform.c, ds.transform.d, ds.transform.e, ds.transform.f],
                        "dtype": ds.dtypes[0],
                        "nodata": ("NaN" if ds.nodata is not None and not __import__("math").isfinite(ds.nodata) else ds.nodata),
                        "block_shapes": ds.block_shapes,
                        "overviews": ds.overviews(1),
                        "driver": ds.driver,
                    })
                    w, h = min(128, ds.width), min(128, ds.height)
                    win = Window(max(0, (ds.width-w)//2), max(0, (ds.height-h)//2), w, h)
                    try:
                        a = ds.read(1, window=win, masked=True)
                        rec["small_window"] = {
                            "status": "read", "shape": list(a.shape),
                            "valid_count": int(a.count()),
                            "min": float(a.min()) if a.count() else None,
                            "max": float(a.max()) if a.count() else None,
                        }
                    except Exception as window_exc:
                        rec["small_window"] = {"status": "failed", "error": repr(window_exc)}
                        # The count GeoTIFF is strip-organized; retry a full-band read
                        # because some range servers reject partial strip requests.
                        if key == "counts":
                            try:
                                a = ds.read(1, masked=True)
                                rec["full_band_retry"] = {
                                    "status": "read", "shape": list(a.shape),
                                    "valid_count": int(a.count()),
                                    "min": float(a.min()) if a.count() else None,
                                    "max": float(a.max()) if a.count() else None,
                                }
                            except Exception as full_exc:
                                rec["full_band_retry"] = {"status": "failed", "error": repr(full_exc)}
            except Exception as exc:
                rec["error"] = repr(exc)
            out["files"][key] = rec
            print(json.dumps({key: rec}, indent=2, allow_nan=False, default=str), flush=True)

    readable = all(
        item.get("status") == "opened"
        and (item.get("small_window", {}).get("status") == "read"
             or item.get("full_band_retry", {}).get("status") == "read")
        for item in out["files"].values()
    )
    out["live_source_status"] = "complete" if readable else "partial_or_blocked"
    out["published_5m_artifact"] = verify_published_artifact()
    fallback_ok = out["published_5m_artifact"].get("status") == "verified"
    out["overall_status"] = (
        "live_source_verified" if readable
        else "published_artifact_verified_live_source_blocked" if fallback_ok
        else "incomplete_no_verified_fallback"
    )
    outdir = ROOT / "data/moon"
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "lola_access_diagnostic.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "overall_status": out["overall_status"],
        "live_source_status": out["live_source_status"],
        "published_5m_artifact": out["published_5m_artifact"].get("status"),
    }, indent=2), flush=True)
    # Non-zero only if neither live data nor the committed science artifact is usable.
    return 0 if readable or fallback_ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
