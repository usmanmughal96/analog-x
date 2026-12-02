# Global Discovery, Quantitative Validation & Field Evidence

**Last evidence review:** 2 December 2026 · release status: global ranking contract verified and released without a new DEM scan  
**Project:** ANALOG-X · NASA Space Apps Challenge 2026

This document distinguishes completed processing, robustness diagnostics, generalized map context, browse/metadata-only inputs, field plans and evidence that does not yet exist.

## 1. Global discovery — implemented and run

### Verified global inventory build

The 18 November 2026 global release used the public Copernicus DEM GLO-90 one-degree land-tile inventory and the 24-shard processing workflow.

| Measure | Reported result |
|---|---:|
| Provider land tiles in inventory | 26,475 |
| Tiles assigned to shards | 26,475 |
| Tiles processed | 26,475 |
| Tile failures in merged release | 0 |
| Inventory processing coverage | 100% |
| Candidate terrain windows evaluated | 5,852,396 |
| Stored shortlist | 1,200 Moon + 1,200 Mars windows |

**Meaning of 100%:** every tile in the published Copernicus GLO-90 land-tile inventory was opened and processed in that release. Ocean has no DEM land tile and is not covered. This does not mean all of Earth's surface or every 5.55 km window has valid terrain observations. The output is a bounded shortlist, not an export of all 5.85 million evaluated windows.

### Method

- Source: Copernicus DEM GLO-90 (COP-DEM_GLO-90-DGED), a nominal 90 m digital surface model.
- Processing: 24 longitude shards; each one-degree tile is read from its Cloud Optimized GeoTIFF asset and resampled by area averaging to a local metric grid at nominal 925 m support.
- Unit of analysis: non-overlapping 6 × 6 grid-cell windows, approximately 5.55 km × 5.55 km.
- Terrain features: median slope, P90 slope, P95 slope, P90 3 × 3 local relief, elevation IQR, detrended roughness RMS and slope-fraction diagnostics.
- Planet references are kept separate: a selected Shackleton Rim LOLA window and a selected Nili Patera MOLA window.
- The shortlist is spatially diversified by limiting the number of retained candidates per one-degree source tile.

### Ranking correction and limitation

The earlier release averaged a core feature-family index and a second diagnostic-family index into a single consensus score. The diagnostic report for that release found strong rank disagreement over the retained 1,200-window subsets:

| Target | Spearman rank correlation, core vs secondary | Top-25 overlap | Top-100 overlap |
|---|---:|---:|---:|
| Shackleton / Moon | -0.6650 | 0 / 25 | 0 / 100 |
| Nili Patera / Mars | -0.7122 | 0 / 25 | 1 / 100 |

Those results show that feature selection materially changes candidate order. They are **not** evidence of model accuracy. The merge pipeline orders the primary shortlist by the declared core feature family only (median slope, P90 slope, P90 local relief); the secondary family (P95 slope, elevation IQR, detrended roughness) is retained as a separate diagnostic. No consensus or averaged index is produced. The saved shortlist was missing the explicit ranking_contract object even though its candidate rows and 24-shard inventory were complete. The new lightweight verifier checked the existing inventory, core-only ordering, finite scores/coordinates, candidate IDs and rank permutations, then wrote the contract without rescanning the 26,475 tiles. The resulting quantitative-validation artifact now reports ranking_ready=true for both Moon and Mars (1,200 candidates each). This is release-integrity readiness, not scientific validation. A merge-time integrity gate now checks all 24 shards, assignment accounting, per-shard processed/failed accounting, reference-profile consistency, candidate uniqueness, finite scores, WGS84 coordinates and core-only ordering.

A score is an exploratory terrain-distance transform on IQR-normalized features, not a probability, calibrated accuracy, geological-equivalence claim, safe-access estimate or landing-site decision.

## 2. Quantitative validation — partially implemented, not model validation

### Independent elevation-source check

The repository contains a separate NASADEM (SRTM-derived) comparison against Copernicus GLO-30 for selected sites:

- 10 candidate sites attempted; 7 processed within NASADEM's approximate 56°S–60°N coverage.
- Approximate rank concordance across the seven selected sites was 0.9643 for median slope, P90 slope and P90 local relief.
- McMurdo, Haughton and Iceland were outside the stated NASADEM coverage and were not counted as processed.

This is a useful second-source consistency check for coarse terrain descriptors. It is a small, selected comparison set; NASADEM uses SRTM with auxiliary inputs, and its product semantics differ from Copernicus DSM. The result is not ground truth, global accuracy, a test of the Moon/Mars analog ranking, or field validation.

### Candidate-ranking robustness

The quantitative validation workflow reports core-versus-secondary rank correlation, top-25 and top-100 shortlist overlap, geographic spread across 10-degree cells and unique source tiles, candidate-pool size and score-family gap, and separate Moon and Mars results.

The secondary family is generated from the same GLO-90 elevation source and is not an independent validation set. Weight/feature sensitivity is a diagnostic. A strong ranking claim still requires independent reference labels, defensible positive and negative examples, spatially blocked held-out testing, predeclared metrics and independent expert review. Overlapping or spatially adjacent windows must not be treated as independent observations.

### More environmental context

- **Global land cover:** 2023 Impact Observatory / Esri / Microsoft Planetary Computer io-lulc-annual-v02, a Sentinel-2-derived 10 m annual land-cover classification. Current committed source-registry and quantitative-validation snapshot: 1,238 of 2,400 unique retained candidate windows (51.583%). This is partial enrichment, not complete shortlist coverage. Sampling uses a 30 m modal grid within the retained 5.55 km windows. This is not geology, mineralogy, soil chemistry or field truth; coverage is limited to the retained shortlist.
- **NASA POWER:** point climatology was processed for 200 of 200 unique retained candidate coordinates (top 100 per target, deduplicated). It includes 2 m air temperature, relative humidity, 10 m wind, corrected precipitation and all-sky shortwave radiation. It is gridded climatology, not a full global climate raster, local weather station or current forecast.
- **GLiM global geology context:** the point-query enrichment has a committed output for the retained top-100-per-target subset: 200 of 200 centre-point queries succeeded and returned generalized lithology features. The source registry records this as processed contextual data, not as area-weighted geology, field evidence or ranking input. Confirm the served ArcGIS derivative's reuse terms before redistribution. When run, it will record generalized lithology polygons at approximate candidate-window centres, as contextual evidence only and excluded from terrain ranking. The served ArcGIS derivative's reuse terms must be confirmed before redistribution; the PANGAEA GLiM data record carries CC BY 3.0. No feature returned remains unknown. This is not an area-weighted lithology survey, field geology, mineral identification or regolith measurement.
- **Existing regional layers:** selected Pakistan/global reference regions retain finer Copernicus GLO-30 context, Sentinel-2 L2A spectral-derived screens, and curated study dossiers. These remain a separate resolution tier; they are not silently mixed with the GLO-90 global scan.

### Environmental-first shortlist screen (2 December 2026)

The environmental screen now iterates **all 1,200 retained candidates for each target**, joining the available 2023 io-lulc-annual-v02 land-cover fractions before ordering surface-screen survivors. NASA POWER RE climatology is attached where coordinate-matched point data exists. This replaces the narrower first-100-only screen; it still does not scan all global GLO-90 windows.

| Target | Retained candidates | Land cover processed | Surface assessed | Surface leads | Climate verified | Climate pending | Surface unresolved |
|---|---:|---:|---:|---:|---:|---:|---:|
| Moon | 1,200 | **1,195 (99.583%)** | 1,140 | **26** | **2** | **24** | 60 |
| Mars | 1,200 | **43 (3.583%)** | 43 | **1** | **1** | 0 | 1,157 |

The Moon surface screen excludes 1,114 observed windows under its land-cover criteria. Its 60 unresolved rows comprise 54 cloud-obscured records, five missing land-cover records and one record below the valid-pixel threshold. Of the 26 Moon surface leads, two have matching NASA POWER context and pass the precipitation/humidity proxy; 24 lie outside the current top-100 climate-point subset and remain **climate-pending**, not climate failures.

The Mars surface screen excludes 42 of the 43 land-cover-observed windows. Its one remaining surface lead also passes the available NASA POWER proxy. **1,157 / 1,200 Mars windows are unresolved because the land-cover enrichment is missing**; the one passing candidate must not be read as evidence that the other 1,157 fail.

The three currently climate-verified window centres are:

| Target | GLO-90 window centre (WGS84) | Bare ground | Rangeland | NASA POWER precipitation / RH |
|---|---|---:|---:|---:|
| Moon | 33.12280°S, 70.25923°W | 80.368% | 18.411% | 0.70 mm/day / 49.05% |
| Moon | 39.47807°N, 74.47716°E | 92.766% | 2.673% | 0.29 mm/day / 48.47% |
| Mars | 34.02690°N, 86.45055°E | 64.868% | 29.253% | 0.67 mm/day / 48.73% |

The Moon surface-pass set contains 24 additional candidates outside the climate-covered top-100, at original terrain ranks 167–1,193. They are exported separately in `surface_candidates` with `climate_status=pending_nasa_power_context`; they must not be described as having passed the climate filter. Candidate order is the unchanged `core_terrain_index` among screen survivors; no blended score or calibrated probability is added.

The land-cover rule keeps **bare ground and rangeland separate**. Moon requires bare ground >= 60%, rangeland <= 20% and snow/ice <= 10%; Mars requires bare ground >= 50%, rangeland <= 40% and snow/ice <= 15%. Both constrain cloud fraction to <= 5%, trees/crops/built/water/flooded cover to <= 10%, valid pixels to >= 90%, and require reported class fractions to sum to 99.5–100.5%. Where NASA POWER exists, the second stage applies annual precipitation <= 1.0 mm/day and relative humidity <= 65%. These are explicit heuristic triage thresholds, not calibrated planetary-analog criteria or formal aridity classes.

The overall land-cover enrichment is **1,238 / 2,400 (51.583%)**, with strikingly uneven target coverage: 1,195/1,200 Moon rows but only 43/1,200 Mars rows. The NASA POWER point file contains 100 coordinates per target (the original terrain-ranked top-100 subset). Missing, malformed, invalid or cloud-obscured land-cover data remain unresolved. NASA POWER is gridded climatology, not station measurement; the 10 m thematic product was sampled on a 30 m grid, which does not create 30 m native information.

**Interpretation and boundary:** this is a complete iteration over the retained 1,200-row shortlists with partial environmental evidence—not a global environmental ranking across the 5,852,396 GLO-90 windows. The remaining Moon leads are concentrated in rugged exposed regions; the current regional GLO-90 support is ~925 m and cannot establish rover-scale hazards or routes. The three climate-context leads are not field-validated planetary analogs, geological/mineralogical equivalence findings, rover-suitability results or mission-safety decisions. The ANALOG-X physical field ledger and independent expert-label set remain empty.

The report's global-scan summary reads the actual `completion_contract` in `global_discovery.json`: 26,475 / 26,475 land tiles, zero tile failures and 5,852,396 windows evaluated. The builder validates class-fraction completeness, unknown classes, finite values, cloud obscuration and climate coverage. The dedicated [environmental-screen workflow](https://github.com/usmanmughal96/analog-x/actions/workflows/environmental-screen.yml) tests the full-shortlist accounting and compares the committed JSON against a fresh rebuild, including SHA-256 source provenance.

### Release-state reconciliation

The canonical release values are read from the committed generated artifacts and source registry, not copied manually between narrative files. The current snapshot records:
- Land cover: 1,238 / 2,400 retained windows (51.583%), partially processed.
- NASA POWER: 200 / 200 retained top-100-per-target candidate coordinates, processed.
- GLiM: 200 / 200 centre-point requests returned contextual features, processed; not area-weighted and not used in ranking.
- NASADEM cross-check: 7 / 10 selected sites, processed; a small independent raster-source consistency check only.
- Ground-truth ledger: 0 observations, 0 independently reviewed.

The validation builder emits a separate ranking-release status. The lightweight ranking-release workflow passed on 23 November and attached the missing contract to the existing complete scan without rerunning worldwide DEM processing. The gate checks schema, inventory accounting, core-only primary order, sequential ranks, secondary-rank permutation, unique IDs, finite score/coordinate values and WGS84 bounds. It does not convert a ranking-ready file into an accuracy-validated analog model.

## 3. Lunar south-pole evidence — integrated, with operational limits

The Shackleton evidence stack is more complete than the earlier gap summary implied:

- **LOLA high-resolution terrain:** NASA GSFC PGDA product 78 is processed at 5 m native pixel scale for Site04. The artifact reports elevation, slope, 15 m 3×3 local relief, terrain coverage and positive laser-return support. This is high-resolution terrain context, not a certified rover traverse or hazard map.
- **LOLA 80 m polar grid:** a separate south-polar product is processed and preserves interpolated DEM validity separately from direct-return count support.
- **LROC WAC illumination:** two 100 m products are integrated (time-weighted and percentage-based). In the 29.6 km Shackleton comparison window, 60.62% of valid time-weighted pixels and 58.65% of valid percentage-based pixels are at or below the project's 5% low-illumination screening threshold. These are historical 2010–2011 observation-frequency layers, not a formal PSR boundary or a mission-date lighting forecast.
- **Diviner PRP V2.0:** the full 2,880,000-row south-polar table is processed; 6,823 Shackleton-window triangles are selected. The QA-aware polar profile distinguishes valid, censored and unreadable values. The legacy Diviner table output is being corrected to exclude negative non-sentinel values and count censored -999 records separately. Censored values are not zero and do not prove accessible ice.
- **Rover-scale boundary:** the 5 m terrain product materially improves the former ~925 m-only view, but slope/relief summaries alone do not assess wheel sinkage, soil bearing strength, boulder fields, hazard detectability, route continuity, illumination at traverse time, communication geometry or vehicle-specific limits. No traverse safety certification is claimed.

The 5% WAC illumination threshold is an ANALOG-X screening convention. It must not be relabelled as an authoritative PSR polygon. A mission-grade analysis still needs a versioned illumination/terrain product aligned to a specific landing ellipse and mission epoch, uncertainty-aware hazard mapping, and independent engineering review.

## 4. Pakistan field validation — campaign is planned; no ground truth claimed

The repository's field observation ledger currently has zero observations and remains not_started. No new in-situ Pakistan field measurements have been supplied, verified or independently reviewed. This is a real-world dependency and cannot be completed by writing code or synthesizing plausible measurements.

The field campaign plan is data/field_validation/campaign_plan.json; the protocol schema is science/field_validation_protocol.json; the browser capture tool is the Field Validation Kit. The plan defines candidate station types and property-specific observations for:

1. **Chagai small salt playas:** playa-margin, transect and (only if permitted and safe) interior observations; crust and sediment texture, georeferenced photographs and environmental conditions. No resource-volume or brine claims.
2. **Hamun-i-Mashkel / Kharan Basin:** basin margin, playa surface and ephemeral channel/fan transitions; direct observations are separated from regional hydrological inference.
3. **Koh-i-Sultan:** expert-led descriptions of accessible mapped volcanic exposures and contacts. Mapped context includes tuff, agglomerate and andesitic lava; no assumed basaltic match.
4. **Hispar Glacier:** high-hazard professional glacier-team-only work, starting from safe proximal viewpoints. No glacier-surface access without a specific specialist hazard and rescue plan.

### Field evidence gate

Before any field visit: obtain land access and protected-area/environmental permissions, local security and travel clearance, current weather and hazard review, a named field lead and emergency plan, and documented instrument checks. Every observation must record WGS84 coordinates and accuracy, UTC date, observers, photo/sample identifiers, instrument IDs and calibration, method/units, uncertainty, non-observations, access/permit and safety context. Independent review needs an identified reviewer, date and review scope.

The Field Validation Kit stores data in the browser's local storage and exports JSON/CSV; it does not upload to GitHub or any server. The exported records must be reviewed and added to the repository ledger through a controlled commit. A field observation validates only the sampled property at the sampled location. It does not certify planetary equivalence, ice access, resource abundance, landing safety or rover traversability.

## 5. Data depth and evidence states

The versioned data/source_registry.json is the canonical register. Its states mean:

| State | What it means |
|---|---|
| processed | Source arrays/data were retrieved or decoded and an analysis artifact was generated |
| browse_only | Visual reconnaissance preview, not calibrated quantitative science |
| metadata_only | Catalogue/collection/granule records found; source science arrays not downloaded and decoded |
| reference_only | Published/institutional context linked, not ingested as a machine-readable layer |
| partially_processed | Some target records were processed, with explicit remaining failures or gaps |
| planned | Workflow/plan exists, but no verified product has been built |
| unavailable | Attempted source could not be retrieved or decoded |
| field_observed_unreviewed | Actual field entry exists but has not passed independent review |
| independently_reviewed | A named reviewer accepted the evidence for a stated scope |

Concrete distinctions:
- Sentinel-2 RGB quicklooks remain browse_only; visual previews are not substitutes for calibrated multispectral arrays.
- NASA CMR MODIS/MERRA records remain metadata_only until the underlying granule science files are acquired and decoded.
- NASA EPIC remains browse_only for global visual context.
- NASA POWER climatology, DEM-derived terrain metrics, LOLA/MOLA terrain products and Diviner PRP summaries have processed outputs, each with their own resolution, product semantics and known limitations.
- A link, STAC item or catalogue record does not upgrade a source to processed.

## 6. Scientific reproducibility

The build workflow runs scripts/build_reproducibility_manifest.py and writes data/provenance/reproducibility_manifest.json. It inventories and SHA-256 hashes committed repository science inputs, generated outputs, scripts, tests, workflows and documentation; records source-register context, repository commit before the manifest commit, UTC build timestamp, Python version and selected runtime package versions.

The manifest makes repository artifacts traceable at byte level. It does not prove scientific validity, independently authenticate third-party assets, or reconstruct missing historical acquisition metadata. For each source-backed product, reviewers should also inspect provider, collection/product, DOI or catalogue item/granule IDs and exact asset URLs; retrieval timestamp and data period; script path and commit, package versions and processing parameters; CRS, units, resampling, masks and valid-data thresholds; input/output hashes, coverage, failure counts and tests; licence, missingness and scientific limitations.

The quantitative report includes the manifest hash and record count where available. The manifest cannot hash its own final committed bytes because its commit ID refers to the commit preceding the manifest write.

## 7. Competitor capability translation

ANALOG-X has now translated competitor strengths into concrete, separately evidenced capabilities:
- broad candidate discovery → global GLO-90 land-tile scan and bounded downloadable Moon/Mars shortlists;
- greater data breadth → separate global DEM, land-cover, climatology and GLiM context plus the regional NASA/ESA products;
- terrain/environment scanning → multiple declared terrain feature families, spatial sampling, candidate provenance and transparent sensitivity diagnostics;
- field evidence workflow → permission-gated Pakistan campaign plan and station capture/validation kit.

The competitor comparison with source-linked reported claims is in docs/COMPETITIVE_CAPABILITY_RESPONSE.md. The competitors' reported counts and scores are their own published claims and are not independently audited by ANALOG-X.

## Release language

- Say **global terrain scan complete** only for a build with all enumerated public land tiles processed and zero tile failures.
- Say **topographic screening candidate**, not confirmed analog, when referring to a ranked window.
- Say **second-source terrain cross-check** for NASADEM, not ground truth.
- Say **GLiM generalized lithology context** for the map lookup, not field-verified geology.
- Say **field validated** only for a specific measured property/location after documented observation and independent review.
- Always preserve the explicit state for browse-only imagery and metadata-only catalogue records.
