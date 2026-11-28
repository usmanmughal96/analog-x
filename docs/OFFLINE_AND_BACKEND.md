# ANALOG-X offline-first operation and self-hosted backend

## What works without a network connection

The public GitHub Pages site is a static application. Its bundled science records, deterministic offline Mission Director, candidate dossiers, Mission Rehearsal Lab, Field Evidence Passport, field protocol export and local field notebook are designed to work without a cloud model or remote data API after the app has been installed/cached once.

The service worker caches the application shell and the current science pack. First open requires connectivity so the browser can install those files. Thereafter, reopen the app from the same browser/device; the offline status indicator reports local mode. The locator panels use bundled geometry and do not depend on an external map tile server. Satellite source links and external basemaps are not required for local decision functions.

Coordinate Scout works offline against the ten curated candidate/reference seeds. It measures distance from a supplied WGS84 coordinate to these records and reports which bundled evidence layers exist. It is not a new global discovery scan, does not fetch fresh NASA data, and does not infer unsampled geology.

## Local field record storage

The Field Evidence Passport stores user-entered observations in IndexedDB on the current device. A localStorage fallback is used where IndexedDB is unavailable (without binary photos). Records can be exported as JSON, CSV and GeoJSON or imported into another browser. GNSS coordinates are requested only after the user presses the location button and grants browser permission. A saved observation is labelled local-only until it is intentionally exported or synced.

No field measurement is fabricated. Do not enter estimates as measured observations. Preserve the operator, instrument/method, units, time, uncertainty, photo and station coordinate as appropriate. A local record is not automatically a validated scientific observation.

## Self-hosted record backend

GitHub Pages cannot execute a conventional persistent API server. For shared records and multi-user access, this repository includes a FastAPI service with PostgreSQL support.

### Run locally with Docker

1. Install Docker Engine and the Compose plugin.
2. Set two strong, independent secrets in your environment: POSTGRES_PASSWORD and WRITE_API_KEY.
3. From the backend/ directory, run:

    docker compose up --build -d

4. Check http://localhost:8000/health.
5. Open http://localhost:8000/docs for the OpenAPI interface.
6. In the Field Evidence Passport, enter the HTTPS backend URL and the same write token. Local records are not erased after syncing.

### API routes

- GET /health — database connectivity
- GET /api/v1/catalog — the versioned candidate catalogue bundled with the backend
- GET /api/v1/field-records?site_id=...&limit=...&offset=... — paginated station records
- POST /api/v1/field-records — create/upsert one station record
- POST /api/v1/field-records/bulk — validate and upsert a bounded batch of field records (returns accepted record IDs)
- DELETE /api/v1/field-records/{record_id} — remove one record

Field-record read and write routes require Authorization: Bearer <WRITE_API_KEY> whenever the secret is configured. This prevents precise station coordinates and observer notes from being publicly readable by default. CORS_ORIGINS must contain the precise published website origin. Do not use wildcard CORS with credentials. Terminate TLS at the hosting proxy and do not expose a database port publicly.

## Production scaling notes

PostgreSQL is the recommended shared datastore. The schema indexes record ID, site ID, station ID and observation time; bulk upserts are bounded to 500 records per request. The API is stateless and can run multiple app workers or replicas behind a TLS reverse proxy/load balancer. Set DATABASE_URL to a managed PostgreSQL service with connection pooling, monitor backups, and add a retention/export policy appropriate to the field programme. For larger image workflows, use an object store and retain only image metadata/object keys in PostgreSQL rather than increasing the JSON request size.

This release provides the API source, corrected Docker image (including the committed science-pack JSON files), Compose configuration and automated API smoke tests. It does not claim that a public backend host, database, write token or TLS endpoint has already been provisioned. The static application remains usable without deploying the optional backend.

### Live preview deployment (Neon PostgreSQL + Neon Functions)

The current public preview uses **Neon PostgreSQL and a Neon Function** for the shared field-record API. This avoids a separate always-running app host and keeps the API in the same Singapore region as its database. The static web app remains on GitHub Pages.

**Live resources (28 November 2026)**

- Neon project: `analog-x` (Free plan), region `aws-ap-southeast-1`, PostgreSQL 17.
- Database: `analogx`; the field-record table is `public.field_records`.
- Function: `analogxapi`, Node.js 24, deployment 1, status `completed`.
- API base URL: [Neon ANALOG-X API](https://br-autumn-scene-bit3yvzw-analogxapi.compute.c-5.ap-southeast-1.aws.neon.tech/).
- [Health check](https://br-autumn-scene-bit3yvzw-analogxapi.compute.c-5.ap-southeast-1.aws.neon.tech/health) · [Candidate catalogue](https://br-autumn-scene-bit3yvzw-analogxapi.compute.c-5.ap-southeast-1.aws.neon.tech/api/v1/catalog) · [Science manifest](https://br-autumn-scene-bit3yvzw-analogxapi.compute.c-5.ap-southeast-1.aws.neon.tech/api/v1/science/manifest).

The Field Evidence Passport defaults to the canonical Vercel FastAPI production URL documented below. Legacy saved Neon Function URLs are migrated to this endpoint when the page initializes. The earlier Neon Function URL remains a separate legacy API endpoint. The bearer token is entered in the password field in the browser; it is not written into this repository or the page source. The production function stores the API key and pooled database connection string as private function environment variables. Its database role is limited to read/write access on the `analogx/public` database schema; it is not the Neon owner role.

**API contract**

- `GET /health` — live database connectivity.
- `GET /api/v1/catalog` — the bundled 10-site candidate catalogue.
- `GET /api/v1/science/manifest` — API version and science-pack counts.
- `GET /api/v1/field-records` — authenticated, paginated shared observations.
- `POST /api/v1/field-records` and `POST /api/v1/field-records/bulk` — authenticated, validated upserts (bulk is capped at 500 records).
- `DELETE /api/v1/field-records/{record_id}` — authenticated removal of one shared record.

Field-record routes require `Authorization: Bearer <WRITE_API_KEY>`. Photos stay on the device and are not uploaded by the current sync contract. The browser origin is restricted to `https://usmanmughal96.github.io` (the origin of the GitHub Pages project URL); the frontend tests the public health, candidate catalogue and science manifest routes, while field-record reads and writes require the private bearer token.

**Verify and use the backend**

1. Open the [ANALOG-X portal](https://usmanmughal96.github.io/analog-x/), scroll to Field Evidence Passport, and confirm the backend URL is prefilled.
2. Paste the private backend bearer token supplied to the project owner into the password field.
3. Select **TEST CONNECTION**. It checks `/health`, `/api/v1/catalog` and `/api/v1/science/manifest`.
4. To sync real observations, first record them locally, then choose **SYNC TO SHARED BACKEND**. To merge shared records on another device, use **FETCH SHARED RECORDS**.

A live [GitHub Actions smoke-test workflow](../.github/workflows/neon-api-smoke.yml) checks the public health endpoint, database connectivity, 10-site catalogue, manifest version, authentication boundary and CORS origin after relevant pushes. The database currently contains **zero field observations**; deployment does not fabricate or import any measurements.

**Free-tier and operational limits**

The Neon Free plan has usage quotas and can suspend compute when a quota is reached; a sleeping database/function may take time to resume. This is a low-traffic demonstration backend, not an always-on production archive or a substitute for independently backed-up research records. Export field observations regularly. The deployed Function source is versioned at [`backend/neon-function/index.mjs`](../backend/neon-function/index.mjs); the active bundle is deployed to the Neon `main` branch. Its private environment is managed in Neon. For a code release, rebuild and deploy the Function from that source against the same branch, preserving the existing `ANALOGX_DATABASE_URL`, `WRITE_API_KEY` and `CORS_ORIGINS` environment variables. Do not commit connection strings or write tokens.

### Optional Render deployment

The repository also retains a [Render Blueprint](../render.yaml). Render's static GitHub Pages site is already deployed, but the API Blueprint has not been applied because the connected Render workspace returned a `need_payment_info` requirement. Do not treat the API as live until a real hosted `/health` response has been verified. Render's free PostgreSQL tier also has time and backup limitations, so keep independent exports of any real field observations.

## Data and scientific boundaries

Offline records and candidate assessments must retain original data timestamps, source attribution, units, spatial support and quality caveats. The app does not convert a coordinate proximity result into planetary equivalence, nor does it certify landing safety, rover trafficability, accessible water/ice or mineral resource abundance.


## ATFA science read API (v1.1)

The optional FastAPI service also serves the generated science packs when the corresponding build outputs exist:

- `GET /api/v1/science/manifest` — pack timestamps, site/pathway counts and PDS/MODIS discovery counts.
- `GET /api/v1/transferability` — complete ATFA experiment/site dossiers.
- `GET /api/v1/transferability/sites/{site_id}` — one site dossier.
- `GET /api/v1/planetary-products?target=Moon&limit=50&offset=0` — paginated PDS product metadata discovery records.
- `GET /api/v1/earth-observation/modis-browse` — MOD11A2 granule/browse provenance index.

These are read-only science endpoints. The field-observation write routes remain bearer-token protected when `WRITE_API_KEY` is configured. GitHub Pages continues to load the committed JSON science pack directly and does not depend on the optional API service.


## Run the optional API locally

From the repository root:

```bash
python -m pip install -r backend/requirements.txt
cd backend
uvicorn app:app --host 127.0.0.1 --port 8000 --reload
```

The default development database is SQLite. For shared deployment, set `DATABASE_URL` to a PostgreSQL connection string and configure `WRITE_API_KEY` before exposing field-record write routes. The static dashboard continues to work from the committed JSON pack without this service. CI runs `backend/smoke_test.py` against the generated science packs and tests field-record create/list/delete behavior in a temporary test database.


### Python FastAPI deployment (Vercel + existing Neon PostgreSQL)

**Deployment provisioned 28 November 2026**

- Vercel project: `analog-x-api` (FastAPI framework, Singapore function region).
- Production deployment: [ANALOG-X FastAPI](https://analog-x-api.vercel.app/).
- [Health endpoint](https://analog-x-api.vercel.app/health) · [OpenAPI docs](https://analog-x-api.vercel.app/docs) · [Catalog](https://analog-x-api.vercel.app/api/v1/catalog) · [Science manifest](https://analog-x-api.vercel.app/api/v1/science/manifest).
- The Vercel function uses the existing Neon `analogx` database; it does not provision a duplicate database.
- Private Vercel environment variables: `DATABASE_URL`, `WRITE_API_KEY`, `APP_ENV`, and `CORS_ORIGINS`. Never commit their values.
- The deployment was uploaded as a source snapshot because Vercel's Git repository-link API continued to return `repo_no_access`, despite the repository being selected in the GitHub integration. Automatic Git-triggered backend redeploys are therefore not configured yet; a new source deployment is required after backend code changes.
- Vercel reported the production deployment as **READY**. A complete external HTTP smoke test of every route is still pending; use the health and docs links above to confirm reachability from your browser before relying on shared-record sync.

The FastAPI service additionally exposes `GET /api/v1/transferability`, `GET /api/v1/transferability/sites/{site_id}`, `GET /api/v1/planetary-products`, and `GET /api/v1/earth-observation/modis-browse`. Field record list/create/bulk/delete routes remain protected by the Vercel `WRITE_API_KEY`. To retrieve the token, open Vercel project **analog-x-api → Settings → Environment Variables**, reveal `WRITE_API_KEY` for Production, and paste it into the Field Evidence Passport password field. Do not share or commit the token.

## Public data integration API

The deployed API is https://analog-x-api.vercel.app (interactive OpenAPI docs at /docs). Public science-data reads do not require a user API key. The static portal and API read the same committed, provenance-carrying JSON products; ingestion runs in GitHub Actions rather than on every browser request. This keeps page loads deterministic and lets the app work offline after its local science pack is cached.

| Endpoint | What it returns | Data boundary |
|---|---|---|
| GET /api/v1/data-sources | Registered sources, local artifact availability, effective state, record counts and latest source snapshot timestamps | Distinguishes processed, browse-only, metadata-only, planned and unavailable evidence |
| GET /api/v1/science/manifest | Combined ATFA, global data, NASA POWER, CMR and archive coverage summary | A capability/coverage manifest, not a scientific validation result |
| GET /api/v1/global-discovery/summary?target=Moon&top_k=5 | Global GLO-90 inventory contract and compact ranked-window sample | Global terrain screening only; not rover safety, independent validation or mission certification |
| GET /api/v1/planetary-products?target=Mars&limit=50 | PDS Search results plus fallback ODE product metadata and USGS HiRISE STAC item metadata | All records are discovery metadata. HiRISE RDR imagery is not a stereo DTM or a processed elevation product |
| GET /api/v1/earth-observation/cmr?site_id=koh_i_sultan | NASA Earthdata CMR collection and granule catalogue metadata | Catalogue discovery only; MODIS/MERRA-2 science arrays are not decoded by this route |
| GET /api/v1/earth-observation/power?site_id=chagai_small_playas | NASA POWER gridded climatology for a selected study coordinate | Climatology, not local station observations, current weather or surface-temperature truth |
| GET /api/v1/earth-observation/modis-browse | MODIS browse references for study regions | Browse imagery is not calibrated LST or science-array analysis |

### Ingestion and fallback behavior

NASA POWER climatology, NASA CMR catalogue records, PDS Search queries, PDS Geosciences ODE products, USGS Astrogeology STAC metadata and MODIS browse references are fetched by the repository's ingestion scripts and published as versioned JSON artifacts. The API serves these snapshots and includes their generated timestamps so clients can tell how fresh each source is. Refresh the matching GitHub Actions workflow to rebuild a source; public GET endpoints do not require a paid data provider account.

NASA PDS Search currently responds with HTTP 500 on product-search requests. The portal therefore reports that provider as upstream_unavailable when the latest build records errors and zero results; the planetary-products endpoint still returns available ODE and USGS STAC records as distinct provider types. A zero-result Diviner ODE query is reported as no products returned, not interpreted as evidence that Diviner data do not exist.

The shared field-record write routes are separate from public science-data reads and require the deployment's bearer token. Keep WRITE_API_KEY in the deployment environment and enter it only in the Field Evidence Passport's token field when you intentionally test shared record synchronization. Do not put it in source code, a public URL, a query string or a chat message.
