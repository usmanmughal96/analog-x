# ANALOG-X primary award closeout audit — 16 December 2026

**Scope:** Best Use of Science and Best Use of Data, with the NASA OSDR extension treated as supporting mission-sustainability evidence.  
**Status:** independent project audit for reviewer clarity; not a NASA judging score or award prediction.

## Executive readout

ANALOG-X is strongest when presented as a **research decision workflow** rather than a similarity map. It begins with a large, reproducible Earth terrain search, screens the retained candidates with environmental evidence, compares them against Moon/Mars products with explicit support/quality limits, and routes a named research task into a measurable Earth rehearsal plan.

The completed work is substantial:

- **26,475 / 26,475** Copernicus GLO-90 land tiles processed across 24 shards; **5,852,396** terrain windows evaluated.
- Separate **1,200-candidate Moon** and **1,200-candidate Mars** terrain shortlists.
- **2,391 / 2,400** retained windows enriched with land-cover context; **62** exposed-surface screen passes; **57** of those pass the coarse NASA POWER precipitation/humidity proxy.
- **53 source records → 88 declared artifact paths → 124 provenance links**; all 88 artifact paths resolve in the committed evidence graph. The graph explicitly contains zero inferred scientific-support edges and zero claim nodes.
- An Earth-process reference package of **18 source CSVs from five CC0 USGS releases**, plus a **45-centre / 12-country USGS PAAD** reference.
- A curated **15-study NASA OSDR biological mission-sustainability catalogue** covering lunar-material crop research, ISS/isolated-habitat crop systems and precision-health models, including the OSD-1010 human-derived gut-on-chip radiation-response model. OSDR API snapshot capture is implemented but still pending a successful acquisition run; biological science files have not been downloaded or reanalysed.

The project is **not** field-validated, does not have independent returned expert decisions, and does not claim planetary analogue accuracy. These facts are visible in this audit and should be stated plainly rather than hidden.

## Four Pakistan research leads — operational value

The four Pakistan sites give the platform a tangible research pathway. They are candidate study areas and desk-evidence leads, not confirmed planetary analogues, surveyed field sites or completed project field campaigns.

| Research lead | Task a team could rehearse | Evidence currently available | Next measurement that would make the case stronger |
|---|---|---|---|
| **Chagai small salt playas** | Evaporite / playa facies mapping; satellite-to-ground spectral sampling design | Sentinel-2 L2A spectral context and quicklooks; regional Copernicus terrain; historic NASA / USGS literature. A 1975 USGS source reports spot-test soil samples from Kuchakki Hamun, but it is not a modern georeferenced, calibrated assay table. | GNSS-linked facies polygons, VNIR/SWIR spectra, sediment grain size, XRD/XRF mineralogy and repeat observations across wet/dry conditions. |
| **Hamun-i-Mashkel** | Closed-basin, ephemeral-water and wet/dry sediment process mapping | Sentinel-2 spectral context and a regional terrain/climate profile; a named AOI is a search extent, not a surveyed hydrological boundary. | GNSS elevation transects, mapped shoreline / sediment facies, field moisture, grain size / mineralogy and repeat acquisition after distinct hydrological states. |
| **Koh-i-Sultan** | Volcanic landform / alteration-mapping methods and sample-provenance workflow | Regional Copernicus terrain and satellite context; a GSP-published 2024 study provides regional geological and field-sampling context. | Authorised outcrop observations, GNSS-linked rock / alteration spectra, petrography and lab chemistry tied to sample IDs. |
| **Hispar Glacier** | Cryosphere and ice/debris remote-sensing methods | Sentinel-2 and regional terrain context; published Pakistan glacier inventories and research are linked as institutional context. | Repeat GNSS-controlled terminus / debris observations, debris-thickness transects, surface temperature and calibrated field imagery. |

**Operational output:** a researcher can choose a named process, inspect the relevant Earth and planetary evidence, see the failure boundary, and identify the field or laboratory measurements needed next. The platform does not yet deliver a field-ready site authorisation, rover-safety rating or planetary-equivalence decision.

## Best Use of Science — evidence ledger

### Completed within the research/software boundary

1. **Global discovery and reproducibility.** The provider's land-tile inventory was processed completely: 26,475 / 26,475 tiles, 24 / 24 shards, zero reported tile failures, 5,852,396 terrain windows. The shortlist retains 1,200 candidates per planetary target.
2. **Environmental challenge to terrain-only matches.** Land-cover enrichment covers 2,391 / 2,400 shortlist rows (99.625%). Within the surface-assessed subset, 26 Moon and 36 Mars windows pass the exposed-surface screen. All 62 receive NASA POWER context; 57 pass the precipitation/humidity proxy and five do not.
3. **Interpretation of negative and unresolved results.** The Moon screen has 1,114 assessed exclusions and 60 unresolved rows; Mars has 1,159 assessed exclusions and five unresolved rows. Across both, the 65 unresolved rows are 55 cloud-obscured, nine without usable land-cover records and one below the valid-pixel threshold. Exclusions are heuristic screening outcomes, not false-analogue labels or model error; unresolved rows are not treated as failures.
4. **Process-level Earth-data reproduction.** USGS data support repeatable, within-study checks. The Lees Ferry campaign analysis preserves source-native units, paired coordinates and the distinction between empirical PI-SWERL fields and theoretical threshold columns. The Grand Canyon T3 audit reports higher active-sand total vertical change at 22 / 23 paired sites, with a median paired difference of +3.752 mm/year. These reproduce source-study patterns; they do not validate Mars transfer.
5. **Planetary-data QA and scale limits.** LOLA, MOLA and Diviner products are separately tracked by support, coverage, model/observation semantics and QA. The selected Nili Patera MOLA window has 50.53% observed-cell coverage (567 / 1,122 cells); the global cross-body comparison is about 925 m support and is not rover-scale.
6. **Task-specific transferability.** Ten curated Earth research environments and 41 experiment pathways across nine tracks connect the discovery layer to named methods, equipment and next measurements.

### Scientific limitations that remain open

- The two terrain metric families disagree substantially; ranking-file integrity is not accuracy, and feature-weight sensitivity changes the top candidate set.
- NASA POWER's 0.5° × 0.625° meteorological grid is coarser than the 5.55 km candidate windows; several windows can share one climate cell.
- The land-cover screen is applied to the retained 1,200 candidates per target, not all 5.85 million windows.
- The 45 PAAD entries are representative centres, not field polygons or universal positive labels. Nearest-centre proximity is not spatial intersection or process equivalence.
- A 13-centre ERA5 sensitivity cross-check is implemented for the five NASA POWER proxy exclusions and four systematically spaced pass controls per target. The first multi-location provider request was rejected; corrected single-location requests retain exact response/error payloads and stop after the first systemic error. No ERA5 data result is counted until all 13 rows pass the 99.5% daily coverage gate.
- No independent planetary analogue labels, spatial holdout results, AUC, precision, recall or validated classification accuracy are claimed.

## Best Use of Data — evidence ledger

### Source integration and traceability

The current source registry contains **53 source records** and the Science Library publishes **20 documents / 386 passages** (17/17 expected Markdown source references are present; retrieval recall diagnostics are not answer-accuracy metrics):
- 14 processed
- 4 partially processed
- 22 reference-only
- 8 metadata-only
- 3 planned
- 2 browse-only

The evidence graph resolves **88 / 88** declared artifact paths and contains **124** source-to-artifact declaration edges. It deliberately has **zero claim nodes** and **zero inferred supports/contradicts edges**. This is a source-to-repository provenance structure; it does not assert that every artifact independently validates a scientific claim.

### Earth and planetary evidence streams

- **Earth:** Copernicus GLO-90 global land-tile inventory, selected GLO-30 local terrain products, Sentinel-2 L2A surface-reflectance context, NASA POWER climatology, NASADEM cross-check and USGS process reference datasets.
- **Moon:** LRO LOLA elevation/count/uncertainty products, Diviner historical model-derived thermal context and mapped polar-shadow geometry. No accessible or mineable lunar ice is inferred.
- **Mars:** MOLA regional terrain and bounded HiRISE / CTX archive/product context. Product metadata and selected DTM diagnostics retain source and registration limitations.
- **Earth-process references:** 45 USGS PAAD centres and 18 source CSVs from five CC0 releases (including flux, threshold, moisture, wind, repeat topography, grain-size, mineralogy and geochemistry data).

### OSDR — supporting mission-sustainability extension

The NASA OSDR module curates **15 selected studies**:
- Apollo returned lunar fines and lunar-regolith-simulant crop studies;
- ISS pepper / tomato crop, microbiome, lighting and XROOTS root-zone systems;
- EDEN ISS Antarctic greenhouse operations;
- suborbital / spaceflight plant-stress studies;
- altered-gravity, radiation and social-isolation precision-health models.

OSDR is an additional biology and mission-systems evidence layer. It is not a geomorphic Earth analogue dataset and is not fed into the terrain ranking or ATFA scores.

The legacy NASA OSDR metadata/file-list API acquisition script and scheduled/manual workflow are implemented. The first complete API snapshot report is **not yet present** in this branch; it must not be described as a completed retrieval. Even after API snapshots succeed, response hashes will identify API response bytes, not source science files. The subsequent science-file download, file checksums, harmonisation, analysis and biological expert review remain separate steps.

## Validation-loop status — what is closed and what is not

| Loop | State | What the evidence supports |
|---|---|---|
| Global inventory and shortlist structure | **Closed internally** | Complete provider land-tile inventory; deterministic candidate counts / IDs / rank structure. |
| Source-to-artifact provenance | **Closed internally** | 53 sources, 88 present artifact paths, 124 declared links; no missing artifacts in the committed graph. |
| Environmental enrichment accounting | **Closed for the committed shortlist build** | 2,391 / 2,400 land-cover rows and 62 / 62 surface survivors with POWER context; known unresolved rows are reported. |
| Public Earth-process reproduction | **Completed within source-study scope** | Lees Ferry and Grand Canyon descriptive checks reproduced from public USGS releases. Not independent planetary labels. |
| Automated application / data contracts | **CI-verified when required workflows pass** | Browser/data contracts, APIs, schema checks and repeatable report builders. A passing CI run verifies code/data contracts, not scientific field validity. |
| Independent expert terrain review | **Open / release-gated** | 96 blind terrain packets prepared (48 Moon, 48 Mars); **0 external decisions received**. Reviewer invitations are blocked until the owner-controlled notice is complete. |
| Independent ATFA domain review | **Open / release-gated** | 41 cases prepared across 10 sites and nine experiment tracks; **0 external decisions received**. |
| Project physical field validation | **Open** | Structured project field ledger has **0 observations**, 0 registered field instruments and 0 raw field-file records. External literature and public datasets are not counted as ANALOG-X field observations. |
| Human user / field-operator trial | **Not documented** | No completed usability or operator trial with outcome records is claimed. |
| OSDR science-file analysis | **Open** | Catalogue curated; API metadata/file inventory capture pending; study science files not downloaded or reanalysed. |

### Why the expert-review loop cannot be closed by software

The independent-review release gate reports:
- reviewer instruments ready: true;
- owner data-handling notice complete: false;
- external invitations allowed: false;
- external ATFA reviews received: 0;
- independent binary labels received: 0;
- project field observations received: 0;
- ROC-AUC / accuracy claim allowed: false;
- project field-validation claim allowed: false.

The owner-controlled notice requires real values for custodian, private contact, retention, authorised access and compensation. The project team must supply these values; they cannot be invented by a software agent. Reviewers must then be qualified, receive authorised packets and return their own judgements. No data or decisions should be fabricated to turn the status green.

### Why the field loop cannot be closed with downloaded imagery

Satellite imagery, published reports and other organisations' field records can strengthen external context, but they cannot be relabelled as project-collected measurements. Field validation at the Pakistan candidate sites requires authorised access, safety and local permissions, a pre-registered measurement protocol, instrument calibration, GNSS/sample provenance, raw-file retention and independent review.

## Highest-value next actions

1. **Owner action:** complete the reviewer data-handling notice with the actual custodian, private contact, retention, authorised-access and compensation terms. Only then can the independent review invitation gate open.
2. **External review:** submit the blind terrain and ATFA cases to qualified independent reviewers; retain reviewer identity/qualification under the approved governance procedure, decisions, rationales and disagreement.
3. **Field evidence:** obtain site access and safety approval; register calibrated instruments; execute one paired process campaign (Chagai or Hamun is a practical starting candidate); upload GNSS-linked observations and original files with checksums.
4. **Data fitness:** finish live PDS / USGS AOI footprint and product-label accuracy checks before promoting archive metadata to processed science evidence.
5. **OSDR:** execute the API acquisition workflow; inspect study-level files / licences; download only openly available processed tables required by a preregistered crop / precision-health question; then publish an analysis and review it independently.

## What a judge can safely conclude

ANALOG-X has built a broad, traceable and uncertainty-aware Earth–Moon–Mars discovery and experiment-planning workflow. It demonstrates a reproducible global terrain search, staged environmental screening, selected planetary product QA, public Earth-process reproductions, task-specific Pakistan research pathways, and source-to-artifact traceability.

A judge should **not** conclude that the project has independently validated planetary analogues, collected site measurements, demonstrated rover safety, proved biological crop viability on the Moon or Mars, or completed human expert review. Those remain explicit next gates.

## Source links

- [Global Discovery Engine](https://usmanmughal96.github.io/analog-x/global-discovery.html)
- [Seven-slide demo](https://usmanmughal96.github.io/analog-x/demo.html)
- [Mission Control](https://usmanmughal96.github.io/analog-x/)
- [ATFA transferability workspace](https://usmanmughal96.github.io/analog-x/transferability.html)
- [Field Validation workspace](https://usmanmughal96.github.io/analog-x/field-validation.html)
- [Independent Review workspace](https://usmanmughal96.github.io/analog-x/independent-review.html)
- [OSDR Biological Analogs](https://usmanmughal96.github.io/analog-x/biological-analogs.html)
- [NASA OSDR](https://osdr.nasa.gov/bio/repo/)
- [USGS PAAD proximity audit](PAAD_CANDIDATE_PROXIMITY_AUDIT.md)
- [USGS Earth-process analysis](USGS_AEOLIAN_PROCESS_REFERENCE_ANALYSIS.md)
- [Methodology](METHODOLOGY.md)
