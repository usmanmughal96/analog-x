# Temporal Earth evidence and process transferability

**Status:** reproducible metadata acquisition design plus a separate bounded 2026 pixel-QA pilot. This document does not report a completed multi-year raster time series, independent validation, or confirmed planetary analogues.

## Why this is the next scientific upgrade

ANALOG-X already has a 2018–2026 NASA Harmonized Landsat and Sentinel-2 (HLS v2.0) catalogue inventory around four Pakistan reference windows. The inventory records 6,646 site-search scene records and 5,691 unique scene IDs. It is catalogue discovery: scene records are not reflectance measurements, and scene-level cloud metadata is not pixel-level QA.

The separate pixel pilot has processed 16 bounded 128 × 128 chips at 30 m (3.84 km chip width), covering one season-year only. It decoded 262,144 Fmask pixels and 1,572,864 reflectance-band pixel values. Ten of 16 chips meet the existing 4,096-pixel / 25% descriptive-index reporting gate. Five mirror substitutions are recorded. The gate is an operational reporting convention, not an accuracy threshold.

This upgrade adds an explicit, inspectable **108 site-season candidate slots**: three sites × nine season-years (2018–2026) × four seasons. Those slots are backed by **83 unique HLS granule IDs**; **25 granules are shared by the Chagai small-playa and Hamun windows** because both windows lie within the same source coverage. Shared granules are counted once as satellite acquisitions but retained as two distinct site-specific extraction windows. Each site is held to a single MGRS tile and HLS collection for the full period, and all selected slot records meet the <20% scene-cloud metadata gate. The machine-readable plan lists every site, season, scene ID, acquisition date, tile, collection and source URL.

**Important:** the 108 scenes are metadata-only candidates. Their reflectance assets have not been downloaded or Fmask-decoded by this plan. This is not a 108-chip time series, not a field dataset, not a scientific pre-registration with an external registry, and not an analogue classifier.

## Fixed-support sampling design

| Pakistan window | Fixed HLS support | Inventory records | 2018–2026 site-season slots | Existing 2026 pixel pilot | Decision |
|---|---|---:|---:|---|---|
| Koh-i-Sultan / Chagai | T41RMN · HLSL30 v2.0 | 958 | 36 slots · 9 years × 4 seasons | 4/4 chips index-eligible; high-aerosol share 0–0.05% | Primary temporal extraction candidate |
| Chagai small playas | T41RMM · HLSL30 v2.0 | 955 | 36 · 9 years × 4 seasons | 4/4 chips index-eligible; scene high-aerosol share 0–37.14% | Primary temporal extraction candidate |
| Hamun-i-Mashkel | T41RMM · HLSL30 v2.0 | 1,896 | 36 · 9 years × 4 seasons | 2/4 chips index-eligible; two scenes have 95%+ high-aerosol pixels | Primary temporal extraction candidate, with strict QA/missingness reporting |
| Hispar Glacier | Best fixed group: T43SEV · HLSS30 v2.0 | 2,837 | Not in primary slate | 0/4 chips index-eligible; high-aerosol share 86.88–97.32% | Separate cryosphere QA workstream; not a negative site label |

The three primary sites were selected because a stable tile/collection group yields complete DJF/MAM/JJA/SON coverage in every season-year from 2018 through 2026 and all 36 chosen site-season slots per site are below the metadata cloud threshold. Because the same T41RMM scenes cover both Chagai small playas and Hamun, 108 site-season slots resolve to 83 unique granules rather than 108 independent acquisitions. This controls one avoidable source of temporal inconsistency; it does not remove atmospheric-correction, registration, topographic illumination, landform mixing, phenology or sensor uncertainty.

Hispar is retained as a distinct cryosphere question rather than mixed into the primary dryland panel. Its best fixed-support HLS group has only 24/36 scene candidates below 20% scene-cloud metadata; the current pixel pilot is strongly aerosol-limited. A future glacier workflow should compare HLS with suitable Sentinel-2/Landsat, optical and radar products, preserve snow/ice classes, and include terrain/shadow and cloud uncertainty. The current finding is not evidence that Hispar is unsuitable for any planetary experiment.

## Pixel-QA pilot: what the existing 16 chips actually say

| Window | Chips meeting at least one index gate | High-aerosol share by season (DJF / MAM / JJA / SON) |
|---|---:|---|
| Koh-i-Sultan / Chagai | 4/4 | 0.00% / 0.04% / 0.00% / 0.05% |
| Chagai small playas | 4/4 | 0.00% / 37.14% / 17.10% / 2.23% |
| Hamun-i-Mashkel | 2/4 | 2.51% / 95.00% / 60.35% / 95.80% |
| Hispar Glacier | 0/4 | 97.32% / 86.88% / 92.91% / 90.49% |

NDVI and BSI use clear-land pixels; NDWI and NDSI use clear observations with water and snow/ice retained as separate masks. High-aerosol pixels are excluded from the primary index summaries. A chip that fails the minimum valid-pixel gate is marked insufficient, not assigned a zero or negative class. Indices remain descriptive spectral proxies; they do not identify mineralogy, soil chemistry, salinity concentration, brines, subsurface ice, sediment flux or volumetric moisture.

## USGS field-process evidence: compare process questions, not incompatible numbers

Five public USGS CC0 releases contribute 18 source CSVs. The existing audited files contain 751 Colorado Plateau seasonal mass-flux rows, 40 Lees Ferry threshold rows, 219 moisture-transect rows, 1,711 wind rows, and DSM/TLS topographic-change interval summaries. The Lees Ferry same-coordinate dry-down diagnostic finds moisture and empirical PI-SWERL threshold decreasing together at 8/8 Sandbar coordinates over Day 1–4. At four Dunefield coordinates over Day 0–2, moisture rises at all four while empirical threshold decreases at three. These are source-native descriptions from one purposively sampled campaign, not causal estimates or independent validation cases.

| USGS measurement family | What the Earth source measures | ANALOG-X orbital/context proxy | Permitted comparison | What cannot be inferred | Next measurement to close the gap |
|---|---|---|---|---|---|
| Sediment mass flux | Source-native seasonal flux records and sediment-trap measurements | Repeat optical surface context; BSI/NDVI and wind context | Identify where/when optical change may warrant a flux measurement | HLS indices do not measure airborne or transported sediment mass; do not correlate BSI directly with USGS flux as if they share units or support | Co-located sediment traps, wind speed/direction, grain-size and repeat survey |
| Moisture and entrainment threshold | Lees Ferry source-native moisture and empirical PI-SWERL threshold fields | NDWI/NDMI-like spectral wetness context plus NASA POWER / ERA5 broad climate context | Compare direction, timing and missingness as distinct evidence streams | NDWI/NDMI is not volumetric soil moisture; reanalysis is not local station truth; PI-SWERL is not inferred from a pixel index | Calibrated gravimetric/volumetric moisture, instrument metadata, wind and repeat PI-SWERL tests |
| Dune / surface change | DSM/TLS interval measurements and Grand Canyon survey changes | Repeat HLS/Sentinel-2 optical observation and cloud/season QA | Use orbital images to screen candidate change intervals and guide survey placement | A 30 m optical chip is not a direct elevation-change or migration-rate measurement | Co-registered repeat DEM/TLS, GNSS control, stable datum and uncertainty propagation |
| Grain size and mineralogy | USGS source sample size fractions, mineralogy and geochemistry | BSI and multispectral spectral context | Guide stratification and identify targets for field spectral sampling | BSI is not XRD/XRF, mineral identification, salt concentration or geochemical assay | GNSS-linked samples, VNIR/SWIR field spectra, grain size, XRD/XRF and chain of custody |

The USGS Grand Canyon releases also provide 58 site-level environmental predictor records, 24 dunefields and 88 survey-interval rows. Their geometry and support require review before polygon-level linkage. PAAD's 45 records are representative centre coordinates, not field polygons or automatic Mars-positive labels. Las Vegas Formation samples preserve mixed aeolian / groundwater-discharge context and should not be relabelled as pure dune-field data.

## Pakistan literature: valuable priors, not replacement ground truth

| Reference | Existing evidence | Safe role in the project | Still missing |
|---|---|---|---|
| USGS Open-File Report 75-165, Kuchakki Hamun / Chagai (1975) | Several hundred dry-lake soil samples and qualitative spot tests for nitrates, sulfates, boron, magnesium and potassium; comparative weighted maps | Historical, site-relevant context and a guide to candidate lab analytes | Machine-readable sample table, verified sample coordinates, current calibrated concentrations and ANALOG-X field observations |
| Chagai alteration mapping (2024) | ZY1-02D 166-band hyperspectral mapping over about 8,000 km², 23 targets, with field checks near North Saindak, Koh-i-Sultan and Durban Chah | Published regional field/spectral context; motivates VNIR/SWIR sampling and geologist review | Raw spectra, precise sample coordinates and laboratory assay tables accessible to this analysis |
| GSP anomaly-18, Nokkundi | Magnetic and induced-polarisation / resistivity field survey and regional geology | Subsurface context and source discovery | Raw geophysical grids, station coordinates and surface mechanical properties |
| ICIMOD Karakoram debris-cover study (2018–2019) | Ablation-stake measurements at Ghulkin, Hinarchi and Hoper; only two of twelve thermistors yielded usable records | Regional cryosphere process and field-method reference | Raw data access requires registration/data-use agreement; none of these glacier sites is Hispar |

No regional publication is inserted into the ANALOG-X observations ledger. None becomes an ANALOG-X field observation or independent reviewer label. Any future import must preserve its actual site footprint, coordinates, measurement date, instrument, calibration, licence, method, units and uncertainty.

## Analysis rules for the next raster phase

1. Preserve the 108 site-season slots, 83 unique granule IDs and shared-granule mapping before raster retrieval. Changes to AOIs, seasons, tile/collection support, cloud gate or primary outcomes should create a new version and a documented deviation.
2. Download bounded, coordinate-centred chips only after verifying exact scene IDs and COG assets. Keep signed URLs and credentials out of committed artefacts.
3. Decode Fmask per pixel. Keep water, snow/ice, cloud, adjacency, shadow, aerosol class and invalid/fill pixels as separate masks. Never substitute scene-cloud metadata for pixel QA.
4. Keep L30 and S30 separate in the primary temporal analysis unless an explicit harmonisation audit verifies the common-band mapping, processing version and sensor effects. The acquisition slate fixes one collection within each site.
5. Pre-specify index formulas, valid-pixel minima, seasonal aggregation, missingness, extreme-value handling and any change-point/trend method before inspecting multi-year outcomes. The current 25% rule is a pilot reporting gate, not a validated threshold.
6. Reserve spatial blocks and temporal years for held-out checks before any future fitted model or foundation-model inference. A chip, tile, or adjacent date from the same location must not leak between training and holdout.
7. Report per-site/per-season/per-year data coverage, uncertainty, aerosol/cloud loss and all failed retrievals. Do not impute a missing season as a measured value.
8. Keep remote-sensing outputs, USGS process measurements, published literature and actual field observations in separate evidence classes. No candidate ranking should change solely from these descriptive indices.

## What judges should take away

ANALOG-X does more than generate a similarity shortlist: it specifies a fixed-support, multi-year observation campaign; preserves a separately QA-screened pixel pilot; links actual USGS measurements to the questions that orbital proxies can and cannot answer; and makes the next field measurements explicit. The strongest claim is reproducibility and experiment design—not completed multi-year monitoring, external field validation or certified lunar/Martian analogue suitability.

## Pakistan geology extension

The separate [Pakistan Evaporite & Gypsum Observatory](PAKISTAN_EVAPORITE_GYPSUM_OBSERVATORY.md) now tracks Salt Range gypsum claims, source precision, analytical methods and next measurements. It complements the Chagai / Hamun remote-sensing and USGS process work above; it does not replace the existing Earth–Moon–Mars programme or convert published locality records into ANALOG-X field observations.

## Reproduction

~~~bash
python -m unittest tests.test_hls_temporal_sampling_plan -v
python scripts/build_hls_temporal_sampling_plan.py
python scripts/build_hls_temporal_sampling_plan.py --check
~~~

Machine-readable plan: [data/pakistan/hls_multiyear_sampling_plan.json](../data/pakistan/hls_multiyear_sampling_plan.json).  
Existing 16-chip methods: [docs/HLS_TEMPORAL_INVENTORY.md](HLS_TEMPORAL_INVENTORY.md).  
USGS methods: [docs/USGS_AEOLIAN_PROCESS_REFERENCE_ANALYSIS.md](USGS_AEOLIAN_PROCESS_REFERENCE_ANALYSIS.md) · [docs/AEOLIAN_PROCESS_BENCHMARK_DESIGN.md](AEOLIAN_PROCESS_BENCHMARK_DESIGN.md).  
Pakistan source ledger: [docs/PAKISTAN_FIELD_EVIDENCE_REGISTER.md](PAKISTAN_FIELD_EVIDENCE_REGISTER.md).

### Primary external source records

- NASA HLS v2.0 products: https://hls.gsfc.nasa.gov/data-products/ · access: https://hls.gsfc.nasa.gov/data-access-and-tools/
- USGS Lees Ferry / Colorado Plateau / Grand Canyon source datasets are inventoried and SHA-256 checked under data/validation/sciencebase_priority_data/; analysis: [USGS aeolian reference analysis](USGS_AEOLIAN_PROCESS_REFERENCE_ANALYSIS.md).
- USGS Kuchakki Hamun Open-File Report 75-165: https://doi.org/10.3133/ofr75165
- Chagai 2024 hyperspectral alteration mapping and field inspections: https://geologica.gov.pk/volume8/29/04/2024/mapping-of-alteration-minerals-to-find-new-porphyry-copper-gold-targets-in-chagai-belt-balochistan-using-false-color-composite-spectr-alangle-mapper-field-sampling-and-spectral-measurement-technique/2245/
- ICIMOD Karakoram debris-cover dataset: https://doi.org/10.26066/RDS.1972940
