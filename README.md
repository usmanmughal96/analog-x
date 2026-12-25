<div align="center">

<a href="https://www.spaceappschallenge.org/brand/" target="_blank" rel="noopener">
  <img src="https://assets.spaceappschallenge.org/media/images/Space_Apps_Logo_Color_and_Black.width-580.png" alt="Official NASA Space Apps Challenge logo" width="190">
</a>

# ANALOG-X

### From Mars-like places to testable mission rehearsals.

**An evidence-first Earth–Moon–Mars analog research and field-operations platform.**

Built for the **NASA Space Apps Challenge 2026** · **Global Nominee** · participant project · **Team X Æ A-Xii**

[![NASA Space Apps 2026 Global Nominee](https://img.shields.io/badge/NASA%20Space%20Apps-2026%20Global%20Nominee-175A9B?style=for-the-badge)](https://www.spaceappschallenge.org/2026/)
[![GitHub Pages](https://github.com/usmanmughal96/analog-x/actions/workflows/pages.yml/badge.svg?branch=main)](https://github.com/usmanmughal96/analog-x/actions/workflows/pages.yml)
[![Production API health](https://github.com/usmanmughal96/analog-x/actions/workflows/api-health-monitor.yml/badge.svg?branch=main)](https://github.com/usmanmughal96/analog-x/actions/workflows/api-health-monitor.yml)
[![MIT License](https://img.shields.io/badge/License-MIT-2E8B76.svg)](LICENSE)

[**Launch the live console**](https://usmanmughal96.github.io/analog-x/) · [**Watch the 7-slide demo**](https://usmanmughal96.github.io/analog-x/demo.html) · [Explore the source](https://github.com/usmanmughal96/analog-x)

</div>

---

> **The question is not whether a place looks like Mars.**
>
> **Which mission task can we rehearse there, what evidence supports it, where does transfer fail, and what should we measure next?**

ANALOG-X is an evidence-first Earth–Moon–Mars research and field-planning platform. It combines a reproducible global terrain search, environmental screening, selected planetary product QA, public Earth-process datasets, and task-specific experiment planning. The result is not a single “similarity score”: it is an inspectable chain from source data to a candidate research task, its failure boundary, and the next observation needed.

**Judge route:** [Watch the seven-slide demo](https://usmanmughal96.github.io/analog-x/demo.html) · [Open the live platform](https://usmanmughal96.github.io/analog-x/) · [Read the judge quick start](docs/JUDGE_QUICK_START_2026-12-16.md) · [External field and multi-scale terrain evidence](docs/EXTERNAL_GROUND_REFERENCE_DATA.md).

## Executive readout

### What ANALOG-X delivers

| Research stage | Current evidence |
|---|---:|
| Global Earth terrain search | **26,475 / 26,475** Copernicus GLO-90 land tiles processed across 24 shards |
| Search scale | **5,852,396** terrain windows evaluated |
| Target-specific comparison | **1,200 Moon + 1,200 Mars** shortlist candidates |
| Environmental context | **2,391 / 2,400** retained-candidate land-cover records enriched |
| Staged screen | **62** exposed-surface leads; **57** pass a coarse NASA POWER climate proxy |
| Earth-process evidence | **5 CC0 releases · 18 checksummed CSVs**; 751 flux, 219 moisture and 1,711 wind records; 45 PAAD centres across 12 countries |
| Source traceability | **57 sources → 111 / 111 present artifact paths → 153 declared provenance links** |
| Antarctic field references | **3 USAP-DC datasets · CC BY 4.0** | Soil temperature/moisture/conductivity, water geochemistry and soil aluminium; metadata verified, raw files not ingested |
| Research planning | **10 curated Earth environments · 41 experiment pathways · 9 task tracks** |
| Mission sustainability | **15 NASA OSDR studies · 2,394 verified file references · 20 processed files** plus a bounded OSD-772 paper synthesis |

The screen narrows a research set; it does not certify planetary analogues. The 57 climate-proxy survivors are candidate leads, not validated analogues. Land-cover exclusions are heuristic triage outcomes, not false labels or model error. The data limitations, unresolved rows, uncertainty and scale boundaries are preserved in the detailed audit below.

### Four Pakistan field-rehearsal leads

| Research environment | Rehearsal task | Evidence that would strengthen the case |
|---|---|---|
| **Chagai small salt playas** | Evaporite / playa facies mapping and satellite-to-ground spectral sampling | GNSS-linked facies, VNIR/SWIR spectra, grain size, XRD/XRF mineralogy and wet/dry repeat observations |
| **Hamun-i-Mashkel** | Closed-basin, ephemeral-water and wet/dry sediment process mapping | GNSS elevation transects, mapped shoreline / sediment facies, field moisture and repeat hydrological observations |
| **Koh-i-Sultan** | Volcanic landform / alteration mapping and sample-provenance workflow | Authorised outcrop observations, GNSS-linked rock spectra, petrography and laboratory chemistry |
| **Hispar Glacier** | Cryosphere and ice/debris remote-sensing methods | Repeat GNSS-controlled terminus / debris observations, debris-thickness transects, surface temperature and calibrated imagery |

These make the platform operationally legible: a reviewer can see what a team would do at each environment, what it would measure and which claims remain out of scope. They are desk-evidence candidate areas—not completed field campaigns, surveyed boundaries or confirmed planetary analogues.

### Why the primary award categories fit

**Best Use of Science** is supported by a staged, target-specific discovery and environmental screen; explicit treatment of unresolved evidence; Moon/Mars product QA; reproducible Earth-process comparisons; and 41 experiment pathways with task-specific transfer limits and next measurements.

**Best Use of Data** is supported by multi-source Earth, lunar and Martian integration; versioned source metadata; checksums and reproducibility reports; 111 present artifact paths; the external USGS/USAP ground-reference inventory; and clear source, unit, resolution, coverage and QA boundaries. The evidence graph deliberately has no inferred claim-support relationships.

**What is internally closed:** committed input inventory, candidate-list integrity, current source-to-artifact accounting, the selected environmental-screen bookkeeping, reproducible within-study USGS analyses, selected OSDR inventories and processed-table summaries, and automated app/data contracts.

**What is not closed by software:** independent external reviewer decisions, project-collected field measurements, qualified biological review, and an independent spatial holdout for analogue accuracy. The field ledger contains **0 project-specific observations**; **96** blind terrain cases and **41** ATFA cases have **0 returned expert decisions**. Reviewer invitations remain blocked until the project owner completes the real data-handling notice. No AUC, field-validation or independent analogue-accuracy claim is made. See the [Primary Awards Closeout Audit](docs/PRIMARY_AWARDS_CLOSEOUT_AUDIT_2026-12-16.md) for the closed / partial / open ledger.

### NASA OSDR — mission sustainability and space biology

The [Biological Mission Analogs module](https://usmanmughal96.github.io/analog-x/biological-analogs.html) maps **15 selected NASA OSDR studies** spanning returned Apollo lunar fines, lunar-regolith simulants, ISS crop / microbiome / XROOTS systems, the EDEN ISS Antarctic greenhouse, plant stress and precision-health models. The selected inventories contain **2,394 / 2,394 verified file references**. A bounded subset of **20 openly accessible processed files (11,888,783 bytes)** from OSD-750, OSD-767 and OSD-1018 is SHA-256 verified and descriptively profiled.

ANALOG-X reaggregates **27 OSD-750 potato harvest rows** across six Adkins/LMS-1E × 0/15/30% vermicompost groups, publishes a 36-record OSD-767 flight/ground × light × tissue design crosswalk, and profiles an 80-row OSD-1018 rat balance-beam table. These are descriptive, study-specific outputs—not new significance tests, differential-expression results or cross-study meta-analysis.

**New ISS crop evidence — OSD-772 / PH-04:** the peer-reviewed paper reports **26 edible chile peppers after a 137-day ISS grow-out**. It reports fruit microbial counts from below detection to **111 CFU/g** on one pepper, no detections in the foodborne-pathogen panel screened, and **13 identified genera plus one unidentified group** as possible core-microbiome members (4.5% of the community). The paper also reports higher alpha diversity in root-associated/rhizosphere and substrate compartments, while Bray–Curtis PCoA groupings explain less than half of observed similarity—supporting compartment-specific crop-habitat sampling. ANALOG-X summarizes the paper; it does **not** reprocess the study's **218 raw FASTQ files**. The experiment had no simultaneous ground control and used sterilized arcillite—not lunar or Martian regolith—so this informs habitat microbial-monitoring and food-safety design, not lunar/Mars crop viability or a causal microgravity effect. Sources: [NASA OSDR OSD-772](https://osdr.nasa.gov/bio/repo/data/studies/OSD-772) · [Khodadad et al. (2026)](https://pmc.ncbi.nlm.nih.gov/articles/PMC13096386/).

OSDR is a separate mission-sustainability evidence layer. It does **not** enter terrain rankings, candidate labels or ATFA scores. The [machine-readable analysis](data/biology/osdr_lunar_potato_analysis.json), [methods and gap register](docs/OSDR_BIOLOGICAL_ANALOGS.md) and [study registry](data/biology/osdr_study_registry.json) preserve provenance and limitations. NASA's separate [Data to Discovery challenge](https://osdr.datatodiscoverychallenge.com/) lists a **23 February 2027** proposal deadline and a **$380,000 prize pool**; this is a future research pathway, not a claim of application, selection or eligibility.

**Reviewer materials:** [seven-slide demo](https://usmanmughal96.github.io/analog-x/demo.html) · [live platform](https://usmanmughal96.github.io/analog-x/) · [full primary-award audit](docs/PRIMARY_AWARDS_CLOSEOUT_AUDIT_2026-12-16.md) · [OSDR methods](docs/OSDR_BIOLOGICAL_ANALOGS.md) · [award alignment](award-readiness.html).

### Environmental screening: terrain leads become testable research candidates

The completed Copernicus GLO-90 inventory processed **26,475 / 26,475 land tiles** and evaluated **5,852,396 terrain windows**, retaining 1,200 candidates per target. The latest committed environmental-screen build (generated 2 December 2026) processed **2,391 / 2,400 retained candidate windows (99.625%)** with the 2023 Impact Observatory / Esri land-cover layer. The remaining nine have no usable land-cover record; cloud-obscured and low-validity observations are tracked separately as unresolved, not treated as failures.

| Target | Land cover processed | Surface assessed | Surface-screen leads | Surface exclusions | Surface unresolved | NASA POWER proxy passes | Proxy exclusions |
|---|---:|---:|---:|---:|---:|---:|---:|
| Moon | **1,195 / 1,200 (99.6%)** | 1,140 | **26** | 1,114 | 60 | **22** | 4 |
| Mars | **1,196 / 1,200 (99.7%)** | 1,195 | **36** | 1,159 | 5 | **35** | 1 |

**The central result:** within the surface-assessed shortlist, **1,114 / 1,140 Moon windows (97.7%)** and **1,159 / 1,195 Mars windows (97.0%)** fail the current exposed-surface screen. These are heuristic screening exclusions, not proof that the windows are false analogs or that the model has 97–98% error. The screen assesses bare ground, rangeland, snow/ice, cloud and other land-cover fractions. It does not test geology, mineralogy, subsurface ice, dust flux, trafficability or field truth.

Across the two targets, 62 candidates pass the land-cover screen. All **62 / 62** received NASA POWER climatology context: **57 pass** the precipitation/humidity proxy and **5 fail** it; none remains climate-pending and no POWER request failed. The unresolved surface rows comprise **55 cloud-obscured**, **9 without usable land-cover records**, and **1 below the valid-pixel threshold** (65 total). Missing or cloud-obscured rows are not counted as environmental failures.

**Terrain profile of the climate-proxy survivors:** among the 22 Moon candidates, the median candidate median slope is **13.52°**, median P90 slope **22.87°**, and median P90 local relief **947 m**. Among the 35 Mars candidates, the corresponding medians are **1.36°**, **2.27°** and **94.5 m**. These are regional GLO-90 descriptors at about **925 m analysis support**; they do not assess rover-scale hazards, route safety or mission suitability.

**Pakistan proximity finding (candidate centres, not field observations):** the 35 Mars proxy-pass windows include three centres within **153.4 km** of the curated Koh-i-Sultan reference point (nearest **19.9 km**, climate-screen rank 29 and original terrain rank 1,011). The nearest Mars proxy-pass centres are **60.5 km** from the Chagai small-playas reference and **102.3 km** from Hamun-i-Mashkel. The two nearest Moon proxy-pass centres to Hispar Glacier are about **238.3 km** and **270.4 km** away. These are regional follow-up leads, not site intersections or field matches.

NASA POWER processed **256 / 256 candidate-point requests**: the original top-100 terrain candidates per target plus all observed surface-screen survivors, deduplicated by candidate ID. Meteorological parameters use a **0.5° × 0.625°** source grid, so multiple 5.55 km candidate windows can share a climate cell. These requests are contextual enrichment, not 256 independent window-scale observations. The environmental screen filters only the retained 1,200-candidate shortlists; it is **not** a surface/climate scan of all 5.85 million terrain windows.

**Independent climate-source sensitivity check:** the repository now includes a guarded ERA5 comparison design for **all five** NASA POWER climate-proxy exclusions plus four systematic pass controls for each target (13 candidate-window centres). It uses ERA5 daily precipitation, mean 2-m relative humidity and mean 2-m air temperature over the matching 2001–2025 period, with native 0.25° (~25 km) grid support and no elevation downscaling. The output is only counted as processed after all 13 records meet the 99.5% daily-coverage gate. Until the main-branch workflow publishes a `processed_diagnostic_only` report, this remains an implemented retrieval pipeline rather than a completed new evidence result. It is a source-sensitivity diagnostic—not ground truth, analogue validation or a reason to overwrite the NASA POWER screen. See the [method and interpretation limits](docs/ERA5_CLIMATE_CROSSCHECK.md) and [retrieval code](scripts/crosscheck_era5_climate.py). A machine-readable output will be linked here only after a complete 13/13 retrieval passes the coverage gate.

### External aeolian reference check: USGS PAAD

The committed USGS Planetary Aeolian Analog Database (PAAD) core-attributes CSV contains **45 dune-field reference sites across 12 countries**, with 45 valid representative centre coordinates and a recorded SHA-256. A reproducible centre-to-centre proximity audit compares those points against the stored Mars shortlist and its environmental subsets:

| Mars candidate set | Median nearest PAAD-centre distance | Nearest PAAD centre | PAAD centres within 5.55 km |
|---|---:|---:|---:|
| 1,200 terrain shortlist | **179.53 km** | **19.38 km** | 0 |
| 36 surface-screen survivors | **4,309.71 km** | **112.09 km** | 0 |
| 35 climate-proxy passes | **9,529.39 km** | **112.09 km** | 0 |

This is a **reference-proximity diagnostic**, not a validation score. PAAD is specific to aeolian processes; a dune field is not automatically a positive label for a Nili Patera terrain screen. PAAD centre points are not field polygons, and a nearest-centre distance does not establish window intersection or process equivalence. No labels, AUC, precision or recall are inferred. See the [full PAAD proximity audit](docs/PAAD_CANDIDATE_PROXIMITY_AUDIT.md) and [machine-readable results](data/validation/paad_candidate_proximity_audit.json).

### USGS aeolian process evidence: from catalogue points to measurable experiments

A second USGS evidence stream now preserves **18 source CSVs from five CC0 releases**. The descriptive audit covers **751 Colorado Plateau flux records** (all 81 flux PlotIDs matched plot metadata), **40 Lees Ferry threshold records**, **219 moisture transects**, **1,711 wind records**, **24 DSM and 61 non-empty TLS topographic-change intervals**, and Las Vegas Formation particle-size, mineralogy and geochemistry tables. All 46 detailed grain-size distributions pass the ±1 percentage-point sum-to-100 QA check across 51 bins.

**New process-level finding (USGS Lees Ferry, 2021):** a paired-location diagnostic links the empirical `PI-SWERL_u*t` field to moisture at the same published NAD83 coordinates, rather than treating day-suffixed `Location_ID` values as different places. At the eight Sandbar coordinates, both the moisture field and empirical PI-SWERL threshold declined from Day 1 to Day 4 at all eight locations. At the four Dunefield coordinates, moisture increased from Day 0 to Day 2 at all four locations; empirical threshold declined at three and increased at one. The setting groups have different endpoint windows and are reported separately. Values remain in source-native units; theoretical Fécan/Bagnold/Shao–Lu columns are excluded from the empirical comparison. This reproduces a within-campaign descriptive pattern, not a causal estimate or an Earth–Mars validation. See the [paired diagnostic report](docs/USGS_AEOLIAN_PROCESS_REFERENCE_ANALYSIS.md#paired-location-dry-down-diagnostic), [USGS source release](https://doi.org/10.5066/P91WBUYO) and [study publication](https://doi.org/10.1029/2022JF006816).



**All-days longitudinal check (7 December 2026):** a companion analysis now uses every valid paired day at each coordinate location and estimates a per-location Theil–Sen slope rather than relying only on first-to-last endpoints. The 8 Sandbar locations have decreasing moisture and empirical PI-SWERL threshold trends (8/8 each) across four paired days per location. The 4 Dunefield locations have increasing moisture trends (4/4) across only two paired days per location, while empirical threshold trends decrease at 3/4. Median per-location slopes are -1.711684 source % by volume/day-index and -0.137127 m s-1/day-index for Sandbar; +1.082226 source % by volume/day-index and -0.011979 m s-1/day-index for Dunefield. Leave-one-location-out ranges preserve the sign of each setting's median trend, but are sensitivity ranges, not confidence intervals. This remains one small, spatially clustered 2021 campaign and cannot establish causation, Mars transferability or candidate-site validation. See [the reproducible longitudinal report](data/validation/lees_ferry_longitudinal_response.json), [analysis script](scripts/analyze_lees_ferry_longitudinal_response.py) and [regression workflow](.github/workflows/lees-ferry-longitudinal-regression.yml).

**New field-mapped Earth process reference (Grand Canyon, 2026 USGS releases):** a bounded intake now audits the 58-dunefield environmental predictor table ([USGS DOI 10.5066/P14VEMDV](https://doi.org/10.5066/P14VEMDV)) and the separate 24-dunefield topography / land-cover release ([USGS DOI 10.5066/P133VS88](https://doi.org/10.5066/P133VS88)). The source XML defines T3 as 2013–2021. Across 23 sites with both active- and inactive-sand values, active-sand total vertical change (Ztot) is higher at 22/23 sites; the median paired difference is 3.752 mm yr−1. The median active/inactive ratio is 4.664 across 21 pairs with a positive inactive denominator; two zero-denominator pairs remain in the paired count but are excluded from the ratio. Active-sand net change (Znet) is more negative at 20/23 paired sites, with a median paired difference of −1.781 mm yr−1. Published means reproduce as 6.558 vs 1.506 mm yr−1 for Ztot and −1.985 vs 0.046 mm yr−1 for Znet.

This is a **within-study Earth-data reproduction**, not an independent analog validation. Ztot is total vertical surface change (deposition plus erosion), not direct aeolian mass flux; runoff and other geomorphic agents can contribute. The separate 58-site and 24-site source products are not crosswalked by assumption. Their metadata confirms different river-chainage origins: the 58-site table's `TENTH_MILE` is in river miles from the Lees Ferry gage, while the 24-site table's `KM` is in kilometers downstream from Glen Canyon Dam. Raw values cannot be joined directly. A USGS 2024 river-mile-system release places Glen Canyon Dam at RM −15.85 relative to Lees Ferry RM 0 ([DOI 10.5066/P9L1XEZO](https://doi.org/10.5066/P9L1XEZO)); the audit uses that tie point to normalize `KM` as `Lees_Ferry_RM = KM / 1.609344 − 15.85`. For the 24 topographic sites, nearest-reference chainage separations are 0.027–6.233 river miles (median 1.013); the second-nearest-minus-nearest margin is 0.007–14.877 miles (median 0.400). Only 19 distinct environmental references are nearest to the 24 topographic records; four nearest references are reused across multiple topographic sites, affecting nine records. Two topographic records also share the same source-recorded `KM` value (220.4 km). These are chainage-screen ambiguity indicators, not site matches. This is one-dimensional chainage proximity only: **zero site-identity matches are asserted**. The audit now records both nearest candidates, their difference margin and reference-reuse counts per site. The topographic metadata gives `KM` a 0.1 km resolution (0.0621 miles); the environmental FGDC metadata supplies no `TENTH_MILE` `attrmres`. Two sites (Site_No 3 and 8) have nearest-versus-second-nearest margins at or below one converted `KM` reporting increment. This is a resolution-scale ambiguity flag only, not a positional-error estimate or confidence interval; computed differences are not positional-error estimates. The report preserves both original fields, units, ranges, source definitions and the conversion provenance; it permits normalized chainage comparison but still blocks raw numeric joins and any `DunefieldI`–`Site_No` identity join until centerline compatibility, source footprints and spatial correspondence are independently checked. The 2021 polygon archive contains 331 features in EPSG:6404. The machine-readable audit now lists all 78 raw ring self-intersections by zero-based source feature index, one-based shapefile record number, `SiteNo`, `Class`, `Zone` and raw validity reason. It also lists all 23 cross-class overlap pairs by both source record numbers, classes, zone and overlap area after in-memory diagnostic repair. Invalid features are concentrated at sites 2 (12), 4 (11), 6 (11), 7 (8), and 1 and 5 (7 each); overlap pairs occur at sites 1 (3), 3 (7) and 5 (13). The source shapefile has no persistent feature-ID field, so record numbers refer only to row order in this exact source release. The CSV sidecar row-order comparison is recorded separately and passes for this intake. The machine-readable audit report now uses schema version `1.4.0`, adding feature-level invalid-geometry and overlap-pair ledgers, land-cover semantics checks, and field-to-paper comparisons for inactive-sand cover and River KM. That audit identifies a source-definition mismatch: the shapefile `InactiveSand` domain says vegetation/biocrust cover is **20% or more**, while the tabular definition says **greater than 20%** and no visible aeolian-transport indicators. The peer-reviewed mapping method is multi-criterion: the mapped area had a dominant sand substrate, with inactivity supported by one or more cues such as vegetation/biocrust above 20%, dune morphology without recent transport indicators, or sand surrounding active patches; active mapping also used dune morphology and/or observed recent transport evidence. A cover threshold alone is not the full rule ([Caster et al., 2026](https://doi.org/10.1029/2025JF009087)). The `Dune_Inact_Cover` field is the share of the whole dunefield mapped inactive, not polygon-level vegetation/biocrust cover; its 24 site values range from 0% to 79.48%, with none exactly 20%, but this does **not** resolve the polygon boundary. The 24 source values independently reproduce the paper's Table 1 `Inactive sand cover (%)` column to its one-decimal precision: all 24 sites are within 0.05 percentage points of the published value (maximum absolute difference 0.05 pp). This confirms the site-level field-to-paper correspondence, not polygon-level class thresholds ([Caster et al., 2026, Table 1](https://doi.org/10.1029/2025JF009087)). The same Table 1 lists integer River KM values downstream from Glen Canyon Dam. The source FGDC `KM` field has the same stated origin and is reported to 0.1 km, but only 22/24 sites fall within 0.55 km of the paper's integer values. Site 13 differs by 0.6 km and Site 16 by 1.8 km. The source assigns 220.4 km to both Sites 12 and 13, while Table 1 lists 220 and 221 km. These are source-to-paper consistency flags, not silently corrected values or evidence of which source is wrong; the audit preserves all 24 comparisons and still makes no site-identity crosswalk. Source classes remain unchanged pending source-author clarification. No source polygons are rewritten, no candidate-window intersections are made, and no labels or Mars-transfer claims are created. See [Grand Canyon intake and geometry/measurement gates](docs/AEOLIAN_PROCESS_BENCHMARK_DESIGN.md#grand-canyon-external-process-reference-bounded-first-intake) and the [peer-reviewed process study](https://doi.org/10.1029/2025JF009087).

These sources support experiment planning and process-specific review; they are not ANALOG-X field measurements or automatic planetary truth labels. Units are not inferred from column names, and mixed aeolian/groundwater-discharge context is retained. The next benchmark gates remain source-backed study footprints and CRS definitions, reviewed variable units and measurement semantics, and an independently pre-registered Mars process task with expert decisions. The full protocol is in [Aeolian Process Benchmark Design](docs/AEOLIAN_PROCESS_BENCHMARK_DESIGN.md). For current public-project comparisons, see [Competitive Benchmark — 5 December 2026](docs/COMPETITIVE_BENCHMARK_2026-12-05.md).

### Antarctic field references: metadata verified, raw payloads not ingested

Three further public USAP Data Center datasets extend the cold-desert field-method reference:

- **Soil sensor time series — [DOI 10.15784/602028](https://doi.org/10.15784/602028):** soil temperature, moisture and electrical conductivity at 0, 10, 20 and 30 cm in seasonally wetted water tracks and adjacent dry inter-track soils across Taylor, Wright and Beacon Valleys. The listed observation period is 18 December 2022–19 January 2025, with 2-minute summer and hourly winter cadence.
- **Surface-water geochemistry — [DOI 10.15784/601703](https://doi.org/10.15784/601703):** major-ion measurements by ion chromatography from snow/ice melt, streams, water-track groundwater, ponds and lakes.
- **Taylor Valley soil aluminium — [DOI 10.15784/601946](https://doi.org/10.15784/601946):** wetland and dry inter-track soil samples from 0–40 cm, collected in 2022–2023; the published method uses acid extraction and Aluminon photometry.

The three records state **CC BY 4.0** and expose file listings and provider-reported MD5 values. Their download interface requires reCAPTCHA, so ANALOG-X has verified metadata only: the raw files have **not** been downloaded, checked against those MD5 values, decoded or analysed. They are external reference studies—not Pakistan candidate-site observations, independent reviewer decisions or planetary analogue labels. See the [dataset-by-dataset register](docs/EXTERNAL_GROUND_REFERENCE_DATA.md) and [machine-readable inventory](data/validation/external_ground_reference_inventory.json).

### Ranking sensitivity: a valid order is not a stable analog verdict

The release passes its **data-integrity contract**: 1,200 unique candidates per target, sequential core ranks and a complete, failure-free GLO-90 inventory. A separate diagnostic compares the two terrain descriptor families over those same retained candidates. Their agreement is very weak: Moon Spearman ρ = **0.0291** (top-25 overlap **1/25**; top-100 overlap **11/100**); Mars ρ = **−0.0146** (top-25 overlap **1/25**; top-100 overlap **5/100**). The secondary family is calculated from the same DEM, so this is an internal metric-family disagreement—not an independent validation test.

A different test perturbs one core feature weight at a time (0.5×, 2× or excluded), while retaining the other feature factors. Across the ten scenarios per target, top-25 overlap with the published core order ranges from **1–25** (Moon; median 20) and **3–25** (Mars; median 17.5). This indicates the primary top set can also move under reasonable weighting choices, even though the underlying formula is reproduced and the release order is structurally valid.

**Interpretation:** keep the core-only order explicit, expose both descriptor families and the sensitivity diagnostics, and avoid a blended “consensus” score until weights are independently justified and task-specific labels exist. Neither stability test measures planetary analog accuracy, geology, field truth or mission suitability. See the [live Global Discovery diagnostics](global-discovery.html#rankEvidence) and [full quantitative report](data/validation/quantitative_validation.json).

[Inspect the machine-readable screening results](data/global_discovery/environmental_screen.json) · [Read the method and limitations](docs/GLOBAL_DISCOVERY_AND_VALIDATION.md#environmental-first-shortlist-screen).
  
## Explore the platform

| Workspace | What you can inspect |
|---|---|
| [Evidence Operations Console](https://usmanmughal96.github.io/analog-x/) | Interactive Pakistan map, climate, satellite previews, terrain, Agent Bay and evidence status |
| [Seven-slide demo](https://usmanmughal96.github.io/analog-x/demo.html) | Project story, scientific evidence and validation boundaries |
| [ATFA Science Module](https://usmanmughal96.github.io/analog-x/transferability.html) / [Machine-readable ten-site transferability pack](data/transferability/transferability.json) | Ten Earth site profiles, two planetary targets and nine experiment tracks; qualitative transfer / break / next-measurement guidance, not a validation score |
| [Planetary archive discovery](data/planetary/archive_discovery.json) | Spatially bounded PDS Geosciences ODE and USGS HiRISE metadata for MOLA, LOLA, Diviner and Nili Patera |
| [ATFA transferability science pack](data/transferability/transferability.json) | Ten Earth profiles, Moon/Mars reference contexts and nine experiment tracks; qualitative task-level transfer conditions and next measurements, not validated transfer scores |
| [Nili Patera HiRISE DTM reference](https://www.uahirise.org/dtm/dtm.php?ID=ESP_017762_1890) | Full 1.01 m/pixel moving-dune raster processed as a separate local study; its footprint does not intersect the original MOLA AOI |
| [Nili Patera HiRISE footprint audit](data/validation/nili_patera_hirise_dtm_catalog_audit.json) | Three additional DTM PDS labels read; all three footprints also miss the original MOLA AOI |
| [Regional Discovery Scan](https://usmanmughal96.github.io/analog-x/discovery.html) | Local terrain-window comparison across ten curated Earth regions |
| [Global Discovery Engine](https://usmanmughal96.github.io/analog-x/global-discovery.html) | Copernicus GLO-90 land-inventory screening and target-specific shortlists |
| [Pakistan evidence network](https://usmanmughal96.github.io/analog-x/#pakistanEvidenceNetwork) | Four processed Pakistan satellite and terrain study windows |
| [Field Validation Kit](https://usmanmughal96.github.io/analog-x/field-validation.html) | Offline-first stations, protocols and observation capture, including a guarded paired-site capture mode |
| [Field equipment and measurement plan](docs/FIELD_EQUIPMENT_AND_MEASUREMENT_PLAN.md) / [Geotechnical mobility protocol](docs/GEOTECHNICAL_MOBILITY_MEASUREMENT_PROTOCOL.md) / [Machine-readable matrix](data/field_validation/equipment_method_matrix.json) / [Measurement record contract](docs/FIELD_MEASUREMENT_RECORD_CONTRACT.md) | Eleven planned domains, now including geotechnical mobility: penetration resistance, shear response, bulk density and controlled wheel/track soil-bin surrogates. No ANALOG-X field measurements or rover-safety claim. |
| [Field measurement record schema](data/field_validation/measurement_record_schema.json) / [Geotechnical trial schema](data/field_validation/geotechnical_trial_schema.json) / [Readiness report](data/field_validation/measurement_readiness.json) | Strict core observation contract plus a separate method-specific geotechnical trial schema; readiness audit records 0 observations, instruments, samples and geotechnical measurements |

| Readiness-report reproducibility | `python scripts/audit_field_measurement_readiness.py` regenerates the report from the protocol, equipment matrix, campaign plan, legacy ledger and structured bundle; CI uses `--check` to fail on stale fingerprints or generated values. Geotechnical mobility remains planned only, with zero measurements. |
| [Paired-site field protocol](docs/PAIRED_SITE_EXPERIMENT_PROTOCOL.md) | Draft AX-PAIRED-HAMUN-001 matched-site boundary experiment; not registered or executed, and the project field ledger remains empty |
| [CrewOps EVA Science Rehearsal](https://usmanmughal96.github.io/analog-x/crewops.html) | Four offline tabletop scenarios: lunar geology, Mars aeolian field science, Shackleton south-pole evidence and Mars delayed-ground autonomy; not certified astronaut training |
| [CrewOps research specification](docs/CREWOPS_EVA_REHEARSAL_SPEC.md) | Scenario scope, research hypothesis, evaluation plan and human-factors validation gates |
| [Analog Scouts annotation pilot](https://usmanmughal96.github.io/analog-x/analog-scouts.html) | Local-first Earth/Moon/Mars annotation, source checksums, contributor quality checks and a clearly provisional raw pairwise point-label agreement diagnostic; no consensus labels |
| [NASA citizen-science companion register](data/citizen_science/nasa_companion_projects.json) | Three separate NASA / NASA-supported learning and participation links; no affiliation or volunteer-data import |
| [Analog Scouts protocol](docs/ANALOG_SCOUTS_PROTOCOL.md) | Image-rights, training, blinding, independent replication, adjudication and privacy requirements |
| [Quantum Mission Design Lab](docs/QUANTUM_MISSION_DESIGN_LAB.md) | QUBO campaign design, exact enumeration, hard-constrained SciPy/HiGHS MILP baseline, local Qiskit statevector QAOA, reproducibility/sensitivity experiments and a zero-default JEPA expected-information-gain bridge requiring independent review; no quantum advantage claimed |
| [AI and Space Intelligence Roadmap](docs/AI_AND_SPACE_INTELLIGENCE_ROADMAP.md) | Current deterministic AI status, inactive hosted-inference boundary, 15-case evaluation plan, and an evidence-gated research path toward stronger scientific intelligence; no AGI/superintelligence achievement claim |
| [Space Intelligence Playbooks portal](https://usmanmughal96.github.io/analog-x/space-intelligence.html) / [Machine-readable playbooks](data/ai/nasa_space_intelligence_playbooks.json) | Nine NASA/ESA-informed workflows, six responsible-AI gates, 12 tool definitions in Worker source, 14 registered roles and 15 unscored evaluation cases; the Pages bundle contains 20 source documents / 386 BM25 passages, while production Worker rollout still awaits Cloudflare deployment secrets; hosted inference is inactive; no NASA endorsement or AGI claim |
| [Project status and remaining gates — 11 Dec 2026](docs/PROJECT_STATUS_AND_REMAINING_GATES_2026-12-11.md) | Evidence-backed completion status, exact schema counts, fieldwork gates, planetary uncertainty, lunar mission window and review status |
| [Space Intelligence research and implementation](docs/SPACE_INTELLIGENCE_RESEARCH_AND_IMPLEMENTATION_2026-12-11.md) | Agentic architecture, evaluation, Prithvi, Roman, SPICE, Qiskit and real-versus-simulated deployment boundaries |
| [Space Intelligence evaluation specification](data/ai/space_intelligence_eval_spec.json) | 15 source-grounded benchmark cases; specification only, not scored model results |
| [Space Intelligence orchestration architecture](docs/SPACE_INTELLIGENCE_ORCHESTRATION_ARCHITECTURE.md) | Standard/Deep bounded agent flow, Prithvi-EO/WxC readiness, field-method lookup, Roman engineering search, citation audit and deployment gates |
| [NASA Moon Base crosswalk](mission-architecture.html) / [Machine-readable gap map](data/mission_architecture/nasa_moon_base_analog_crosswalk_2026.json) | Nine 2026 Moon Base capability themes mapped to Earth-analogue experiments, NASA functional/data-gap identifiers, current evidence, non-transferable conditions and verification gates |
| [2026 Global Award alignment](award-readiness.html) / [Machine-readable category matrix](data/awards/2026_global_award_alignment.json) | Evidence and proof-gaps mapped to all ten official 2026 Global Awards and five judging criteria; independent self-assessment, not a predicted score or award claim |
| [NASA/ESA/USGS/CCSDS software and data asset audit](data/ai/space_research_software_catalog.json) | Twenty audited research/data/software resources; distinguishes implemented read-only PDS/USGS discovery from catalogue-only, access-limited and future-adoption candidates |
| [Science Library coverage and retrieval audit](docs/SCIENCE_LIBRARY_COVERAGE_EXPANSION_2026-12-12.md) / [BM25 retrieval report](docs/SCIENCE_LIBRARY_RETRIEVAL_AUDIT_2026-12-12.md) / [Supplemental builder](scripts/build_science_library_supplement.py) | Pages publishes 20 documents / 387 passages; 17/17 expected Markdown sources present. Raw BM25 source recall is 7/17 (41.2%) @1, 12/17 (70.6%) @3, 16/17 (94.1%) @5 and 17/17 (100%) @10. `REVIEW-001` retrieves all three reviewer documents at ranks 1, 2 and 5. The remaining raw top-five miss is the Diviner evidence plan (rank 6); the expanded README ranks 4th for `GLOBAL-001`. The experimental one-passage-per-source selector reaches 17/17 (100%) on the same cases, but is **not deployed or held-out validated**. These are retrieval diagnostics, not answer accuracy. |
| [Earlier Science Library retrieval baseline](https://usmanmughal96.github.io/analog-x/data/ai/science_library_retrieval_baseline_2026-12-12.json) | Historical 12 December snapshot: 20 documents / 387 passages. Superseded by the current 16 December corpus of 20 documents / 387 passages; not a second current index. |
| [Roman Mission Knowledge Library](data/mission_knowledge/roman_technical_reference.json) / [Parser compatibility report](data/mission_knowledge/roman_parser_compatibility.json) / [Integration boundaries](docs/ROMAN_MISSION_KNOWLEDGE_INTEGRATION.md) | 22 commit-pinned engineering references; 3 representative OEM/ECSV parser fixtures pass; Roman numbers remain reference-only |
| [Foundation model registry](data/ai/foundation_model_registry.json) / [Agent registry](data/ai/agent_registry.json) | IBM/NASA Prithvi capability/input catalogue and bounded software/human roles; no Prithvi inference or AGI claim |
| [IBM/NASA Prithvi readiness report](data/ai/foundation_model_readiness.json) / [Implementation guide](docs/PRITHVI_FOUNDATION_MODELS.md) | EO/WxC input compatibility, HLS/MERRA-2 data and label gates, licensing and runtime requirements; no inference performed |
| [GeoAI feature pack](data/geoai/feature_pack.json) / [Model readiness](docs/GEOAI_MODEL_READINESS.md) | Four provenance-preserving Pakistan Sentinel-2 feature profiles; Earth-only feature/QA inventory, tiny-TL pipeline smoke-test then 100M-TL research path; no model trained or inferred. |
| [JEPA Space-Observation Lab](jepa-lab.html) / [Research and implementation](docs/JEPA_SPACE_OBSERVATION_LAB.md) / [Paper registry](data/ai/jepa_research_registry.json) / [Readiness audit](data/ai/jepa_readiness.json) | Cross-modal and temporal Earth-observation JEPA design; expected-information-gain bridge into the existing QUBO/MILP/QAOA planner. Four current Sentinel-2 profiles are single-scene summaries; no paired SAR/optical chips, JEPA model, predictions or quantum-JEPA experiment are present. |
| [Evidence provenance graph](data/provenance/evidence_graph.json) / [Graph contract](docs/EVIDENCE_PROVENANCE_GRAPH.md) | 50 source records linked to 76 declared artifacts by 112 explicit edges; no inferred scientific claim-support or contradiction edges |
| [Classical MILP scaling benchmark](quantum/classical_milp_baseline.py) | Hard site-count and budget constraints with pairwise-product linearization; exact enumeration cross-checks on small cases and deterministic synthetic scale cases |
| [Classical MILP benchmark results](data/quantum/classical_milp_benchmark_2026-12-09.json) | Four, 12 and 24 candidates solved to proven optimum; the 40-candidate case reached its 10-second limit with a feasible incumbent. The committed gap is 1.071; a corrected-head CI rerun was 1.067, and neither run proved optimality |
| [Matched exact/MILP/local-QAOA experiment](quantum/matched_qaoa_milp_benchmark.py) | Same deterministic 4-candidate synthetic pilot through exact enumeration, hard-constrained MILP and two-seed local QAOA; byte-reproducible, no QPU or advantage claim |
| [Historical 12 Dec 4/6/8 QAOA pilot](data/quantum/qaoa_bounded_scaling_pilot_2026-12-12.json) / [Exact + MILP checkpoints](data/quantum/qaoa_classical_scaling_checkpoint_2026-12-12.json) | Original QAOA pilot: 0/2 exact recoveries at 4 and 6 candidates; the 8-candidate QAOA job was cancelled without an artifact. Separate exact enumeration and MILP proved the finite 4/6/8 optima. Historical 40-candidate MILP stress case hit its time limit and was not proven optimal. |
| [14 Dec QAOA runtime, quality and four-host reproducibility reports](data/quantum/qaoa_optimizer_runtime_study_2026-12-14.json) / [Host comparison](data/quantum/qaoa_initialization_comparison_2026-12-14.json) / [Runtime profile](data/quantum/qaoa_runtime_profile_2026-12-14.json) / [Quality follow-up](data/quantum/qaoa_quality_followup_2026-12-14.json) | 64-shot two-seed 4/6/8 repeat completed all six runs but recovered 0/6 exact optima. Four single-runner 12-seed replications (72 primary cases per host): AMD EPYC fixed 14/36 vs seeded-random 15/36; each of three Intel Xeon hosts 16/36 for both. Same-host replay checks passed; Intel hosts matched traces/distributions, while AMD/Intel optimizer paths differed. No CPU-independent initialization winner, QPU run or quantum-advantage claim. |\n| [Matched comparison result](data/quantum/matched_qaoa_milp_2026-12-09.json) | Exact/MILP agree; QAOA had 2.34% mean feasible shots, did not recover the exact optimum and stopped at a four-evaluation cap; exploratory only |
| [QAOA convergence study](quantum/qaoa_convergence_study.py) | Holds the four-candidate input and two seeds fixed while testing COBYLA budgets of 4, 20 and 60; reports optimizer traces, feasibility and exact-optimum gaps without quantum-advantage claims |
| [QAOA convergence results](data/quantum/qaoa_convergence_study_2026-12-09.json) | Mean feasible-shot rate rose from 2.73% (4-evaluation cap) to 3.81% (20/60); seed 7 reached the exact optimum, seed 42 did not; 60 added no improvement |
| [Paired QAOA initialisation study](quantum/qaoa_initialization_seed_study.py) | Controlled fixed-versus-seeded-random initialization experiment on one synthetic four-candidate problem; original four-seed pilot and completed 12-seed paired extension |
| [9 Dec single-problem 12-seed initialization study](data/quantum/qaoa_initialization_seed_study_12seed_2026-12-09.json) / [12 Dec Qiskit sensitivity suite](data/quantum/qiskit_sensitivity_suite_2026-12-12.json) | Historical four-candidate experiment: fixed 12/12 and seeded-random 9/12 exact recoveries on one synthetic input. This result is not pooled with the later 4/6/8 four-host replication and is not a general initialization recommendation. Local statevector only; no QPU. |
| [QAOA robustness report — 7 December snapshot](data/quantum/qaoa_robustness_sweep_2026-12-07.json) | Historical four-seed and penalty sensitivity snapshot from the earlier objective-builder revision |
| [Current local QAOA sensitivity results](data/quantum/local_qaoa_sensitivity_2026-12-09.json) | 9 December local rerun: 4/4 seeded-random starts reached the finite-input exact portfolio; penalty 25/100/1000 yielded 6.58%/6.25%/5.50% feasible shots |
| [Mission Readiness & Evidence Gates](https://usmanmughal96.github.io/analog-x/mission-readiness.html) | Global-scan status, terrain evidence, field prerequisites and rover-suitability gaps |
| [SUPARCO public evidence workspace](https://usmanmughal96.github.io/analog-x/suparco-evidence.html) | Five public climate portals, dated satellite-monitoring summaries and field-activity documentation—with limits preserved |
| [Pakistan field evidence register](docs/PAKISTAN_FIELD_EVIDENCE_REGISTER.md) | USGS Kuchakki Hamun soil survey, Chagai field inspections, GSP geophysics, ICIMOD Karakoram ablation stakes and Pakistan geology sources—with access and ground-truth limits |
| [Independent Reviewer Desk](https://usmanmughal96.github.io/analog-x/independent-review.html) | Local-first blinded review interface for the 96-case terrain-morphology packet |
| [Independent reviewer invitation](docs/INDEPENDENT_REVIEWER_INVITATION.md) | Reviewer qualifications, blinded-review protocol, permitted decisions and reporting safeguards |
| [Independent multi-rater workflow](docs/INDEPENDENT_REVIEW_MULTI_RATER_WORKFLOW.md) | Private reviewer-response archive, packet-version-aware disagreement and de-identified agreement report; no automatic labels or AUC |
| [Independent-review packet](data/validation/independent_analog_review_packet.json) | 96 blinded Moon/Mars cases prepared for external review |
| [ATFA external-review packet](data/validation/atfa_external_review_packet.json) | 41 blinded site × experiment-track cases across 10 environments and 9 tracks; 0 reviewer decisions returned |
| [ATFA reviewer guide](docs/ATFA_EXTERNAL_REVIEW_GUIDE.md) | Review scope, independence rules, decision categories and return instructions |
| [ATFA private multi-rater workflow](docs/ATFA_MULTI_RATER_WORKFLOW.md) | Exact packet-version validation, private response archive and disagreement-preserving agreement summary; no automatic labels or AUC |
| [Reviewer data-handling notice](docs/REVIEWER_DATA_HANDLING_NOTICE_TEMPLATE.md) | Incomplete owner-completion template: custodian, private contact route, archive access and retention/deletion fields must be completed before identifiable reviews are solicited |
| [Independent-review release gate](data/validation/independent_review_release_readiness.json) / [Audit method](docs/INDEPENDENT_REVIEW_RELEASE_GATE.md) | Fail-closed audit of five owner-controlled notice fields, 96 blind terrain cases, 41 ATFA cases, the per-target spatial-holdout label threshold and calibrated, instrumented field evidence with an `accepted_with_scope` review decision; invitations currently blocked |
| [ATFA return schema](docs/ATFA_REVIEW_RETURN_SCHEMA.json) | Structured response format; validate private returns with `scripts/validate_atfa_review_return.py` |
| [Scientific validation gap register](docs/SCIENTIFIC_VALIDATION_GAP_REGISTER.md) | Evidence status, numerical limitations, release gates and externally dependent work |
| [Feature-weight robustness and analog benchmark](docs/FEATURE_WEIGHT_ROBUSTNESS_AND_REFERENCE_BENCHMARK.md) | Core-score perturbation diagnostic and 13 NASA-documented research/training contexts plus the four-point USGS locator inventory; no labels are inferred |
| [Mars CTX DTM quality review](docs/MARS_CTX_DTM_QUALITY_REVIEW.md) | Ten controlled DTM footprints intersect the original MOLA AOI; two remote COGs processed. Both selected products have provider QA offsets around +122–126 m and remain flagged, not accepted as absolute vertical references |
| [USGS analog point snapshot](data/validation/usgs_terrestrial_analog_sites.geojson) | Four source points with WGS84 geometry; see metadata sidecar for provenance and coordinate QA |
| [USGS point metadata and QA](data/validation/usgs_terrestrial_analog_sites_metadata.json) | Source fields, completeness, SHA-256 and geometry-vs-attribute coordinate checks |
| [USGS PAAD and CC0 aeolian reference bundle](docs/USGS_AEOLIAN_PROCESS_REFERENCE_ANALYSIS.md) | 45 PAAD site centres across 12 countries; 18 CSVs from five CC0 releases retrieved and checksummed; no field footprints or benchmark labels inferred |
| [Interactive aeolian process evidence](aeolian-process.html) | Paired-location Lees Ferry moisture / empirical PI-SWERL results, separated by surface setting |
| [Machine-readable aeolian process report](data/validation/usgs_aeolian_process_reference_analysis.json) | Generated on `main` from all 18 SHA-256-verified, committed USGS source CSVs |
| [USGS aeolian process evidence analysis](docs/USGS_AEOLIAN_PROCESS_REFERENCE_ANALYSIS.md) | Colorado Plateau flux, Lees Ferry threshold/moisture/wind and repeat-topography records, plus Las Vegas particle-size/mineralogy/geochemistry; sample crosswalk and QA |
| [Aeolian process benchmark design](docs/AEOLIAN_PROCESS_BENCHMARK_DESIGN.md) | Pre-registered process-task scope, data compatibility gates, reviewer labels and spatial-holdout design; no benchmark claims created |
| [Competitive benchmark — 5 Dec 2026](docs/COMPETITIVE_BENCHMARK_2026-12-05.md) | Current public-project methods and validation caveats; no leaderboard claims or copied code |
| [ScienceBase / TADP discovery](docs/SCIENCEBASE_TERRESTRIAL_ANALOG_DISCOVERY.md) | Bounded 20-query metadata discovery plus allowlisted source-payload retrieval; source CSVs are descriptive references, not candidate-site ground truth |
| [Rover mobility evidence record](data/validation/rover_mobility_assessment.json) | Vehicle-specific requirements and fail-closed operational evidence gate |
| [Source registry](data/source_registry.json) | Canonical data-source and evidence states |
| [LROC PSR Atlas metadata audit](docs/LROC_PSR_ATLAS_METADATA_AUDIT.md) | Shackleton Atlas fields, the unresolved Data Quality code, PSR product lineage and interpretation limits |

## Human exploration, citizen science and quantum campaign design

ANALOG-X now connects three supporting research prototypes to the evidence and field-planning core. They add experiment-planning tools, but do not replace orbital evidence, independent review or physical measurements.

| Capability | Research workflow | Current evidence boundary |
|---|---|---|
| **CrewOps — EVA science rehearsal** | Configure a Moon or Mars tabletop scenario; choose tasks; check time and tool budgets; record task events and simulated interruptions; export a timestamped, source-linked science-handover draft. Candidate-site context remains a research lead, not an approved field location. | The main branch now contains four scenarios: lunar surface geology, Mars aeolian field science, Shackleton south-pole evidence rehearsal and Mars delayed-ground autonomy. The Mars exercise uses an illustrative 22-minute one-way / 44-minute round-trip signal delay, excluding ground response time; it is not a trajectory or communications-coverage model. The handover remains local and marked **not transmitted**. CrewOps is not NASA-approved astronaut training, flight software, EVA safety guidance or a crew-proficiency assessment. |
| **Analog Scouts — citizen-science annotation pilot** | Use manifest-defined task IDs, labels and permitted geometries; complete a three-question observation quick-check before drawing; annotate authorized Earth, Moon or Mars imagery; preserve source identifiers and SHA-256; compare multiple contribution files using normalized image-coordinate proximity groups. | This remains a local prototype, not an official NASA citizen-science project or public volunteer campaign. The quick-check is contributor onboarding, not expert correctness. Uncoded point annotations remain in descriptive annotation totals but are excluded from point-proximity groups and multi-contributor overlap calculations. Coded proximity clusters are heuristic review candidates, not object matching, validated consensus, expert labels or analog validation. No external project's annotations or volunteer identities are imported. |
| **Quantum Mission Design Lab — QUBO/QAOA** | Encode constrained site portfolios as QUBO; compare exact enumeration, hard-constrained SciPy/HiGHS MILP and local statevector QAOA on the same deterministic synthetic 4-candidate pilot input; test seeded and penalty sensitivity; optionally submit a small instance to IBM hardware. | Numeric inputs are illustrative scenario assumptions, not measured field logistics or analog scores. Larger benchmark cases are deterministic synthetic inputs. Local statevector runs are simulations, not hardware experiments. No IBM QPU job or quantum advantage is claimed. Remote submission is separately guarded by credentials and an explicit command-line opt-in. |

### QAOA reproducibility result — 7 December 2026

The 7 December robustness report is preserved as a historical implementation snapshot: its fixed baseline found the finite-input optimum, its random-angle sweep recovered it in 3/4 starts, and its penalty settings produced feasible-shot fractions of 4.00%, 3.58% and 5.50%. The current source subsequently changed the QUBO objective construction: objective tags are summed in canonical sorted order with math.fsum, and the same unpenalized objective coefficients are now shared by the QUBO and hard-constrained MILP. The 7 December report is therefore not pooled with the 9 December results as though the objective-builder implementation were unchanged. See the [historical report](data/quantum/qaoa_robustness_sweep_2026-12-07.json).


### Current local QAOA sensitivity checks — 9 December 2026

The corrected objective-builder snapshot was rerun in GitHub Actions under two Python hash seeds, with byte-identical reports. On the illustrative four-candidate Pakistan candidate portfolio, the fixed-angle 7-qubit local baseline returned 66 feasible samples from 1,200 shots (5.50%) and its best feasible portfolio matched exact enumeration: Hamun-i-Mashkel plus Koh-i-Sultan, for two selected candidates and seven abstract cost units. This optimum applies only to the finite analyst-weighted input; the model leaves three required objective families uncovered and does not authorize or recommend a field campaign.

With the same input, seed, depth, 1,200 shots and 45-evaluation cap, penalty weights 25, 100 and 1,000 yielded 79/1,200 (6.58%), 75/1,200 (6.25%) and 66/1,200 (5.50%) feasible shots. All three returned the same exact finite-input best portfolio. Penalty 25 ranked highest only in this one small setting; it is not a general penalty recommendation. A separate four-seed random-angle sensitivity run (7, 19, 42 and 101) returned the same exact portfolio in all 4/4 runs, with a 5.04% mean feasible-shot fraction (range 1.00%–11.08%). The variation across seeds is material even though the best feasible portfolio matched in each case.

These runs use ideal local statevector primitives, not IBM hardware or a noise model. The named Pakistan regions remain desk-based candidate research areas; the analyst-set priorities and abstract cost units are not measured logistics, field evidence, access approvals or analog validation. The [machine-readable 9 December summary](data/quantum/local_qaoa_sensitivity_2026-12-09.json) and [corrected-head CI artifacts](https://github.com/usmanmughal96/analog-x/actions/runs/48248516411) retain provenance and limits.

### Paired QAOA initialisation comparison — 9 December 2026

A controlled follow-up used one frozen four-candidate, eight-variable synthetic QUBO, a fixed two-site cardinality and abstract budget of 15, one QAOA repetition, 512 shots and a 20-evaluation COBYLA cap. The hard-constrained MILP proved optimal and matched exact enumeration before the quantum runs. Across four paired seeds, fixed initial angles recovered the exact finite-input optimum in **4/4** runs, with a **2.34%** mean feasible-shot fraction. Seeded-random initial angles recovered it in **1/4** runs, with a **3.08%** mean feasible-shot fraction. All eight runs produced at least one feasible sample; the higher random-start feasible-shot rate did not translate into better best-feasible portfolio quality. The result is mixed and exploratory, not a basis for preferring one strategy generally.

The four-seed mode reports were byte-identical under Python hash seeds 17 and 991. The complete pilot is retained in its [GitHub Actions artifact](https://github.com/usmanmughal96/analog-x/actions/runs/48241178873); the [committed pilot summary](data/quantum/qaoa_initialization_seed_study_2026-12-09.json) preserves its per-seed results.

### Four-host 12-seed reproducibility study — 14 December 2026

The earlier **9 December single-problem, four-candidate** extension found 12/12 exact recoveries for fixed starts and 9/12 for seeded-random starts. Those were repeated starts on one synthetic problem, not twelve independent mission cases; retain it as a historical result rather than a general initialization rule ([original report](data/quantum/qaoa_initialization_seed_study_12seed_2026-12-09.json)).

The later controlled study ran **72 primary cases on each of four single runners**: 12 optimizer seeds × three synthetic candidate-pool sizes (4/6/8) × two initialization strategies, with one QAOA layer, 512 shots, a 20-evaluation COBYLA cap, pinned dependencies and single-thread numerical settings. Each runner also performed six fresh-process replay pairs. Results are kept host-specific:

| Runner CPU | Fixed exact recoveries | Seeded-random exact recoveries |
|---|---:|---:|
| AMD EPYC 7763 | 14 / 36 | 15 / 36 |
| Intel Xeon Platinum 8573C | 16 / 36 | 16 / 36 |
| Intel Xeon Platinum 8370C | 16 / 36 | 16 / 36 |
| Intel Xeon 6975P-C | 16 / 36 | 16 / 36 |

All six within-runner replay pairs matched exactly. The three Intel hosts reproduced the 72 objective traces and sample distributions; the AMD EPYC traces diverged from the Intel 8573C run after very small floating-point expectation differences (maximum reported initial delta 5.82×10⁻¹¹). The cause is not isolated. Do not pool host counts or claim a CPU-independent fixed/random winner. Feasible-shot fractions remained low (approximately 1.6–1.8%). See the [host comparison report](data/quantum/qaoa_initialization_comparison_2026-12-14.json) and [latest-host workflow](https://github.com/usmanmughal96/analog-x/actions/runs/49368260789).

A separate **14 December 64-shot / two-seed runtime repeat** completed all six 4/6/8 runs and recovered 0/6 exact optima; the earlier 8-candidate timeout was not reproduced under the pinned CI environment ([runtime report](data/quantum/qaoa_optimizer_runtime_study_2026-12-14.json)). The four-host experiments still use one synthetic problem per candidate size and ideal local statevector simulation. No IBM QPU, hardware noise, speedup, quantum advantage or mission-sized decision benefit is demonstrated.

### What is required for a real IBM hardware run?

Local Qiskit development and statevector simulation require no IBM account, API key or remote service. A remote QPU experiment is separate: the operator must configure the credentials and instance information required by the repository runner (IBM_QUANTUM_TOKEN and IBM_QUANTUM_INSTANCE) and explicitly pass --submit-hardware-job. The hardware runner refuses an accidental submission without those prerequisites. Do not commit or share credentials. The current branch contains no submitted IBM QPU job.

### Separate NASA citizen-science activities

These are optional learning and participation references, not integrations, partners or data sources for ANALOG-X:

- [Lunar Melt](https://science.nasa.gov/citizen-science/lunar-melt/) / [World Mappers platform](https://mappers.psi.edu/) — participants map craters and boulders around lunar impact-melt flows.
- [MoonDiff](https://trek.nasa.gov/moondiff/) — compare historic and modern lunar images, with attention to image registration, resolution and illumination.
- [Cloudspotting on Mars: Shapes](https://science.nasa.gov/citizen-science/cloudspotting-on-mars-shapes/) / [Zooniverse activity](https://www.zooniverse.org/projects/matteocrismani/cloudspotting-on-mars-shapes) — a separate Martian-atmosphere cloud-mapping activity.

ANALOG-X is not affiliated with or endorsed by these projects. It does not import their annotations, platform records or volunteer identities. Check each project's terms and image permissions before any reuse. The [companion register](data/citizen_science/nasa_companion_projects.json) records the boundaries.

### ANALOG-X-owned paired-site field validation protocol

The project now has a draft matched-site experiment, [AX-PAIRED-HAMUN-001](data/field_validation/paired_site_experiment_protocol.json), and a corresponding [protocol document](docs/PAIRED_SITE_EXPERIMENT_PROTOCOL.md). It compares an ANALOG-X-selected Hamun-i-Mashkel area with an independently expert-selected comparator, with blinded field-reference mapping and a primary outcome of median absolute field-to-orbital boundary-position error in metres. The draft specifies at least three matched transect pairs, planned station replication and separately captured GNSS boundary vertices. The protocol is **not registered, independently reviewed, permissioned or executed**; required access, security, safety, instrument and data-governance gates remain open. The committed project field-observation ledger is empty. The analyzer and synthetic unit tests validate the proposed data and distance-computation method only; they are not field measurements or evidence that either area is a good planetary analog.

### How the supporting workflows connect

The intended research loop is **orbital and terrain evidence → provisional community observations → evidence-aware crew rehearsal → constrained field-campaign design → independent review**. These modules are complementary tools, not an automatic validation pipeline: volunteer annotations are not promoted without adjudication, a CrewOps rehearsal does not certify a crew, the paired-site plan does not constitute completed fieldwork, and a QAOA sample does not establish a scientifically suitable or authorized site.

## The research network

ANALOG-X maintains **ten curated Earth environments**: four Pakistan field leads and six global comparison environments.

| Pakistan study window | Rehearsal focus | Evidence in this release |
|---|---|---|
| **Chagai small salt playas / Nok Kundi** | Evaporite facies and salt-crust mapping | Sentinel-2 spectral context, RGB quicklook, Copernicus GLO-30 terrain and NASA POWER |
| **Hamun-i-Mashkel / Kharan Basin** | Closed-basin and wet/dry observations | Sentinel-2 spectral context, RGB quicklook, Copernicus GLO-30 terrain and NASA POWER |
| **Koh-i-Sultan / Chagai** | Volcanic outcrop and alteration-mapping workflow | USGS regional geology context, Sentinel-2, Copernicus GLO-30 terrain and NASA POWER |
| **Hispar Glacier / Karakoram** | Cryosphere and ice/debris interpretation | Sentinel-2, Copernicus GLO-30 terrain, NASA POWER and EvK2CNR baseline context |

Global comparison environments: Dallol, Atacama, McMurdo Dry Valleys, Haughton, Iceland and Death Valley.

These are **candidate study windows**, not newly discovered or field-validated planetary analogs. Coordinates are screening references, not surveyed boundaries. Sentinel-2 RGB previews are browse imagery; spectral-context profiles do not identify minerals or brines.

## What makes ANALOG-X different

### ATFA — Analog Transferability & Failure Analysis

ATFA changes the unit of comparison from an entire landscape to a named experiment or physical process. Its pathways record what can be rehearsed, what cannot be transferred, the evidence behind the assessment and the next measurement needed.

### Four-site Mission Rehearsal Lab

The Lab compares all four Pakistan terrain profiles against selected lunar or Martian reference data, dimension by dimension: median slope, P90 slope and P90 3×3 local relief. It supports task-specific protocols for playa/evaporite mapping, basin observations, volcanic mapping, cryosphere work and terrain documentation.

A nearest descriptor is not a planetary-equivalence verdict. The Lab does not calculate a blended analog probability, rover-trafficability score or mission-safety certification.

### Four deterministic evidence specialists

The local Agent Bay reviews terrain morphology, climate and campaign context, surface spectral context, and evidence integrity. Its deterministic core works without an LLM or API key. The optional cloud Mission Director is an additional review interface—not a source of measurements.

### Field operations, not just a map

The Field Evidence Passport and offline-first Field Validation Kit support station planning, GNSS observations, explicit UTC station and instrument-batch timestamps, instrument/calibration provenance, units, uncertainty, notes, optional photos and exportable records. The observation ledger remains empty until physical measurements collected for ANALOG-X at its candidate sites are submitted and reviewed. A new geotechnical mobility protocol and trial schema specify the additional penetration, shear, density and controlled wheel/track surrogate measurements; they remain planned, not collected. The current scientific plan has **11 measurement domains, 4 candidate campaigns and 12 planned station slots**. Its strict JSON Schema declares **118 property slots (111 distinct names)** across observation, measurement, geolocation, instrument, sample, custody, raw-file and review records. The simpler FastAPI write model has 13 explicitly declared base fields and permits extra JSON payload fields; it is a separate storage contract, not full nested-schema validation. The structured bundle still contains 0 observations, instruments, samples or raw-file manifests. Separately, SUPARCO/APSCO documentation confirms five types of institutional field activity; the portal summaries and those reports are catalogued as institutional/remote-sensing context, not as project-owned field records. The live EMIS WFS supplied a full 2,363-point monthly atmospheric series for 17 location labels (2015–2026), now stored as GeoJSON/CSV; the WFS schema lacks station/instrument/calibration provenance, so it is not accepted as certified field ground truth. A separate May 2026 SUPARCO report supplies 15 identified lake IDs with up to three satellite-derived area snapshots from the distinct 84-lake inventory (not the later PDGL 130/131/115 reporting cohort). The EMIS collection contains 139 monthly buckets, one row per each of 17 location labels per month with no duplicate location-month keys. GeoForestry's app-prefixed API now adds national and Balochistan 2019/2025 forest-cover summaries, Balochistan/Sindh top-10 district tables, and Chagai/Washuk administrative boundaries; these are map-derived portal outputs, not raw field plots. Geo-Waterways now has decoded public MVT samples for Indus embankment lines (161 features at z8; 87 at z9) and Larkana exposed-settlement polygons (5 at z8; 3 at z9). These are mapped assets, not gauge/flow or field-survey readings; the area_sqkm field is implausibly large for its unit and is not used. APSCO's 2021 report confirms the SUPARCO forest-carbon project performed field measurements, but the public summary does not disclose the raw plot table or coordinates. The glacier gallery documents ice-core, GPR and field-survey activity, but raw core/GPR station readings were not available for import. See the [SUPARCO evidence workspace](https://usmanmughal96.github.io/analog-x/suparco-evidence.html), [portal audit](docs/SUPARCO_PUBLIC_PORTAL_AUDIT.md) and [raw field-data request register](docs/SUPARCO_RAW_FIELD_DATA_REQUEST.md).

## From discovery to independent validation

The [Mission Readiness & Evidence Gates workbench](https://usmanmughal96.github.io/analog-x/mission-readiness.html) connects the global scan, ATFA, Pakistan field campaign, lunar terrain and independent-review status without converting any of them into a safety or accuracy claim.

The [Independent Reviewer Desk](https://usmanmughal96.github.io/analog-x/independent-review.html) provides a local-first interface for the 96 anonymized terrain-morphology cases (48 Moon, 48 Mars). It hides candidate IDs, ranks and scores, records reviewer qualifications, conflict-of-interest declarations and evidence references, and exports a response JSON. It does not submit responses automatically. The terrain desk and private multi-rater importer now require and retain `data_handling_acknowledgement: true` for each completed assessment. The public [reviewer data-handling notice](docs/REVIEWER_DATA_HANDLING_NOTICE_TEMPLATE.md) remains an incomplete template: do not solicit identifiable returns until the owner completes the custodian, private contact, archive-access and retention/deletion fields and supplies the finished notice. The private multi-rater intake stores reviewer-level responses outside the repository and reports de-identified agreement without promoting decisions to labels. Packet revisions are checked before saved or imported responses are merged, and older local drafts remain exportable against their original packet. The private case key is kept by the project owner and must never be sent to reviewers or committed.

### Three open validation gates

### Multi-scale terrain: native detail versus common comparison support

The **~925 m** value is the matched Earth–planetary comparison support, not the native resolution of every source. The underlying products range from 30 m Copernicus GLO-30 to a 1.0114 m/pixel HiRISE DTM (derived descriptors at ~10 m), ~20.03 m CTX windows, a 5 m interpolated south-polar grid and a metadata-only 2 m NAC product. These are separate, geographically bounded studies with distinct coverage, registration and vertical-reference limits—not a continuous rover hazard surface. The [external ground-reference register](docs/EXTERNAL_GROUND_REFERENCE_DATA.md) contains the product-level details and QA caveats.

See the [Scientific Validation Gap Register](docs/SCIENTIFIC_VALIDATION_GAP_REGISTER.md), [Operational Readiness & Validation Gates](docs/OPERATIONAL_READINESS_AND_VALIDATION.md) and [Independent Reviewer Guide](docs/INDEPENDENT_REVIEWER_GUIDE.md) for protocols, evidence requirements and next actions. The [feature-weight robustness and analog benchmark note](docs/FEATURE_WEIGHT_ROBUSTNESS_AND_REFERENCE_BENCHMARK.md) explains the new shortlist-level perturbation audit and the external reference registry; its literature cases are not independent model labels.

## Evidence snapshot — 16 December 2026

<sub>Counts describe the committed research release. They are processing and evidence counts—not competition placements or independent scientific accuracy.</sub>

The quantitative-validation report is refreshed by the automated readiness workflow; consult its `generated_at_utc` field in the [machine-readable report](data/validation/quantitative_validation.json) for the exact snapshot timestamp. The report remains `diagnostic_only`. Its ranking-release state is `ready` only for schema, ordering, rank-sequence and unique-ID integrity (1,200 candidates per target); it is not an independent accuracy or analogue-validity result. The committed environmental-screen artifact is still dated **2 December 2026**; its 2,391 / 2,400 land-cover coverage and 62 surface-screen leads below remain the latest published screen, not a new 14–16 December rescreen.

The **14 December repository refresh** added the completed USGS ScienceBase/Terrestrial Analogs Data Portal discovery and five allowlisted CC0 reference releases: 18 CSVs (279,351 bytes) with checksums and schema audits, plus a reproducible process-analysis report. It also refreshed Nili Patera controlled-CTX catalogue and processing evidence. The **16 December refresh** rechecked NASA DSCOVR/EPIC archive metadata (retrieval timestamp 16 December; the indexed full-disk image remains the 13 December 2026 archive product) and refreshed the Pakistan public scene-catalog and four Sentinel-2C quicklook-index records. The four indexed acquisitions remain dated 8 September (Koh-i-Sultan), 18 September (Chagai playas), 23 October (Hispar Glacier) and 25 October (Hamun-i-Mashkel), 2026; this was an index/metadata refresh, not four new 16 December acquisitions. The four PNG previews and spectral-context arrays were not changed or newly calibrated by this commit. The 16 December SUPARCO public-portal audit recorded 11/11 audited pages as accessible; it is an endpoint/accessibility snapshot only, not a bulk-data download or authenticated-content audit. NASA Earthdata CMR continues to catalog four collection families (Terra/Aqua MODIS LST, MODIS land cover and MERRA-2 aerosol) and up to ten recent granule metadata records per Pakistan study window for the Koh-i-Sultan and Hispar LST/aerosol queries. This is catalogue discovery only: no MODIS/MERRA-2 science arrays were decoded or analyzed. Terra MODIS observations ended on 1 December 2026; the catalog recommends VIIRS LST successors. The 14 December ATFA pack provides ten Earth profiles, two planetary targets and nine experiment tracks with qualitative transfer/break/next-measurement notes. None of these refreshes is a new land-cover screen, global re-ranking, calibrated science layer or ANALOG-X field observation; the screening counts below remain tied to the 2 December artifact.

**External-reference update — 25 December 2026:** the repository now registers three metadata-verified USAP Antarctic field datasets and a 2 m/pixel LROC NAC Shackleton DTM product (metadata-only), and clarifies the separate 30 m Earth, ~1 m Mars, ~20 m Mars and 5 m lunar terrain layers. The matched ~925 m comparison grid remains unchanged. These additions do not change the 2 December environmental screen, candidate rankings, the zero Pakistan field-ledger count or the zero returned-review counts. See the [external ground-reference register](docs/EXTERNAL_GROUND_REFERENCE_DATA.md).

| Evidence layer | Current release | Interpretation |
|---|---:|---|
| NASA POWER climatology | **10 / 10 site snapshots** | Seven requested parameters; gridded context, not station observations or forecasts |
| Pakistan Earth observation | **4 study windows** | Four Sentinel-2 spectral-context profiles and four local RGB quicklooks; index metadata rechecked 16 Dec, acquisitions remain Sep/Oct 2026; RGB is browse-only |
| Pakistan terrain | **4 processed profiles** | Copernicus GLO-30 source posting is 30 m; cross-body summaries use ~925 m matched support; these are distinct scales |
| Regional discovery | **7,290 Earth windows** | Ten parent regions subdivided into overlapping ~5.55 km windows |
| Planetary reference windows | **729 Moon · 21 Mars** | Shackleton Rim LOLA and Nili Patera MOLA comparison windows |
| Global GLO-90 inventory | **26,475 / 26,475 land tiles** | Complete enumerated land inventory; zero reported tile failures; 5,852,396 windows evaluated |
| Moon shortlist | **1,200 candidates** | Target-specific core terrain shortlist passes schema, ordering and rank-integrity checks |
| Mars shortlist | **1,200 candidates** | Separate target-specific core terrain shortlist passes schema, ordering and rank-integrity checks |
| Rank-family sensitivity | **11 blends / target** | Median top-25 overlap: Moon 7, Mars 4; diagnostic only; not independent validation |
| Core-feature weight robustness | **10 scenarios / target · 1,200 candidates each** | Top-25 overlap min/median/max: Moon 1/20/25, Mars 3/17.5/25; 1 Moon candidate and 0 Mars candidates remain in every scenario; same GLO-90 source, diagnostic only |
| Planetary archive discovery | **4 HiRISE DTM · 12 MOLA · 20 LOLA records** | Catalogue discovery remains metadata-only; the selected 1.01 m/pixel HiRISE DTM has a separate processed full-raster report with co-located MOLA 64 ppd context. The separate Diviner PRP thermal summary is processed |
| Mars CTX–MOLA quality diagnostic | **10 catalogue products · 2 COG windows processed (14 Dec refresh)** | Selected products have provider QA mean/median differences around +122–126 m. The second product has 431 paired MOLA cells and 3×3 block biases from +108.6 to +149.0 m. Both products are MOLA-controlled; block and constant-bias diagnostics are not corrections, independent validation or product acceptance |
| 2023 land-cover context | **2,391 / 2,400 windows (99.625%)** | 62 observed surface leads; all received NASA POWER context; 57 proxy passes, 5 exclusions; 65 surface unresolved; not geology or field truth |
| NASA POWER global context | **256 / 256 candidate-point requests** | Top-100-per-target plus all observed surface survivors; native meteorological grid is coarse; not field measurements |
| USGS terrestrial process references | **5 CC0 releases · 18 CSVs · 279,351 bytes** | 45 PAAD representative centres plus audited flux, threshold, moisture, wind, repeat-topography, particle-size, mineralogy and geochemistry tables; source references, not ANALOG-X field observations or benchmark labels |
| USAP Antarctic field references | **3 datasets · CC BY 4.0 · metadata only** | Soil sensors, surface-water geochemistry and soil aluminium; provider file listings checked, raw payloads not ingested |
| Source registry and provenance graph | **57 sources · 111 / 111 present artifact paths · 153 declared links** | Repository source-to-artifact associations; no claim nodes or inferred scientific-support edges |
| NASA OSDR mission-sustainability evidence | **15 studies · 2,394 verified file references · 20 downloaded tables** | 1,012 study-sample records / 23 assays; 20 files / 11,888,783 bytes SHA-256 verified; OSD-750 27-row descriptive harvest reaggregation; OSD-767 design crosswalk; OSD-1018 behavioural table profile. No cross-study inference or terrain-score mixing |
| GLiM lithology context | **200 / 200 points** | Generalized point-query context; not area-weighted geology or mineral identification |
| Blinded independent review | **96 cases · 0 returned decisions / 0 labels** | 48 Moon and 48 Mars cases await external review; AUC is withheld until independent labels and the spatial-group gate exist |
| ATFA domain review | **41 site-track cases · 0 reviews** | Blinded packet committed; project-assigned classes and scores withheld pending reviewers |
| Rover mobility assessment | **Not established** | No named vehicle, route-specific engineering package or instrumented trials |
| SUPARCO public monitoring | **5 legacy portals + 5 theme pages · 16 product summaries · 2,363 EMIS points · 15 identified lake IDs · 2 district boundaries · 6 decoded waterways tile samples** | 2,367 raw geospatial features counted across bounded portal retrievals; EMIS station provenance remains unverified; satellite/mapped context only |
| SUPARCO / APSCO documented field activity | **5 activity types documented** | Ice cores, debris surveys, Biafo GPR, in-situ glacier data collection and forest-carbon plot sampling; public summaries do not expose raw records for import |
| ANALOG-X physical field observations | **0 project-specific site records** | The committed ledger counts only auditable measurements collected for ANALOG-X at its candidate sites; it does not count unrelated institutional field programmes or satellite-derived portal products |

### What “ranking ready” means

The latest quantitative-validation report records the terrain-ranking release as **ready**. Both target-specific 1,200-row shortlists pass schema, core-only ordering, sequential-rank and unique-ID checks. That is **release integrity**, not scientific accuracy or environmental eligibility. The additional ten-scenario core-feature audit reproduces the published equal-weight scores for both targets, but top-25 membership is weight-sensitive: Moon overlap ranges from 1 to 25 (median 20), while Mars ranges from 3 to 25 (median 17.5). Only one Moon candidate and no Mars candidate remain in the top 25 under every tested scenario. The scenarios use the same GLO-90 source; they are sensitivity diagnostics, not independent validation. No independent reviewer labels, AUC or calibrated accuracy are available. These remain terrain-screening ranks—not validated analog rankings or a NASA Space Apps competition leaderboard position.

### Lunar south-pole evidence

The Shackleton pack includes NASA LOLA 80 m terrain context, **NASA LROC WAC** 100 m historical illumination-frequency evidence (2010–2011; not a mission-date forecast), and a separate NASA PGDA Site04 **5 m** elevation, count, slope and RMS-error product set on a 3,200 × 3,200 grid (10.24 million pixels). Interpolated terrain coverage is 100%; positive direct-return support is 9.154%. Those are different measures.

**5 m LOLA source reproducibility is now verified.** All five original Site04 GeoTIFFs (elevation, LDEC counts, source slope, elevation RMS error and slope RMS error) were acquired as complete files, cached in GitHub Actions rather than committed as raw binaries, and reprocessed locally. CI verifies each file's SHA-256, size, TIFF readability, common CRS / affine transform / 3,200 × 3,200 dimensions and 5 m pixel scale, then recomputes terrain summaries and compares them with the committed report. All five source hashes and all reported metric comparisons pass. A separate DEM-gradient slope cross-check over 10.24 million pixels has correlation 0.999979 with the NASA slope layer (MAE 0.00115°; RMSE 0.06539°); this is an algorithmic cross-check, not an independent sensor validation. The remote byte-range route was unreliable, so the working acquisition pipeline uses full-file HTTP GET and a verified raw-data cache. See the [source hash and method report](data/moon/lola_5m_reproducibility.json), [independent raster verification](data/moon/lola_access_diagnostic.json), and [verification workflow](https://github.com/usmanmughal96/analog-x/actions/runs/46185918067).

Historical Diviner PRP V2.0 summaries cover 6,823 Shackleton-window triangles: median annual-average temperature at 2 cm is 103.786 K and median annual-maximum surface temperature is 238.568 K. These are model-derived summaries from the first year of LRO mapping observations (2010–2011), not forecasts or in-situ measurements. Separate NASA LROC WAC 100 m historical illumination-frequency products (15 February 2010–5 February 2011) report mean illumination frequency of 24.86% in the time-weighted layer and 25.97% in the percentage-based layer. At or below 5% illumination frequency, the corresponding area fractions are 60.62% and 58.65%. This threshold is only a low-illumination screening proxy, not a formal PSR polygon. Diviner ice-stability-depth values remain QA-limited and do not establish ice abundance or accessibility. The separate [Diviner QA report](data/moon/shackleton_diviner_qa.json) checks source-row accounting, temperature coverage, censored -999 values and invalid values without turning censored depths into zero. The refreshed Diviner QA report passes seven checks, including a deterministic 5 km occupied-block bootstrap over 36 occupied blocks and 1,000 resamples. The annual-average 2 cm median is 103.786 K (95% spatial interval 84.587–115.491 K); the annual-maximum surface median is 238.568 K (221.660–251.021 K). The valid ice-stability-depth median is 0.13019 m (0.07539–0.19377 m). These intervals describe within-AOI spatial representativeness only; they do not estimate thermal-model parameter error, instrumental error, or terrain-registration error. The full NASA PGDA `LPSR_80S_20MPP_ADJ` inventory has now been processed for the Shackleton AOI: all 506,349 polygons were read, 506,349/506,349 source `gid` values were present and unique, 10 invalid geometries were repaired, and 1,421 polygons have positive-area intersections with the 29.6 km study window. Their unioned overlap is 252.119252 km² in the delivered lunar polar-stereographic map plane (not a geodesic surface-area estimate). This supersedes the earlier >1 km² subset result (5/1,531 polygons; 245.159114 km²). The full mapped product covers 80°S–90°S; it does not include mapped PSRs north of 80°S. The 20 m source grid spacing is not a guarantee of 20 m boundary accuracy. The date-parameterized SPICE + 5 m local-horizon workflow is implemented with spherical-curvature-corrected horizons, exact mission-interval sampling and deterministic opposing one-RMS terrain perturbation scenarios; a real mission-window result still awaits an operator-supplied UTC start/end interval. A separate exploratory 2027 calendar-year baseline is now being added at hourly sampling to characterize annual temporal variability without pretending those dates came from an operator; it is explicitly labelled non-mission and cannot replace the mission-specific workflow. See the [baseline builder](scripts/build_lunar_calendar_baseline.py), [baseline workflow](.github/workflows/build-lunar-calendar-baseline.yml) and [lunar evidence plan](docs/LUNAR_SOUTH_POLE_OPERATIONS_EVIDENCE_PLAN.md). The model remains a nine-checkpoint Site04 screen. The LROC Atlas metadata audit documents the Shackleton record and its 65% coverage field; the public pages inspected do not define Data Quality code 1, and independent cartographic review remains open. Terrain RMS error covariance/registration and Diviner thermal-model/instrument uncertainty also remain open.

Local Mars high-resolution processing is documented in the [HiRISE + local MOLA result](data/mars/nili_patera_hirise_local.json), [workflow](.github/workflows/process-nili-patera-hirise-dtm.yml), [processor](scripts/process_nili_patera_hirise_dtm.py), and [source registry](data/source_registry.json). The raw 430 MB HiRISE raster and MOLA source tiles are cached in Actions rather than committed as large binary files. A second controlled-CTX search finds 10 USGS DTM catalogue footprints intersecting the original MOLA window and processes two remote COG windows. Provider-published mean/median CTX–MOLA differences for the selected products are about +122.5 / +123.4 m and +124.6 / +125.3 m. For the second product, 431 paired observed MOLA cells show a descriptive mean bias of +126.26 m; a 3×3 spatial-block diagnostic ranges from +108.64 to +148.96 m. Removing one sample-wide mean offset leaves 16.32 m RMSE for diagnosis only. Because the CTX DTMs are MOLA-controlled, these are not independent validation; the decomposition is not a datum transformation or correction. Both products remain flagged for specialist review and are not accepted as absolute vertical references. See the [Mars CTX DTM quality review](docs/MARS_CTX_DTM_QUALITY_REVIEW.md).

Machine-readable status: [quantitative validation](data/validation/quantitative_validation.json) · [global rankings](data/global_discovery/top_ranked_candidates.json) · [source registry](data/source_registry.json) · [Shackleton LOLA report](data/moon/shackleton_rim_lola.json) · [Diviner QA](data/moon/shackleton_diviner_qa.json) · [LROC/PGDA PSR cross-check](data/moon/lroc_psr_mosaic_site_overlap.json) · [ATFA blind review](data/validation/atfa_external_review_packet.json) · [Rover mobility gate](data/validation/rover_mobility_assessment.json) · [planetary archive discovery](data/planetary/archive_discovery.json)


## NASA technical literature discovery — bounded NTRS integration

A new read-only Mission Director capability, `search_nasa_ntrs`, searches the NASA Scientific and Technical Information Program's public NTRS citations API. It returns a maximum of ten normalized citation records with canonical citation-page URLs and available title, abstract, report type, publication/distribution dates, NASA center, subject categories, authors and report numbers. Query size and result count are bounded; results are not used as instructions.

**Evidence state:** the helper, allow-listed tool, normalizer and unit tests are implemented in this branch. It is **not yet deployed or live-query verified**. The source registry therefore records NTRS as planned for operational evidence ingestion. No full-text download, bulk harvesting, citation-support scoring or claim validation is performed. Inspect the report itself, methods, revision, assumptions, references and distribution/copyright conditions before using it to support a scientific statement.

Authoritative API reference: [NASA NTRS OpenAPI](https://ntrs.nasa.gov/api/openapi/) · [NASA STI API documentation](https://www.sti.nasa.gov/docs/20221122_OpenAPI_Documentation.pdf).

## Evidence sources and limitations

| Source | Role | Important limit |
|---|---|---|
| NASA POWER | Ten-site and global candidate climatology | Meteorology: 0.5° × 0.625°; radiation: 1° × 1°. Not station data; multiple 5.55 km windows may share one native climate cell |
| Sentinel-2 L2A | Four Pakistan study-window scene records and four RGB quicklook-index entries; metadata rechecked 16 Dec | Acquisitions remain dated Sep/Oct 2026; index refresh does not imply new captures, calibrated arrays, mineralogy or brine detection; RGB is browse-only |
| Copernicus DEM GLO-30 | Terrain context for ten curated Earth regions | Digital surface model; selected windows, not global GLO-30 coverage |
| Copernicus DEM GLO-90 | Global land-inventory terrain screening | Screening index, not independent analog validation |
| NASA MOLA MEGDR | Nili Patera Mars reference | Selected window has 50.53% observed-cell coverage |
| University of Arizona HiRISE DTM | Nili Patera moving-dune stereo DTM reference | Full 1.01 m/pixel raster processed; separate local MOLA 64 ppd pair: 53 observed cells, elevation bias +2.67 m, MAE 7.20 m, RMSE 9.26 m. DTM footprint does not intersect the original MOLA AOI |
| NASA LRO LOLA | Shackleton Rim 80 m and separate 5 m Site04 products | Interpolated elevation and direct-return support are separate measures |
| NASA Diviner PRP V2.0 | Historical model-derived thermal and ice-stability-depth context | Not in-situ; depth QA, accessible-ice interpretation and resource claims remain open |
| NASA LROC WAC | Historical 100 m south-pole illumination-frequency products | 2010–2011 observation period; not a mission-date forecast or formal PSR delineation |
| LROC PSR Mosaic companion shapefile | Image-mosaic digitization of LOLA-derived South Pole PSRs >5 km² | 653 features in source; three intersect the project AOI; union IoU against full PGDA map = 0.954261; both rely on LOLA/horizon evidence, not independent ground truth |
| NASA Earthdata CMR / MODIS browse pack | Four public collection records: Terra/Aqua MODIS LST, MODIS annual land cover and MERRA-2 aerosol; recent MOD11A2 and MERRA-2 granule metadata queried for Koh-i-Sultan and Hispar | Catalogue/granule discovery only; no decoded science arrays. MOD11A2 scale factors, QA, day/night bands and fill values remain unprocessed. Terra MODIS acquisitions ceased 1 Dec 2026; transition to VIIRS VJ221A2/VJ121A2 is recommended |
| NASA PDS Search API | Federated Moon/Mars product catalogue queries | API returned HTTP 500 during the latest build; this is a service error, not evidence that archives lack products |
| PDS Geosciences ODE | Archive-specific MOLA, LOLA, Diviner and Nili Patera HiRISE DTM discovery | Metadata-only; uses live IIPT types and a separate east-expanded DTM search box; original MOLA comparison AOI is unchanged |
| USGS Astrogeology STAC | HiRISE RDR image-observation metadata around Nili Patera | Image observations are not stereo DTMs; no imagery assets are downloaded by discovery |
| GLiM / 2023 land cover | Retained-candidate context | Generalized layers, not field-validated geology |

ANALOG-X is a research and field-planning prototype, not an operational mission-safety tool. It has two distinct discovery scopes: a completed global Copernicus GLO-90 land-inventory screen (26,475 tiles; 5,852,396 windows) and a finer selected-region GLO-30 analysis across ten curated environments (7,290 windows). The curated ten-site atlas is not itself an exhaustive global GLO-30 search. ~925 m comparison terrain does not resolve rover-scale hazards; the selected MOLA window is coverage-limited; no mineral assays, independent labels, ANALOG-X physical field observations, rover trials or safety certifications are claimed.

Canonical source states live in [data/source_registry.json](data/source_registry.json). See [data sources](docs/DATA_SOURCES.md), [limitations](docs/LIMITATIONS.md) and the [Independent Operational Evidence Phase](docs/INDEPENDENT_OPERATIONAL_EVIDENCE_PHASE.md).

## Next research phase: mission-operational evidence

After the current software, data-provenance and scientific-validation gates are closed, the next phase is to demonstrate operational value rather than claim it in advance. Planned work includes: (1) qualified independent review of the 96 terrain cases and 41 ATFA site–experiment cases; (2) permitted, instrumented Pakistan field campaigns with GNSS, calibration, repeat measurements and sample provenance; (3) mission-window lunar illumination and uncertainty analysis plus co-located Mars terrain; and (4) pre-registered UGV/rover-analogue trials with route prediction, wheel slip, sinkage, energy and task-performance outcomes. This phase requires external experts, field access, equipment, funding and independent engineering review. It is not completed in the current release.

## Run locally

<pre><code>git clone https://github.com/usmanmughal96/analog-x.git
cd analog-x
python -m http.server 8000</code></pre>

Open [http://localhost:8000](http://localhost:8000). Live basemaps, imagery overlays and fresh remote-data requests need connectivity. The local science pack and deterministic tools are designed to work offline after the app has been cached once.
**Live shared backend:** [FastAPI on Vercel + Neon PostgreSQL](docs/OFFLINE_AND_BACKEND.md) · [API health](https://analog-x-api.vercel.app/health) · [API documentation](https://analog-x-api.vercel.app/docs) · [Data-source status](https://analog-x-api.vercel.app/api/v1/data-sources). Public catalogue, global-discovery summary, planetary archive metadata, CMR and NASA POWER snapshots are read-only; private shared field records remain bearer-token protected. Optional cloud Mission Director: [Cloudflare Workers AI](docs/AGENTIC_AI_SETUP.md).

## Repository map

| Path | Purpose |
|---|---|
| index.html and other HTML pages | Main console and research views |
| assets/ | Frontend styles and scripts |
| science/ | Transferability and analysis modules |
| scripts/ | Data ingestion, processing, validation and publication |
| data/ | Source records, derived products, validation and provenance |
| backend/ | Optional FastAPI / PostgreSQL service |
| agent-worker/ | Optional Cloudflare Workers AI service |
| tests/ | Regression and scientific contract tests |
| docs/ | Methods, source audits, deployment and research plans |
| .github/workflows/ | Data pipelines and GitHub Pages deployment |

Useful entry points: [Algorithm](docs/ALGORITHM.md) · [Methodology](docs/METHODOLOGY.md) · [Global validation](docs/GLOBAL_DISCOVERY_AND_VALIDATION.md) · [Independent-label protocol](docs/INDEPENDENT_LABEL_VALIDATION_PROTOCOL.md) · [AI disclosure](docs/AI_DISCLOSURE.md) · [NASA submission brief](docs/CHALLENGE_SUBMISSION_BRIEF.md).

## Server-side continuity

GitHub-hosted maintenance runs no longer depend on an open laptop or browser. A read-only health/contract watch runs every two hours; deterministic provenance/readiness generation, SUPARCO portal auditing and bounded NASA/Sentinel-2 context refreshes are scheduled nightly (Pakistan time). These are bounded jobs, not a continuously running AI coding agent. See [server-side automation, schedules, permissions and limits](docs/SERVER_SIDE_AUTOMATION.md) and the [continuity-watch run history](https://github.com/usmanmughal96/analog-x/actions/workflows/server-continuity-watch.yml).

## Optional free-tier AI research agent

An opt-in, once-daily GitHub Actions workflow can run GitHub Copilot CLI using the repository owner's included Copilot allowance (no external API key). It researches one backlog item, runs deterministic validators and opens a **draft PR only**; it cannot merge or deploy. It is disabled until the owner enables Copilot Free, sets a $0 hard-stop AI-credit budget and sets the repository variable `COPILOT_AGENT_ENABLED=true`. See [setup, billing safeguards and limitations](docs/COPILOT_FREE_AUTONOMY.md) and the [research backlog](docs/AGENT_RESEARCH_BACKLOG.md).

## Licence and attribution

Original ANALOG-X code and project text are MIT-licensed. NASA, Copernicus, Microsoft Planetary Computer, USGS, GLiM, EvK2CNR and other third-party datasets retain their own licences and attribution rules. Review [LICENSE](LICENSE) and the relevant source records before redistributing derived data.

<div align="center">

**ANALOG-X · Team X Æ A-Xii · Muhammad Usman Mughal**

Independent participant-built research prototype for NASA Space Apps Challenge 2026. Not an official NASA, ESA, SUPARCO or other agency product; not endorsed by those organisations.

[Live platform](https://usmanmughal96.github.io/analog-x/) · [Seven-slide demo](https://usmanmughal96.github.io/analog-x/demo.html) · [Official Space Apps brand guidance](https://www.spaceappschallenge.org/brand/)

</div>
