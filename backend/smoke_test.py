"""Smoke-test the self-hosted API against generated science packs."""
from __future__ import annotations
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import app as api  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

client = TestClient(api.app)

def check(response, expected=200):
    assert response.status_code == expected, (response.status_code, response.text[:1000])
    return response.json()

health = check(client.get("/health"))
assert health["ok"] is True
assert health["database"] == "connected"
assert health["storage"] in {"SQLite", "PostgreSQL"}

api_catalog = check(client.get("/api/v1/catalog"))
assert len(api_catalog["candidate_sites"]) == 10
openapi = check(client.get("/openapi.json"))
assert "paths" in openapi and "/api/v1/field-records/bulk" in openapi["paths"]

# Browser preflight must allow the actual GitHub Pages origin and bearer header.
preflight = client.options(
    "/api/v1/field-records/bulk",
    headers={
        "Origin": "https://usmanmughal96.github.io",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "authorization,content-type",
    },
)
assert preflight.status_code in (200, 204), (preflight.status_code, preflight.text)
assert preflight.headers.get("access-control-allow-origin") == "https://usmanmughal96.github.io"
assert "authorization" in preflight.headers.get("access-control-allow-headers", "").lower()

manifest = check(client.get("/api/v1/science/manifest"))
assert manifest["earth_site_count"] == 10
assert manifest["experiment_pathway_count"] >= 30
assert manifest["pds_query_count"] == 6
assert manifest["modis_public_browse_count"] == 20
assert manifest["earth_3d_dem_site_count"] == 10
assert manifest["mars_3d_dem_available"] is True
assert manifest["moon_3d_dem_available"] is True

catalog = check(client.get("/api/v1/transferability"))
assert len(catalog["sites"]) == 10
assert all(s["evidence"]["terrain"]["surface_grid_relative_m"] for s in catalog["sites"])
assert catalog["planetary_targets"]["moon"]["terrain_surface"]["rows"] == 32
assert catalog["planetary_targets"]["moon"]["terrain_surface"]["columns"] == 32
site = check(client.get("/api/v1/transferability/sites/chagai_small_playas"))
assert site["id"] == "chagai_small_playas"
assert check(client.get("/api/v1/transferability/sites/not-a-site"), 404)["detail"]

products = check(client.get("/api/v1/planetary-products?target=Moon&limit=5"))
assert products["discovery_only"] is True
modis = check(client.get("/api/v1/earth-observation/modis-browse"))
assert modis["browse_download_count"] == 20

record = {
    "id": "ci-smoke-record",
    "site_id": "chagai_small_playas",
    "station_id": "ci-smoke-station",
    "observed_at": datetime.now(timezone.utc).isoformat(),
    "latitude": 28.58,
    "longitude": 62.63,
    "observation_type": "CI smoke test",
    "value_text": "synthetic test fixture; not a field observation",
    "method": "automated API integration test",
    "notes": "Temporary record created and deleted in the CI test database.",
}
# Verify bearer-token enforcement when CI supplies a write key.
headers = {"Authorization": f"Bearer {api.WRITE_API_KEY}"} if api.WRITE_API_KEY else {}
if api.WRITE_API_KEY:
    assert client.post("/api/v1/field-records", json=record).status_code == 401

created = check(client.post("/api/v1/field-records", json=record, headers=headers))
assert created["record_id"] == "ci-smoke-record"

bulk_record = {**record, "id": "ci-smoke-bulk-record"}
bulk = check(client.post("/api/v1/field-records/bulk", json={"records": [bulk_record]}, headers=headers))
assert bulk["accepted"] == 1
assert bulk["accepted_ids"] == ["ci-smoke-bulk-record"]
assert client.get("/api/v1/field-records?site_id=chagai_small_playas").status_code == 401 if api.WRITE_API_KEY else True
listed = check(client.get("/api/v1/field-records?site_id=chagai_small_playas", headers=headers))
assert any(x["id"] == "ci-smoke-record" for x in listed["records"])
assert any(x["id"] == "ci-smoke-bulk-record" for x in listed["records"])
deleted = check(client.delete("/api/v1/field-records/ci-smoke-record", headers=headers))
assert deleted["deleted"] == "ci-smoke-record"
bulk_deleted = check(client.delete("/api/v1/field-records/ci-smoke-bulk-record", headers=headers))
assert bulk_deleted["deleted"] == "ci-smoke-bulk-record"

print("ANALOG-X API smoke test passed: science reads, PDS/MODIS indexes and field-record CRUD.")
