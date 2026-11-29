# ANALOG-X Scientific Validation Gap Register

**Last reviewed:** 2026-11-29  
**Purpose:** separate repository-verified engineering and research outputs from claims that still require independent, physical or mission-specific evidence.

## Executive state

| Area | Repository state | What is actually established | Remaining evidence gate |
|---|---|---|---|
| Global candidate screening | Complete inventory; ranking structure passes | 26,475/26,475 enumerated global land DEM tiles; 24/24 shards; 5,852,396 terrain windows; 1,200 candidates per target | Independent scientific labels, spatially blocked evaluation, source-family robustness and domain review |
| Ranking sensitivity | Diagnostic added and run | 11 core/secondary rank-percentile blends are now computed for each planetary target | Scores are still based on the same GLO-90 source family; no external truth labels |
| Analog transferability | 10 environments and 9 named experiment tracks | Experiment-level qualitative transfer rules and explicit non-transferability statements exist | External geologist/geomorphologist/planetary science review of the 41 site-track cases |
| Lunar PSR geometry | Full PGDA inventory plus LROC companion cross-check processed | 506,349 PGDA polygons; 1,421 positive-area intersections; 252.119252 km² PGDA union. LROC companion: 653 source polygons, three AOI intersections, 241.985 km² clipped union; PGDA/LROC union IoU 0.954261. Shackleton Atlas record SP_896450_1282030 centroid falls inside AOI | Interpret Atlas quality-code legend; independent lunar cartography review; mission-date illumination; local-horizon uncertainty |
| Lunar illumination | Historical WAC processed; mission-date SPICE pipeline implemented but not run | 100 m WAC historical products; nine-checkpoint Site04 workflow now includes spherical horizons and deterministic opposing one-RMS terrain perturbation scenarios | Run for the actual mission window; extend beyond nine checkpoints and Site04 footprint; model error covariance/registration and obtain independent lunar review |
| Lunar thermal context | Processed, model-derived; seven QA checks pass | Diviner PRP V2.0: 6,823 AOI triangles; 36 occupied 5 km blocks; 1,000 deterministic resamples; annual-average 2 cm median 103.786 K (95% spatial interval 84.587–115.491 K); annual maximum surface median 238.568 K (221.660–251.021 K); valid depth median 0.13019 m (0.07539–0.19377 m) | Thermal-model parameter/fit uncertainty, instrument/calibration error, terrain registration and future illumination remain unquantified; independent lunar thermal review required |
| Mars regional terrain | Original MOLA AOI still lacks a co-located HiRISE DTM; separate local HiRISE/MOLA study processed | Original MOLA profile: 567/1,122 cells observed (50.53%). The 1.01 m/pixel moving-dune DTM is processed separately at ~10 m analysis support, with 53 paired observed MOLA 64 ppd cells. Three additional catalogue-listed Nili Patera DTM PDS labels were audited; all three footprints also miss the original MOLA AOI | Search alternative high-resolution data (e.g. CTX/HRSC) for the preregistered AOI or justify a separate AOI revision; audit vertical datum/registration, uncertainty and temporal dune change; independent geomorphology review; no rover-safety inference |
| Pakistan field experiments | Not started; SUPARCO context catalogued separately | Campaign plan, station designs, protocols and an empty observation ledger. Public SUPARCO reports add satellite-derived Hunza/Hispar glacier change, glacial-lake status, forestry disturbance, river morphology and coastal summaries; the glacier gallery documents field activity (ice cores, GPR, debris surveys) | Actual raw station/sample/GPR/core records with coordinates, UTC times, instrument/calibration, units and uncertainty; permissions, field team and independent review |
| Independent expert confirmation | Awaiting reviewers | 96-case blind terrain packet (48 Moon, 48 Mars) plus a separate ATFA packet of 41 site-track cases across 10 environments and 9 tracks; both have zero returned decisions | Qualified reviewers must return evidence-backed judgements and independent sources |
| Rover / mission suitability | Not established | Regional terrain products and 5 m lunar Site04 terrain/uncertainty descriptors | Vehicle definition, hazard maps, mobility/traction/bearing data, route tests and engineering approval |
| Production API | Authenticated production API CRUD verified | Live health/catalogue/manifest, CORS, unauthenticated 401 boundary and authenticated POST/GET/DELETE/cleanup round-trip in Pages run #876 | Optional Cloudflare Worker remains a separate deployment and is not yet live-verified |
| Optional cloud agent | Code and deployment workflow exist | Worker routes and data-source calling logic exist; Wrangler dry-run is part of CI | Cloudflare account/token and AI binding secrets; successful deploy plus live health/scout/analyze test |

## Ranking validation

The global rank release gate currently verifies dataset schema, complete enumerated land-tile processing, core-only ordering, sequential ranks and unique candidate IDs. That is a data-integrity release gate, not a scientific accuracy test.

The rank-family sensitivity test blends core and secondary rank percentiles at 0.1 weight increments from 0:100 to 100:0 and measures top-25 membership against the core-only shortlist. The first implementation exposed an inverted percentile direction; that bug was corrected and the report regenerated. On the corrected run:

- Moon: top-25 overlap ranges from 1 to 25 candidates, median 7; one core top-25 candidate remains in the top 25 at every tested blend.
- Mars: top-25 overlap ranges from 1 to 25 candidates, median 4; one core top-25 candidate remains in the top 25 at every tested blend.
- Median Spearman correlation of blended rankings against the core rank is 0.7104 for Moon and 0.6970 for Mars; the minimum values across tested weights are 0.0291 and -0.0146 respectively.

These results expose strong ranking sensitivity. Both input score families are derived from the same Copernicus GLO-90 source, and the sweep is performed on the retained 1,200-candidate shortlist. It is not independent-source validation, raw-feature perturbation across the global inventory, accuracy, AUC, calibrated probability or proof of analog quality.

Independent label evaluation remains gated. Current Moon and Mars targets have zero returned independent labels and AUC is correctly withheld. The 96-case packet requires external positive, negative, inconclusive or insufficient-evidence assessments with independent references and spatial group controls.

## Transferability rules and independent review

The science pack has 10 environments and 9 experiment/process tracks. The classes are qualitative, not probabilities: moderate, limited and an explicitly reserved high class. The unit of assessment is a named field experiment/process, not whole-site resemblance.

The blinded ATFA packet is committed at `data/validation/atfa_external_review_packet.json`. It enumerates 41 site-track cases across 10 Earth environments and 9 experiment tracks, carries evidence and the project's proposed transfer/break statements, but withholds ANALOG-X's assigned classes and global scores. All reviewer fields are empty; `reviews_received=0` and `cases_with_external_decision=0`. This is a request-for-review instrument, not an expert endorsement. A dedicated [ATFA External Review Guide](ATFA_EXTERNAL_REVIEW_GUIDE.md), [response schema](ATFA_REVIEW_RETURN_SCHEMA.json) and [return validator](../scripts/validate_atfa_review_return.py) now define the reviewer process. The validator requires independent references, reviewer qualifications, a UTC timestamp, conflict disclosure, rationale, confidence and attestation. A proposed `high` transferability class requires `accept_with_scope` and at least two independent sources. It validates submission structure, not the scientific truth of a judgement.

External review should cover planetary geology, geomorphology, remote sensing/spectral methods, cryosphere where relevant, and field/robotic operations. Reviewers should state qualifications, conflicts, independent sources, criterion-specific rationale, confidence, missing evidence and proposed rule changes. Insufficient evidence is an acceptable result.

## Lunar south-pole evidence

### Formal mapped PSR polygon intersection

The NASA PGDA `LPSR_80S_20MPP_ADJ` product is the full LOLA-derived mapped-PSR vector inventory for latitudes 80°S–90°S; PGDA reports 506,349 mapped polygons. The processor streams the four `.SHP/.SHX/.DBF/.PRJ` sidecars, validates the delivered lunar polar-stereographic CRS, retains DBF `gid`, `name` and supplied `area_km2` separately, records all sidecar SHA-256 values, repairs invalid geometries and computes overlap with the analyst-defined 29.6 km Shackleton window.

1,421 polygons have positive-area overlap. Their union is 252.119252 km² in the source projected map plane (not a geodesic lunar surface-area measurement). All 506,349/506,349 source `gid` values are present and unique. Ten geometries required `.buffer(0)` repair; no source geometry remained empty or unusable after repair. The source sidecar names and SHA-256 hashes are retained in the machine-readable report. The earlier >1 km² subset result (five of 1,531 polygons; 245.159114 km²) is superseded by this full-inventory result.

This is evidence of intersection with a mapped shadow-region product—not evidence of water ice, the depth/quality of any ice, stable future shadow, safe access or a PSR boundary with 20 m positional accuracy. The full PGDA vector inventory covers only 80°S–90°S; mapped PSRs north of 80°S are outside this product.

### Illumination and thermal context

WAC products are historical illumination-frequency maps from 15 Feb 2010 to 5 Feb 2011. The time-weighted product has mean illumination frequency 24.855%; 60.619% of its valid AOI pixels are at or below 5%. The percentage-based WAC product has mean 25.967%; 58.649% of valid pixels are at or below 5%. The 5% threshold is only a low-illumination screening proxy; it is not a formal PSR geometry layer and does not provide mission-date lighting.

Diviner PRP V2.0 is based on thermal-model fits to the first year of LRO mapping-orbit observations. All 2,880,000 table rows were processed; 6,823 triangles fall in the 29.6 km project window. The ice-stability-depth field has:
- 2,812 numerically usable values;
- 2,514 censored `-999` values, meaning modeled depth exceeds the product's 2.8738 m threshold;
- 1,497 negative/unreadable/invalid values excluded from valid-depth statistics;
- 238 valid zero-depth classifications, which mean surface stability under the product's stated sublimation criterion, not a direct ice detection.

The field accounting totals 6,823. These values do not establish ice abundance, thickness, accessibility, quality or extractable reserves. A future model must preserve censored/invalid classes and propagate model, terrain, illumination and registration uncertainty rather than replace them with zeros.

Spatial representativeness: the committed Diviner PRP JSON now includes a deterministic bootstrap of occupied 5 km × 5 km local-AEQD blocks (36 blocks, 1,000 resamples, fixed seed 20261129). All seven QA checks pass. The annual-average temperature median at 2 cm is 103.786 K (95% block interval 84.586525–115.491125 K); annual-maximum surface temperature median is 238.568 K (221.659912–251.020500 K). The valid ice-depth median is 0.13019 m (0.075392–0.193773 m). The valid/censored/invalid/unexpected depth categories partition the AOI; surface-stable values are correctly treated as a subset of valid depths, not an exclusive category. These are finite-AOI spatial-representativeness intervals only—not thermal-model parameter/fit uncertainty, calibration error, correlated retrieval error or geolocation/terrain registration uncertainty.

The configurable NAIF SPICE + local-horizon implementation is committed at `scripts/model_shackleton_mission_illumination.py` with a manual workflow at `.github/workflows/model-shackleton-mission-illumination.yml`. It uses a pinned kernel set, a 5 m Site04 DEM, spherical-curvature-corrected local horizons and nine checkpoints. Its tests cover endpoint-inclusive time sampling, elapsed shadow-span accounting, conservative azimuth-bin selection and spherical horizon geometry. It now also computes deterministic opposing one-RMS terrain perturbation scenarios using the source elevation RMS-error layer. These scenarios are not confidence intervals or formal bounds: error covariance, systematic bias and registration uncertainty are not modeled. The mission result has **not** been generated because an operator-supplied UTC interval is still required. The model remains a nine-checkpoint local screen, not a continuous 29.6 km AOI illumination map; independent lunar review remains open.

### LROC companion PSR cross-check

The official LROC South Pole 10 m/pixel PSR Mosaic page publishes a companion shapefile described as a digitization of South Pole PSRs larger than 5 km². The source page states that the polygons were identified using horizon elevations from polar DTMs at 60 m/pixel (82°S–90°S) and 120 m/pixel (81°S–82°S). The CI processor downloaded the 1,121,858-byte ZIP, SHA-256 `0274cb887bc108f0bb4e3c650beede9829c1cf0be1ce21b5f3e8256a2c29d250`, validated all four shapefile sidecars and transformed 653/653 source polygons into the same PGDA lunar polar-stereographic CRS.

Three LROC polygons have positive-area intersections with the 29.6 km Shackleton AOI; their union is 241.984561 km² in projected map-plane area. Compared with the PGDA union (252.119252 km²), the union intersection is 241.269717 km², union area 252.834096 km² and Jaccard IoU 0.954261. All three LROC AOI-intersecting features overlap the PGDA union; six PGDA clipped features overlap the LROC union. This shows strong geometric consistency between the two mapped products for this AOI, not independent-sensor confirmation: both products rely on LOLA topography/horizon evidence and use different scale, digitization, minimum-area and boundary procedures.

The matching LROC Atlas entry is `SP_896450_1282030` (Shackleton Crater), catalogue centroid −89.645°, 128.203°E, area 233.698 km², perimeter 70.320 km, coverage 65%, pixel-scale range 20–20 m/pixel, data-quality code 1. Its centroid projects inside the AOI, and its ID appears in the companion shapefile. The centroid check is not used as a polygon intersection. The data-quality code is preserved but not interpreted because its legend has not yet been reviewed. Neither LROC nor PGDA geometry detects water ice or establishes future illumination, access, safety or resource reserves.

Machine-readable comparison: `data/moon/lroc_psr_mosaic_site_overlap.json`.

## Mars terrain evidence

The current Nili Patera MOLA window contains 567 observed cells of 1,122 (50.53%) and 87 complete 3×3 neighborhoods. The profile is regional terrain context, not a continuous, high-resolution or rover-scale surface.

The known HiRISE DTM footprints from the current archive discovery pass are adjacent to, not inside, the original MOLA comparison AOI. For example, `DTEEC_017762_1890_018039_1890_A01` is a 1.01 m/pixel moving-dune DTM east of the comparison window; its large raster is a separate dune-field study. It must not be inserted as if it were co-located with the original Nili Patera MOLA AOI.

A separate local nested study around the verified moving-dune DTM footprint is now processed. `scripts/process_nili_patera_hirise_dtm.py` downloaded the complete 430,063,620-byte attached-label PDS3 DTM and the MOLA MEGDR 64 ppd topography/counts files. All four source products passed exact byte-size checks and SHA-256 hashes are recorded in `data/mars/nili_patera_hirise_local.json`. GDAL read the 7,035 × 15,282 DTM at 1.0114 m/pixel; terrain descriptors were computed on a ~10 m grid with 73.3429% valid coverage. Median slope is 4.5036°, P90 is 17.4855°, P95 is 22.7092°, and P90 3×3 local relief (~30 m footprint) is 8.0231 m. The matching MOLA crop contains 81 observed cells of 162 (50%); 53 cells have both observed MOLA counts and valid DTM means. DTM-minus-MOLA elevation bias is +2.6712 m, MAE 7.1991 m, RMSE 9.2615 m, Pearson r 0.963907 and Spearman rho 0.973606. These are descriptive cross-product statistics, not independent validation of either sensor's vertical accuracy. The 53 paired cells have MOLA observation counts from 1 to 7 (median 3; frequencies: 1 return: 3 cells, 2: 5, 3: 29, 4: 3, 5: 3, 6: 9, 7: 1). Requiring at least 2 returns retains 50 pairs (RMSE 9.3298 m), at least 3 retains 45 (9.5653 m), and at least 5 retains 13 (7.9391 m); at least 10 leaves none. These threshold trials change the spatial sample and are not a measurement-uncertainty model or a correction for MOLA sampling bias. The DTM's PDS-label footprint remains outside the original MOLA comparison AOI; this nested dune-field study does not replace or get conflated with that regional reference window.

## SUPARCO public monitoring and field-activity evidence

The five owner-supplied SUPARCO thematic portals were cross-checked against the current official Space4Climate gateway. Public summaries now catalogued include the 2013–2025 Hunza Basin glacier assessment (1,556 glaciers; Hispar reported at ~389.11 km²), three 2026 potentially dangerous glacial-lake status snapshots, selected forest-fire/cover changes, Indus channel migration context, coastal-change highlights and the 27 November 2026 smog bulletin. These are satellite-derived or model-derived products, not direct measurements at ANALOG-X's playa/volcanic field stations. The public glacier gallery documents SUPARCO ice-core collection, Barpu/Hoper field surveys, Biafo GPR ice-depth work and an in-situ Biafo campaign; the page does not provide the underlying measurement tables, coordinates, times, instruments, calibration, uncertainty or sample custody needed for import.

See the [SUPARCO public portal audit](SUPARCO_PUBLIC_PORTAL_AUDIT.md), [structured product inventory](../data/suparco/public_product_inventory.json) and [SUPARCO evidence workspace](../suparco-evidence.html). The source registry keeps this material `reference_only` until raw science files are downloaded/decoded and licensing/provenance are confirmed. The field ledger remains `status: not_started` with zero observations. A field photograph is not a numeric observation; a modelled PM₂.₅ estimate is not an EPA station reading. The 2026 PDGL reports also change the number of listed locations between snapshots (130, 131 and 115), so no temporal lake-count trend is claimed until the identifier universe and data availability are reconciled.

## SUPARCO public portal intake — data retrieved, physical field gate still open

The five supplied SUPARCO portals were audited, and the public EMIS services were queried read-only. The complete `emis:atmospheric_data` WFS collection is archived as GeoJSON/CSV: **2,363 georeferenced point features**, 17 city/location labels, and 139 calendar-month buckets spanning 2015-01–2026-07. The 17 labels each have 139 records; there are no duplicate location-month keys. The schema includes atmospheric and weather attributes but no station ID, sensor/instrument, measurement method, calibration, QA flag or uncertainty. SUPARCO's Environment page separately documents its mobile ambient-air lab and chemistry laboratory capabilities, and the 27 November 2026 SMOG bulletin acknowledges Punjab EPA reference-grade hourly PM2.5 data for calibrating/validating a modelled ground-level PM2.5 estimate. The bulletin does not release those raw hourly station records, and its published PM2.5 values are model estimates rather than direct sensor observations. Accordingly this is **partially processed portal atmospheric data with unverified measurement origin**, not independently certified ground-station data or geology-site ground truth.

GeoForestry's app-prefixed statistics APIs now return national forest-cover summary values and a top-10 district area ranking. One low-zoom 2025 forest-cover vector tile and one 256×256 biomass raster tile were also sampled. These are remote-sensing/portal map products, not field-plot observations; the statistics expose no sample plots, classification QA or uncertainty. See the expanded portal audit for returned values and artifacts. The root-level endpoint guesses were invalid; the actual working routes are under `/geoforestry/api/...`. The WMS catalogue advertises 1,713 layers and the WFS/WCS capabilities are archived. These capabilities do not mean all raster layers have been extracted. The glacier/lake basin JSON endpoints return basin-name lookups only. Some candidate forest/boundary/GeoTIFF URL guesses returned 404; no such outputs are represented as data. Details and raw artifacts are in the [SUPARCO portal audit](SUPARCO_PUBLIC_PORTAL_AUDIT.md), [product inventory](../data/suparco/public_product_inventory.json) and [evidence workspace](../suparco-evidence.html).

SUPARCO's 20 May 2026 report provides 15 identified lake IDs with up to three satellite-image area snapshots (6, 13, 18 May) and 2025 maximum-area context from a separate 84-lake inventory. These are satellite-derived water-surface delineations, not field water-level or discharge measurements. The 84-lake reporting cohort is separate from later 130/131/115 PDGL inventories; counts must not be combined as one trend.

SUPARCO's official Forestry products page also documents a forest-carbon project that collected field samples from trees, shrubs, herbs and litter alongside Gaofen and ALOS-2 PALSAR-2 imagery from 2019–2020, with a greater-than-80% model accuracy stated in the public institutional summary. The underlying plot measurements, plot IDs/coordinates, sampling protocol, lab results, calibration and uncertainty were not published in the accessible page; the accuracy was not independently reproduced. APSCO's 2021 Highlights independently confirms that the SUPARCO-led project included field measurements over Pakistan study areas and presented a final report, algorithms and thematic maps with accuracy assessment; an earlier 2017 APSCO project presentation identified dry-temperate Hindu Kush–Himalayan study areas in Swat, “Manshera” (source spelling) and Rawalpindi while the project was still described as a feasibility study. These are early selected areas, not confirmed final plot footprints. its published page images include a DBH-in-plot measurement and a field-data regression slide. This corroborates that fieldwork occurred, but not the availability of the underlying raw sample table. This is evidence of an institutional field-sampling study, not a dataset available for import into ANALOG-X. See [SUPARCO Forestry](https://suparco.gov.pk/products-services/forestry/).

**What remains open:** no raw glacier ice-core, GPR transect, GNSS or debris-survey readings with coordinates, UTC observation time, instrument/calibration, method and uncertainty were made available in the public page/exports reviewed. No SUPARCO reading has been inserted into `data/field_validation/observations.json`. ANALOG-X's physical Pakistan field observation count remains **zero**. The WFS atmospheric data cannot stand in for sediment mineralogy, playa surface roughness, volcanic lithology, terrain bearing strength or rover traversability. The independent reviewer, instrumented Pakistan field campaign, rover-platform test and lunar mission-time illumination requirements remain separate.

## Pakistan physical field campaign

The field ledger remains `status: not_started` with zero observations. The existing campaign plan identifies:
- Chagai small playas near Nok Kundi as the first bounded campaign, subject to written access and safety clearances;
- Hamun-i-Mashkel as a second campaign;
- Koh-i-Sultan only with a qualified field geologist;
- Hispar only with a professional glacier team and hazard/rescue plan.

Actual validation requires timestamped GNSS stations, accuracy, calibrated instruments, original photos, measured sediment/surface observations, field spectra where spectral claims are tested, laboratory mineralogy only when material identification is made, sample chain-of-custody, repeated observations where seasonal claims are made, non-observation records and external evidence review. Nothing in the current repository is a substitute for those visits and measurements.

No fieldwork should begin without permission, local security/travel review, a site-specific risk assessment, weather and emergency plan, named competent staff and equipment calibration. Do not upload sensitive travel or personal safety information to the public repository.

## Rover and mission engineering

Rover operational suitability is not established. The existing 5 m Site04 LOLA data and regional Earth/Mars terrain descriptors do not provide route-scale safety proof.

The engineering assessment cannot be made vehicle-specific until the vehicle/platform is named and its limits are documented. Required inputs include loaded mass, wheel geometry, clearance, maximum longitudinal/cross-slope, step and obstacle limits, sinkage/traction model, soil bearing strength, allowable slip, turning radius, speed, braking/stopping performance, energy/thermal envelope, comms geometry and hazard-detection capability.

Required evidence includes high-resolution co-registered terrain, boulder/crater/scarp/roughness maps, data-coverage and false-negative assessment, bearing-strength/soil testing, route continuity and escape options, time-dependent illumination/thermal context, instrumented field/rover trials, failure logs and independent mobility engineering review. A generic slope cut-off must not be converted into a "safe" label without an identified vehicle and its design limits.

## Production engineering gates

The Pages validation has verified production API health/catalogue/manifest reads, CORS and the expected 401 response for an unauthenticated protected request. On 29 November 2026, Pages run #876 also completed the authenticated production POST/GET/DELETE/cleanup round-trip successfully. The workflow created a uniquely named ephemeral synthetic CI record, read it back, deleted it and verified its absence. This verifies the production write path; it does not represent physical field collection or a scientific observation.

The Cloudflare Worker code has `/health`, `/scout` and `/analyze` routes. Deployment remains conditional on `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`; the AI-backed analyze route additionally requires the Worker's AI binding. A successful Wrangler dry-run is not a live deployment. After secrets and binding are configured, verify live health, scout data retrieval, AI analyze response, CORS, error paths, rate limits and provider quotas.

## Priority order

| Priority | Work that can be done in the repository | External/input dependency |
|---:|---|---|
| 1 | Preserve the completed PGDA/LROC PSR comparison and document the limits of the Atlas metadata fields | Public Atlas pages expose a Data Quality code but no numeric legend; LROC/ASU clarification and independent lunar cartography review remain open |
| 2 | Run and review the implemented mission-date SPICE + local-horizon pipeline for the declared mission interval; extend spatial coverage and model terrain-error covariance/registration | Operator-supplied mission interval; larger DEM coverage, error covariance/registration model and independent review |
| 3 | Propagate Diviner model, fit, terrain-registration and illumination uncertainty separately; obtain lunar thermal specialist review | The 5 km finite-AOI spatial bootstrap and QA accounting are complete; model and instrumental uncertainty remain outstanding |
| 4 | Locate co-located high-resolution terrain for the original Nili Patera MOLA AOI; if none exists, compare CTX/HRSC alternatives or preregister an AOI revision | The selected HiRISE DTM and three additional catalogue-listed Nili Patera DTMs have PDS-label footprints outside the original AOI; any new terrain source still needs registration, uncertainty and specialist review |
| 5 | Add rank-family sensitivity and pre-register spatial blocked independent-label evaluation | Qualified external labels |
| 6 | Send the 41-case blinded ATFA packet to qualified planetary/field reviewers and collect signed evidence-backed decisions | External planetary/field domain reviewers |
| 7 | Prepare field stations, forms, safety and calibration controls | Permissions, field team and real campaign |
| 8 | Build rover constraints matrix and route-evidence schema | Identified vehicle, engineering limits, hardware/trials |
| 9 | Production API authenticated CRUD round-trip passed; deploy the optional Cloudflare Worker and verify live /health, /scout and /analyze routes | Cloudflare API token, account ID, AI binding and live endpoint verification |

## Current explicit conclusion

- **Scientific ranking validation:** insufficient independent evidence; severe sensitivity is now quantified.
- **Field experiments:** not started; zero field observations.
- **Independent expert confirmation:** awaiting reviewers; no returned labels.
- **Rover operational suitability:** not established.
- **Lunar PSR geometry:** full PGDA and LROC companion sources compared for 80°S–90°S; PGDA 1,421 AOI intersections and 252.119252 km² union; LROC three AOI intersections, 241.985 km² clipped union and IoU 0.954261. Specialist cartographic review, Atlas quality-code interpretation and mission-date illumination remain open.
- **Mars high-resolution terrain:** PDS-label footprint audit confirms that the processed moving-dune DTM and three additional Nili Patera HiRISE DTM catalogue products do not overlap the original MOLA AOI. The moving-dune DTM remains a separate local study (1.01 m/pixel native; ~10 m analysis support; 53 paired observed MOLA cells). The original AOI still needs a co-located high-resolution source; vertical reference, registration, uncertainty, temporal-change and specialist-review gates also remain open.
- **Production API:** authenticated production POST/GET/DELETE/cleanup round-trip passed in GitHub Pages run #876; run #877 is the current documentation-updated validation/deploy run. The optional Cloudflare Worker remains undeployed or unverified pending credentials, AI binding and live route tests.
