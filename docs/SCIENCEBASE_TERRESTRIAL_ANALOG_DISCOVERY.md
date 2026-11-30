# ScienceBase / Terrestrial Analogs Data Portal discovery

**Status:** bounded metadata discovery implemented; initial live inventory awaits the scheduled/PR workflow run.  
**Scope:** discover catalogued datasets that could support task-specific analog benchmark design, including the four Pakistan candidate research areas.

## Why this source matters

The USGS Terrestrial Analogs Data Portal (TADP) is a digital repository and discovery tool for Earth geoscience data relevant to planetary science. USGS says it is built primarily using ScienceBase, with catalog items and OGC web services such as WMS, WFS and CSW. The portal's contribution policy says submitted TADP data must be NASA-funded Earth data directly related to planetary science and must pass peer review and internal format/documentation review before upload.

Official references:
- [USGS TADP](https://tadp.astrogeology.usgs.gov/)
- [TADP contribution and scope](https://tadp.astrogeology.usgs.gov/how-to-contribute)
- [ScienceBase API and web services](https://www.usgs.gov/sciencebase-instructions-and-documentation/api-and-web-services)
- [ScienceBase search query guide](https://www.usgs.gov/sciencebase-instructions-and-documentation/building-search-queries)

## Implementation

- Harvester: `scripts/discover_sciencebase_terrestrial_analog_data.py`
- Unit tests: `tests/test_sciencebase_analog_discovery.py`
- Workflow: `.github/workflows/discover-sciencebase-terrestrial-analogs.yml`
- Committed report path: `data/validation/sciencebase_terrestrial_analog_discovery.json`
- Source registry record: `sciencebase_terrestrial_analog_metadata_discovery`

The harvester executes 20 bounded, task- and candidate-area search phrases. It then fetches fuller item-detail metadata for up to 30 priority results, with PAAD/aeolian/terrestrial-analog records prioritized. Each query requests a maximum of two 20-record pages and uses ScienceBase `loadInstances=true`; the detail pass then calls the individual `/catalog/item/{id}` endpoint with `loadInstances=true` for up to 30 priority items. The detail pass remains metadata-only: it records file assets and service links but does not download file payloads. The 20 query terms cover short canonical words for NASA gallery contexts, the USGS PAAD title/DOI, and the Chagai/Nok Kundi, Hamun-i-Mashkel, Koh-i-Sultan and Hispar research leads. A separate pending PAAD record is maintained at `data/validation/paad_reference_inventory.json` because the DOI landing page confirms its release metadata but the downloadable file/WFS endpoint has not yet been resolved.

For each result the script preserves stable item ID, title, summary, dates, parent, browse categories/types, tags, spatial metadata/extents, rights/citation, contacts, file names/types/sizes/URLs and distribution/service links. It merges duplicate item IDs across search phrases and retains the query terms that found each item.

## Guardrails

This is metadata discovery only. It does **not** download the underlying file payloads, interpret an OGC service as a verified measurement, assign a site footprint from a place name, or create positive/negative benchmark labels. Every item remains `metadata_only`, `field_footprint_verified=false` and `benchmark_label=null` until an item-level review is completed.

Search is bounded and may be truncated. The report records the reported result total, observed records, pages, and a `truncated_by_bound` flag for each query. The summary also counts truncated searches and query errors. A result not found by these query phrases is not evidence that the TADP contains no relevant data.

The workflow runs on pull requests for tests and artifact review, then on main-branch pushes and a weekly schedule. It commits the refreshed inventory only when running on `main`. It does not download source data or alter the ANALOG-X physical field-observation ledger.

## What to inspect after a run

Prioritize records that have real downloadable file assets or OGC services and spatial metadata. For each candidate record:
1. Open its ScienceBase item metadata and verify publisher, title, author, publication date, identifiers, licence/rights and citation.
2. Inspect the actual file payload or OGC capabilities document; verify content type, byte size, checksum if supplied, CRS, geometry type, units, scale/resolution and schema.
3. Determine whether a polygon/line/station footprint actually covers the named field study. A bounding box or representative point is not an experiment footprint.
4. Check whether the dataset contains original observations (e.g., spectra, mineralogy, sediment logs, GNSS transects, GPR, thermal readings) or only imagery/maps/model outputs.
5. Preserve provenance and uncertainty; classify the item as reference context, processed source, browse-only, metadata-only or unavailable.
6. Only after expert review and a preregistered task-specific criterion may a case be considered for the blinded benchmark. A catalogue item alone cannot be labelled positive.

## Current repository state

The committed JSON is currently an explicit pending placeholder. The first successful workflow will replace it with the bounded query inventory and report unique items, search totals, item-detail successes/errors, files, spatial metadata, OGC services, query errors and pagination completeness. The PAAD ScienceBase item is specifically prioritized for direct detail retrieval. No discovery count is claimed until that artifact is generated.

**Scientific limitation:** ScienceBase/TADP data can strengthen the independent evidence base, but even a high-quality field dataset does not automatically validate ANALOG-X's global GLO-90 rankings. The research question, field footprint, spatial support, task criterion and independent review must be aligned before an evaluation is performed.
