# ANALOG-X — Operational Readiness and Validation Gates

**Status:** evidence-gate specification and research workflow. This document does not claim field deployment, independent expert approval, rover testing, landing clearance, or mission certification.

## Purpose

ANALOG-X now separates four questions that should never be compressed into one score:

1. **Discovery completeness:** did the pipeline process the declared source inventory and produce reproducible candidate records?
2. **Scientific validity:** do independent experts and independent evidence support the stated terrain/process criterion?
3. **Field utility:** can a team collect repeatable measurements at a permitted Earth site and compare them with a pre-registered protocol?
4. **Operational suitability:** does a specified vehicle or mission system meet its engineering and environmental constraints at a defined location and time?

Passing one gate does not imply passing another.

## Current evidence state

The workbench at [mission-readiness.html](../mission-readiness.html) reads committed project records and presents their scope and limitations.

| Workstream | Evidence currently committed | What remains open |
|---|---|---|
| Global terrain discovery | 26,475 / 26,475 enumerated Copernicus GLO-90 land tiles processed; 5,852,396 terrain windows evaluated; 1,200 Moon and 1,200 Mars shortlist candidates | Independent confirmation of what the ranking retrieves; source/data/feature sensitivity beyond the current diagnostics |
| ATFA | Ten curated Earth environments; nine experiment tracks; site-specific pathways and analogy breaks | External domain review of qualitative rules and site dossiers; physical measurements for individual hypotheses |
| Pakistan Earth observation | Four Sentinel-2 spectral-context profiles, browse-only RGB previews, four processed GLO-30 DSM regional profiles and NASA POWER context | Field spectra, sample mineralogy, local instrument measurements, repeat-season ground observations |
| Independent analog review | A 96-case blinded packet (48 Moon, 48 Mars) with score/rank withheld | Qualified reviewers, evidence-backed labels, reviewer agreement and sufficient spatially blocked labels |
| Pakistan field validation | Campaign plan, station designs, offline capture kit and empty observation ledger | Permissions, local security and weather review, field team, calibrated instruments, actual observations and independent checking |
| Lunar terrain and environment | Shackleton Site04 5 m LOLA (100% interpolated terrain coverage; 9.154% positive-return support), five source rasters SHA-256 verified and recomputed; historical 100 m WAC; Diviner PRP V2.0 summaries over 6,823 triangles, seven passing censoring/accounting/spatial QA checks and a 36-block / 1,000-resample spatial bootstrap; full PGDA PSR inventory and LROC companion cross-check processed (506,349 PGDA polygons; 1,421 PGDA intersections; 3 LROC intersections; union IoU 0.954261); nine-checkpoint SPICE/local-horizon pipeline implemented with one-RMS DEM sensitivity scenarios | Mission-date run awaits operator UTC interval; local model covers nine Site04 checkpoints, not the full AOI; terrain RMS error covariance/registration, Diviner thermal-model/instrument uncertainty, Atlas Data Quality code definition, communications/power/radiation, vehicle-specific route hazards and independent specialist review remain open |
| Mars terrain and high-resolution reference | Original Nili Patera MOLA profile remains 567/1,122 observed cells (50.53%); separate 1.01 m/pixel HiRISE dune DTM processed at ~10 m support and paired with 64 ppd MOLA over its own footprint (53 observed pairs); three additional Nili Patera DTM labels audited and all three footprints miss the original MOLA AOI | Find a co-located HiRISE/CTX/HRSC terrain source or preregister an AOI change; vertical datum/registration audit, uncertainty propagation, temporal dune-change sensitivity and independent review |
| Rover / mission suitability | Regional terrain descriptors and a documented list of missing engineering evidence | High-resolution co-registered hazard maps, vehicle specifications, surface mechanics, instrumented trials and qualified engineering sign-off |

The quantitative report status **diagnostic_only** is intentional. The ranking-release status **ready** refers to schema, ordering and rank-integrity checks only. It is not accuracy, field validation, analog validity or mission suitability.

## Gate A — independent scientific review

### Review scope

The first review release evaluates **terrain morphology only** for the predeclared terrain_morphology_transfer_v1 criterion. It does not validate mineralogy, chemistry, water or ice accessibility, biological potential, landing safety, rover mobility, or whole-environment equivalence.

The [independent-review.html](../independent-review.html) reviewer desk is local-first. It loads the public anonymized packet, hides shortlist IDs/ranks/scores from the reviewer interface, records a rationale and evidence references, and exports a response JSON. No response is uploaded automatically.

### Required review procedure

1. Recruit reviewers with relevant planetary geology, geomorphology, remote-sensing, field-geology or planetary-surface expertise.
2. Disclose qualifications, affiliation, conflicts and any involvement in ANALOG-X.
3. Have reviewers agree to the criterion before looking at cases.
4. Assess cases independently of ANALOG-X ranks and scores. Cite independent source records for positive or negative judgments.
5. Permit inconclusive and insufficient_evidence; do not force a binary label.
6. Keep the private case key separate from reviewers and the public repository.
7. Import only returned packets using the repository's controlled importer and local private key.
8. Review spatial-group independence and class balance before interpreting a holdout metric.

### Import and evaluation

The project owner should follow [INDEPENDENT_LABEL_VALIDATION_PROTOCOL.md](INDEPENDENT_LABEL_VALIDATION_PROTOCOL.md). In summary, from the repository root:

    python scripts/build_independent_review_pack.py --key-output "$HOME/analogx-private/independent-review-case-key.json"
    # Keep the private case key outside the repository. Send only the public packet.
    python scripts/import_independent_review_labels.py --key "$HOME/analogx-private/independent-review-case-key.json" --dry-run
    python scripts/import_independent_review_labels.py --key "$HOME/analogx-private/independent-review-case-key.json"
    python scripts/validate_analog_labels.py
    python scripts/build_quantitative_validation.py

Never commit, email to reviewers or publish the private case key. The evaluator must withhold AUC when the held-out spatial groups do not contain both labels or do not meet the configured group requirements. One review validates only the stated criterion and evidence scope.

## Gate B — Pakistan field experiments

The [field-validation.html](../field-validation.html) kit captures observations locally in the browser. The repository ledger remains empty until real, documented observations from ANALOG-X candidate sites are deliberately exported, checked and incorporated. This project-specific zero is distinct from five SUPARCO/APSCO activity types documented by public institutional sources; their raw georeferenced measurement records are not available for import.

### SUPARCO EMIS WFS data intake — completed as portal evidence

A read-only intake archived the full `emis:atmospheric_data` collection as a 2,363-feature WGS84 GeoJSON and CSV, with XSD and API QA report. Records cover 17 location labels and 139 months (one record per label per calendar month; no duplicate location-month rows), 2015-01 through 2026-07. The feature fields include date, city, point geometry and atmospheric/weather attributes. The schema does not expose station ID, instrument/sensor, method, calibration, quality flag or uncertainty; data origin is not verified. Treat it as partially processed SUPARCO atmospheric portal data, not reference-grade station validation or ANALOG-X geological field evidence.

GeoForestry's app-prefixed public APIs have also yielded national forest-cover summary statistics for 2019 and 2025, a ranked top-10 district forest-cover table, one z0 forest-cover vector tile sample and one 256×256 biomass raster tile sample. GeoForestry's app-prefixed public APIs also returned a province-filtered Balochistan forest summary, Sindh/Balochistan top-10 district tables, and administrative Chagai/Washuk district boundary polygons (3,740 and 2,797 vertices). The Balochistan summary reports 238,322.35 ha (2019) and 243,162.14 ha (2025); these are mapped summary fields, not raw field plots. These boundaries are now archived for district-level campaign mapping; they are not field-survey site outlines or GNSS records. Geo-Waterways' same-origin `/vector-api` also yielded decoded MVT samples: 161/87 Indus embankment features (z8/z9) and 5/3 Larkana exposed-settlement polygons (z8/z9). These are mapped assets, not field gauge, flood-depth or current-condition observations. The `area_sqkm` attribute is unresolved and excluded; Guddu/Swat flood tile requests exceeded the bounded retrieval cap.  The returned summary values are portal-derived statistics and map layers; no plot-level field table, classification validation split, error matrix or uncertainty was provided, so these are not independent field validation.

The 20 May 2026 glacial-lake report adds 15 identified lake IDs with up to three satellite area snapshots (6/13/18 May) and 2025 max-area comparison from a separate 84-lake inventory. The 84-lake cohort is distinct from later PDGL 130/131/115 bulletins. These are satellite-area observations, not water-level gauges or field discharge measurements.

Artifacts and limitations are described in [the SUPARCO public portal audit](SUPARCO_PUBLIC_PORTAL_AUDIT.md), [the structured inventory](../data/suparco/public_product_inventory.json), the [SUPARCO evidence workspace](../suparco-evidence.html) and the [raw field-data request register](SUPARCO_RAW_FIELD_DATA_REQUEST.md). The physical field ledger remains unchanged at zero observations.

### SUPARCO public source intake

SUPARCO's public Space4Climate summaries now provide satellite-derived context for the Hunza/Hispar cryosphere, glacial-lake status, forest disturbance, river morphology and coastal change. Its glacier portal also documents ice-core, debris-cover survey and Biafo GPR field activities. The public pages reviewed do not expose the corresponding raw field measurement tables, GNSS coordinates, UTC measurement times, instrument/calibration records, uncertainty or sample custody. These references are catalogued in [the SUPARCO audit](SUPARCO_PUBLIC_PORTAL_AUDIT.md) and [structured inventory](../data/suparco/public_product_inventory.json); they are not field-ledger records. EPA calibration context in the smog bulletin is not measurement evidence from the project's geological field sites.


### Site-specific sequence

| Priority | Candidate | First bounded experiment | Minimum independent evidence | Caution |
|---|---|---|---|---|
| 1 | Chagai small playas / Nok Kundi | Playa-margin to interior facies and crust documentation | Georeferenced transect, repeatable photo geometry, calibrated field spectra; permitted samples with laboratory mineralogy if a mineral claim is made | A remote-sensing ratio is not a salt or brine identification |
| 2 | Hamun-i-Mashkel / Kharan Basin | Basin-margin, playa and ephemeral-channel observations | Repeat-season records, station-scale sediment/facies descriptions, calibrated conductivity only if appropriately sampled | One visit cannot establish seasonal hydrology or groundwater |
| 3 | Koh-i-Sultan | Expert-led volcanic outcrop and mapped-unit checks | Qualified geological descriptions; permitted samples and petrography/XRF/XRD for material claims | Published regional context includes andesite, tuff and agglomerate; do not call it a basaltic Mars match by assumption |
| Specialist only | Hispar Glacier | Safe proximal ice/debris observation, potentially by a professional glacier team | Specialist hazard review, trained guides, rescue capability and calibrated observations | No glacier-surface access is implied; do not enter crevasse, avalanche or unstable ice terrain |

### No-fieldwork-without gate

Before any visit, obtain and document all applicable items:

- landowner or competent-authority access permission;
- protected-area, environmental and sampling clearances where applicable;
- current local security, travel and route review;
- a site-specific hazard assessment and weather check;
- named field lead, trained roles, check-in schedule, emergency contacts, communications and evacuation plan;
- instrument IDs, calibration certificates or field checks, units and uncertainty;
- station plan, consent/permission restrictions, photography and data custody procedures.

The plan is not a travel authorization. Access, security, weather and site safety must be checked with competent local authorities and qualified local partners immediately before any field activity. Any team member can stop work.

### Minimum observation record

Record immutable station and observer identifiers; `date_utc` and `measurement_time_utc` as ISO 8601 UTC timestamps ending in `Z` (`YYYY-MM-DDTHH:MM:SS.sssZ`); WGS84 coordinate and accuracy; coordinate method; original photo IDs and bearings; observed properties; instrument make/model/serial; calibration or field-check record; measurement method, units, repeats and uncertainty; sample ID and custody where authorized; permissions; access constraints; safety observations; and non-observations. The form uses the station capture time as the initial instrument-reading batch time; record separate timestamps for later repeats in their method records. Date-only values are insufficient. Never infer a missing measurement time from the device clock or export time. Separate direct observation from interpretation. Preserve original instrument exports and photos.

A field observation validates only the property and station actually observed. It does not establish planetary equivalence or rover safety.

## Gate C — terrain hazard screening and rover suitability

### What current terrain data supports

- Earth: Copernicus GLO-30 **DSM** source data are aggregated to approximately 925 m cells for regional comparison over approximately 29.6 km windows.
- Mars: the selected Nili Patera MOLA window has approximately 925 m cells, but only 50.53% observed-cell coverage and 87 complete 3×3 neighborhoods. A separate University of Arizona HiRISE stereo DTM titled “Topography of Moving Dunes in Nili Patera” is catalogued at a published map scale of 1.01 m/pixel. A capped read of the embedded PDS label (256 KiB of the approximately 430 MB file) returned complete latitude/longitude bounds and confirms **no bounding-box intersection** with the original MOLA AOI: the DTM's westernmost longitude is 67.26487883°E, east of the MOLA AOI's 67.25614307°E eastern edge. The DTM is an adjacent dune-field reference and must not be treated as co-located with the original MOLA comparison AOI. The separate local nested study is complete: full 430,063,620-byte DTM and matching MOLA source files were size-checked and hashed; the DTM was decoded at 1.0114 m/pixel; ~10 m terrain descriptors and 53 paired observed MOLA cells were generated. The local comparison reports +2.6712 m bias, 7.1991 m MAE and 9.2615 m RMSE. These differences remain sensitive to vertical reference, spatial support, source registration, MOLA sampling and epoch changes in the dune field; no independent control-point validation has been made. The 53 paired cells have median 3 MOLA observations (range 1–7); applying a ≥5-return threshold leaves 13 paired cells and RMSE 7.9391 m. This is a changed, smaller sample, not a more accurate error estimate.
- Moon: Shackleton Site04 has a separate 5 m LOLA product summary. Its slope P90 is approximately 33.16 degrees; 51.02% of reported pixels exceed 20 degrees; P90 3×3 local relief over a 15 m footprint is approximately 8.61 m. Interpolated coverage and positive direct-return support are different measures (100% versus 9.154%).

These metrics show why spatial support and source-quality indicators must be visible. They are not a universal hazard scale, a pass/fail slope threshold, or a certification.

### Minimum additional evidence for a rover traverse claim

1. A precisely bounded route and high-resolution, co-registered terrain surface at a scale appropriate to the vehicle and obstacles.
2. Explicit no-data, uncertainty, illumination and image-registration layers.
3. Boulder, crater, scarp, slope, roughness and obstacle mapping with stated detection limits.
4. Surface material and geotechnical properties: grain-size distribution, cohesion, bearing strength, sinkage and traction, with method and uncertainty.
5. The actual rover/UGV model and engineering envelope: mass, wheel geometry, clearance, suspension, power, thermal limits, steering and permitted attitude/slope/step limits.
6. Instrumented trials recording route, position, wheel slip, sinkage, tilt, energy, communication, operator interventions and failures.
7. A blind comparison of predicted versus observed route outcomes and an independent engineering review.

Do not convert generic slope thresholds, Earth UGV performance or visual similarity into lunar/Martian safety claims. A terrestrial trial tests a procedure under terrestrial gravity, atmosphere, soil and vehicle dynamics; the transfer boundary must remain explicit.

### Lunar south-pole evidence available and still needed

ANALOG-X now includes more than terrain context for the Shackleton study window:

- **LOLA Site04, 5 m:** 3,200 × 3,200 terrain pixels across five source GeoTIFFs. Full-file ingestion, SHA-256 checks, local full-raster reads, common-grid checks and metric-by-metric independent recomputation pass in CI. Interpolated elevation coverage is 100%, while positive direct-return support is 9.154%; these are distinct quality measures.
- **LROC WAC, 100 m:** historical time-weighted and percentage-based illumination-frequency products. In the time-weighted layer, mean illumination frequency is 24.86% and 60.62% of valid pixels are at or below 5%; the percentage-based sensitivity layer reports a 25.97% mean and 58.65% at or below 5%.
- **Diviner PRP V2.0:** model-derived annual average temperature at 2 cm (median 103.786 K) and annual maximum surface temperature (median 238.568 K), summarised over 6,823 Shackleton-window triangles. Ice-stability-depth values are QA-limited: 2,812 valid depth values, 2,514 values censored beyond 2.8738 m, and 1,497 invalid or unreadable records.

The WAC layers describe historical observations from 15 February 2010 to 5 February 2011; they are not a mission-date illumination forecast. The ≤5% WAC threshold is a low-illumination screening proxy, not a formal permanently shadowed region (PSR) boundary. Diviner PRP is a historical model-derived product based on the first year of LRO mapping observations (2010–2011), not an in-situ ice measurement. A modelled stability depth does not establish ice concentration, thickness, purity, accessibility or reserves.

The full NASA PGDA `LPSR_80S_20MPP_ADJ` vector source was processed in its delivered lunar polar-stereographic CRS. All 506,349 features were read; all 506,349 source DBF `gid` values were present and unique; 10 invalid geometries were repaired; 1,421 polygons have positive-area intersections with the analyst-defined 29.6 km Shackleton study window. The unioned intersection is 252.119252 km² in the source projected map plane, not a geodesic surface-area estimate. This supersedes the earlier >1 km² subset result (5/1,531; 245.159114 km²). The full vector source covers 80°S–90°S but does not represent PSRs north of 80°S. The processor hashes the `.SHP/.SHX/.DBF/.PRJ` sidecars and preserves DBF `gid`, `name` and `area_km2` separately from computed projected geometry area. It repairs invalid geometries with `.buffer(0)` and records the count. This is mapped shadow geometry, not an ice detection. The LROC Shackleton Atlas entry is documented in the metadata audit: its record ID and 65% coverage field are captured, but the public pages inspected do not define the numeric Data Quality code 1; independent lunar-cartography review remains open. The date-parameterized NAIF SPICE + Site04 5 m local-horizon workflow is implemented with checksum-pinned kernels, spherical-curvature-corrected horizons and deterministic opposing one-RMS terrain perturbation scenarios. No mission-specific forecast is generated until an operator supplies the actual UTC interval. The model covers nine Site04 checkpoints rather than the full AOI; RMS error correlation and registration uncertainty, Diviner thermal-model/instrument uncertainty, communications and power visibility, radiation exposure, vehicle/lander constraints and route-specific hazard mapping remain open. No accessible-ice, safe-landing, rover-safety or permanent-base claim is made by ANALOG-X.

## Gate D — operational rehearsal utility

A future controlled test should compare three selection methods under the same task definition:

- a conventional expert-selected site;
- a baseline imagery / terrain shortlist;
- an ANALOG-X-selected candidate.

Pre-register the task, instrument, operators, repeat count, reference standard, outcome measure and acceptance criterion before the experiment. Blind the outcome assessor to the selection method where feasible. Suitable outcomes include boundary mapping error, classification confusion matrix, GNSS / mapping RMSE, usable sample yield, repeatability, elapsed task time, instrument uptime, route-prediction error, wheel slip, sinkage and energy. Do not choose thresholds after seeing the results.

## Release language

Use these precise states:

- **Processed:** source payload received and transformed with a traceable method.
- **Screened:** a candidate or region has passed stated data-quality and feature filters.
- **Prepared for external review:** a blinded packet and protocol exist, but no reviewer decision is implied.
- **Field planned:** station design and prerequisites exist; no observation is implied.
- **Field observed, unreviewed:** a real observation has been supplied, but independent review is incomplete.
- **Independently reviewed:** a named reviewer has checked the stated observation or criterion and scope.
- **Operationally tested:** a specified instrument/vehicle completed a documented test; this still does not confer lunar/Martian safety certification.

The public workbench is an evidence ledger, not a self-certification interface.


## Next phase — mission-operational demonstration

This is a future phase, not a completed result. Once current data engineering, source QA, independent scientific review and permitted Earth field observations are completed, test whether the system changes an operational decision. Define the target rover/UGV and engineering envelope; preregister measurable route/experiment hypotheses; collect co-located high-resolution terrain and geotechnical observations; run repeatable instrumented traverse/field experiments; compare predictions with blind outcomes; and obtain independent engineering and planetary-science review. Metrics should include mapping error, route-prediction error, wheel slip, sinkage, traction, energy, task completion and repeatability. No safe-route or mission-suitability claim should be made until this evidence exists.
