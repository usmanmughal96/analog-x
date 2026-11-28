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

### Card-free preview deployment (Railway + Neon)

The repository includes a [Railway configuration](../railway.json) for the FastAPI API. For a free, low-traffic preview without entering payment details, use Railway for the API and Neon for PostgreSQL:

1. Create a Railway account and choose the Free plan. The current free plan requires no credit card and includes $1 of resource usage per month. Free services sleep after 5–10 minutes without outbound traffic and wake on the next request; the $1 covers CPU, RAM, egress and any Railway volume usage. If the allowance is exhausted, services stop until the next billing cycle. This is a preview tier, not an always-on production commitment.
2. Create a Neon Free project and copy its pooled PostgreSQL connection string. The current Free plan includes 1 GB of storage, 100 compute-hours and 5 GB of public transfer per project each month. Neon suspends compute when a limit is reached; the database data is retained. Keep independent exports of important field observations.
3. In Railway, create a project and add a service from this GitHub repository, branch `main`. Keep the repository root as the service root directory so that the science-pack `data/` files remain inside the Docker build context. The root-level `railway.json` selects `backend/Dockerfile` and the `/health` health check.
4. Add these service variables in Railway. Treat the two secrets as private; never commit them:
   - `APP_ENV=production`
   - `PORT=8000`
   - `DATABASE_URL=<Neon pooled PostgreSQL connection string>`
   - `WRITE_API_KEY=<a strong, randomly generated bearer token>`
   - `CORS_ORIGINS=https://usmanmughal96.github.io`
5. Expose the container's HTTP port `8000` and allow the first deployment to build. The API container includes the committed science-pack JSON data and starts Uvicorn on port 8000.
6. Verify `https://YOUR-RAILWAY-DOMAIN/health` returns `ok: true`, `database: connected`, and `storage: PostgreSQL`. Then verify `/api/v1/catalog` and `/api/v1/science/manifest`. An unauthenticated request to `/api/v1/field-records` must return HTTP 401.
7. In the Field Evidence Passport, set the backend URL to the Railway HTTPS domain and enter the same bearer token in the private write-token field. Test connection, fetch shared records, then sync a test record and confirm it appears in shared records.

Use Neon's pooled connection string rather than opening a direct database connection per request. Do not expose the database publicly; the API only needs its outbound TLS connection to Neon. The Railway API and Neon database are separate services, so exhausting Railway's compute allowance does not delete the database. Free-tier limits still apply, and this setup is for a working preview rather than a production field-data archive.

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
