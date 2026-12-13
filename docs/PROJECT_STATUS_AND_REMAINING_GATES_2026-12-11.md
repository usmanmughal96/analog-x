# ANALOG-X project status and remaining evidence gates

**Audit date:** 11 December 2026  
**Repository snapshot:** main after provenance repair PR #106

## Executive assessment

ANALOG-X has implemented a substantial evidence-processing and research-planning system. The global GLO-90 terrain inventory is complete at the tile/window-discovery layer, a ten-site experiment-transferability catalogue exists, field measurement protocols and a strict empty capture bundle are ready, and the Moon/Mars source QA pipelines are materially developed.

Several remaining items require new observations, external permissions, an operator-declared mission interval, source-owner clarification or genuinely independent people. Software cannot manufacture those facts.

## System field inventory — exact formal-contract counts

There is no single universal field schema for every dataset in the application. The counts below describe the current formal field-science and evidence contracts, not every column in every raster, CSV, STAC item or third-party product.

| Inventory | Count | What it means |
|---|---:|---|
| Scientific field-measurement domains | **11** | Original ten domains plus geotechnical mobility: penetration resistance, shear response, bulk density and controlled wheel/track soil-bin surrogates. Planned only; 0 measurements. |
| Planned field campaigns | **4** | Candidate campaign plans, not executed field trips |
| Preplanned station slots | **12** | Planned stations, not measured sites |
| Strict measurement JSON Schema | **118 property declarations** | 11 top-level properties plus 107 nested property declarations across the reusable definitions |
| Distinct property names in that schema | **111** | Unique names after de-duplicating repeated nested names |
| Observation definition | **21 properties** | One observation record's station, time, geolocation, linked measurements, provenance, interpretation and review |
| Measurement definition | **17 properties** | One reading's domain, method, UTC, unit, value, instrument, uncertainty, detection limit, repeats and QA |
| Geolocation definition | **13 properties** | WGS84 position, accuracy, method, frame/epoch, elevation/reference, GNSS fix and check-point context |
| Instrument definition | **12 properties** | Identity, model/serial, measurement role, calibration, checks, operator and supported units |
| Sample definition | **17 properties** | Material, method, depth, mass, collector, time, permissions, container/seal, custody and file links |
| Other nested definitions | **27 properties** | Uncertainty (5), custody event (6), raw file (8) and reviewer record (8) are reusable nested structures, separate from measurement domains |
| FastAPI record input | **13 explicitly declared base fields** | Pydantic allows additional fields and stores them in the JSON payload; it is not a substitute for the strict nested measurement validator |
| Registered evidence sources | **50 records** | Each source has provider/state/coverage/limitations and declared artifact links |
| Source-registry metadata keys | **53 distinct names** | Union of the metadata keys present across source records; individual source records use only a subset |
| Mission Director tools | **12 allow-listed tools** | Original nine science tools plus read-only NASA PDS context/collection discovery, USGS Astrogeology ARD STAC collection/item metadata discovery and NASA NTRS citation/abstract search. Worker deployment remains unverified; no asset downloads, full-text downloads or actuation. |
| Science Library | **166 BM25 passages** | Eight approved project documents; lexical retrieval, not a vector index or scientific truth score |
| Roman technical references | **22 pinned entries** | Observatory/WFI/Coronagraph engineering reference records |
| Roman parser fixtures | **3 representative files** | CCSDS OEM 2.0 + two ECSV 1.0 formats pass structural/parser tests; reference-only, not mission or calibration data |
| Space Intelligence evaluation cases | **15 cases** | Specification only; model evaluations have not yet been run/scored |

**Geotechnical mobility update:** the equipment matrix now includes a planned eleventh domain. The core measurement schema accepts `geotechnical_mobility`, while a separate strict `geotechnical_trial_schema.json` captures cone/shear/density and controlled wheel/track setup. The readiness report records zero such measurements. This does not establish rover mobility or lunar soil equivalence.

**Counting note:** nested property declarations may reuse a property name in different object types. That is why the schema contains 118 property declarations but 111 distinct names. The 13 FastAPI base fields are not added to the 118: that endpoint is a separate transport/storage contract, supports extra JSON payload keys, and does not yet enforce every nested scientific schema rule server-side.

## Current status

| Workstream | Status on 11 Dec 2026 | Evidence and remaining gate |
|---|---|---|
| Global Earth analog discovery | Global terrain inventory complete; environmental interpretation bounded | 26,475 GLO-90 tiles and 5,852,396 terrain windows evaluated. Generated 19 Nov 2026. Shortlists retain 1,200 windows per target, not every evaluated window. Land-cover enrichment is restricted to the shortlist: 2,391/2,400 records processed; 62 exposed-surface leads; 57 climate-proxy passes. Refresh the ageing run and broaden independent geological/process evidence. |
| Planet-specific data quality and uncertainty | Substantial QA; incomplete uncertainty budget | Moon: 5 m LOLA Site04 terrain with count, slope, elevation-RMS and slope-RMS support; historical WAC illumination; Diviner PRP QA accounting. Mars: MOLA observed-cell support and two controlled CTX DTM comparisons. Registration, reference-frame, temporal and model uncertainty remain. |
| Experiment-level transferability | Framework implemented | Ten-site analysis covers nine experiment tracks for Moon and Mars. It is an experiment-planning diagnostic, not a universal analog score or independent validation. Qualified review and process-specific field evidence remain absent. |
| Field equipment and measurement planning | Planning implemented | Four candidate campaigns, twelve preplanned station slots, eleven measurement domains and their equipment/method/check requirements. Field authorization and governance evidence are not recorded. |
| Actual field observations | Not started | Measurement bundle contains zero observations, zero registered instruments, zero calibration records, zero samples and zero raw-file manifests. |
| Independent expert review | Review instruments prepared; reviews not received | 96 blind terrain cases and 41 ATFA site-by-experiment cases. Zero returned external decisions and zero independently adjudicated binary labels. The owner-controlled data-handling notice remains incomplete; invitations remain blocked. |
| Reproducible evidence record | Core provenance graph implemented; refresh defect fixed | 50 sources, 76 declared artifacts and 112 explicit source-to-artifact edges. All 76 artifacts are present. PR #106 merged the single-index-snapshot builder and updates the SUPARCO refresh workflow to rebuild the graph after refreshing audit data. Zero scientific claim nodes and zero inferred supports/contradicts edges. |
| GNSS survey measurements | Protocol ready; no measurements | Requires a permitted campaign, survey-grade receiver, reference/check point, occupation/repeat design, instrument log and calibrated uncertainty. Phone GPS is not survey-grade. |
| Soil and sediment sampling | Protocol ready; no samples | Requires land/environmental permission, sample IDs, collection method, custody, storage, laboratory chain and disposal plan. |
| Grain-size distributions | Protocol ready; no ANALOG-X samples | Requires authorized representative samples, calibrated sieve/balance or validated laser method, replicates and mass-balance reporting. Existing USGS reference distributions are not project field samples. |
| Mineralogical and spectral observations | Protocol ready; no project measurements | Requires a calibrated spectrometer or laboratory method, dark/white references, geometry, standards and spectral-library provenance. GSP publications are regional context, not project measurements. |
| Vegetation and biocrust | Protocol ready; no project observations | Requires a trained observer or repeatable cover protocol, seasonal context, photo rights and separation of vegetation, biocrust and bare surface. |
| Surface roughness and slope | Remote terrain products processed; field microtopography absent | Global terrain support is about 925 m; Site04 is a separate 5 m lunar DEM. Neither establishes rover-scale hazards. Field microtopography needs defined transects/footprints and calibrated equipment. |
| Moisture and temperature | Remote/climate context exists; no project station series | Requires calibrated probes, depth/height, time, shielding, equilibration, repeats and instrument IDs. NASA POWER and modelled Diviner values are not local field measurements. |
| Repeat measurements and calibration | Contract specified; no instrument records | Register instruments, calibration certificates/checks, pre/post checks, operators, conditions, repeat groups and drift decisions. |
| Timestamp and sample provenance | Schema and validator implemented; empty bundle | Record contract supports UTC timestamps, coordinates, units, uncertainty, sample custody, instrument/calibration IDs, photo/raw-file hashes and reviewer fields. Populate only from real authorized records. |
| Independent field-scientist review | Not received | Requires a qualified, independent reviewer with method/units context and a traceable decision. Another LLM prompt is not specialist review. |
| Actual mission-window SPICE illumination | Pipeline exists; mission-specific run pending | The 2027 calendar-year artifact is exploratory, not operator-declared. It uses hourly samples and nine Site04 horizon checkpoints. Supply actual UTC start/end, platform/observer assumptions and suitable kernels before producing a mission-specific result. |
| Expand lunar spatial sampling | Limited pilot | Nine local-horizon checkpoints inside the Site04 16 km DEM. Expand only where DEM, masks, horizon support and uncertainty layers provide coverage; do not extrapolate the patch to all of Shackleton. |
| Local-horizon and terrain-registration uncertainty | Partly propagated | DEM elevation RMS is included in deterministic one-RMS target/observer sensitivity scenarios. Horizontal registration, observer-height uncertainty, error covariance, spatial correlation, narrow obstacles and interpolation error remain incomplete. |
| Diviner model-fit/calibration/thermal uncertainty | QA accounting passed; interpretation limited | Shackleton PRP QA accounts for 2,880,000 source records and checks temperature/ice-depth coverage, censoring and spatial-block bootstrap reproducibility. The PRP contains model-derived quantities; a full fit/calibration/thermal uncertainty budget and source-native diagnostics remain. |
| Independent lunar cartography and thermal review | Not received | Obtain separate reviews from qualified lunar cartography/LOLA and Diviner/thermal specialists. Product agreement is not expert review or ground truth. |
| Shackleton Atlas quality code | Value verified; semantics unresolved | LROC Atlas Shackleton record publishes Data Quality = 1. The reviewed record does not define the code. Preserve the raw value; do not call it good/bad/confidence until an authoritative legend or LROC clarification is available. |

## Important quantitative limitations

### Global discovery is complete at one layer, not every scientific layer

The global terrain sweep processed the public GLO-90 inventory and evaluated 5.85 million windows. The artifact states that GLO-90 is a digital surface model containing vegetation, buildings, snow and ice. It does not measure lithology, mineralogy, regolith strength, dust, illumination, radiation, water/ice, subsurface resources or trafficability. The secondary terrain descriptor family is derived from the same DEM and is not independent-source validation.

The published diagnostic reports weak agreement between the two same-DEM descriptor families: Moon top-25 overlap 1/25 and Spearman rho 0.0291; Mars top-25 overlap 1/25 and rho -0.0146. Weight perturbations also change top-ranked membership. Treat ranks as search leads, not validated analog probabilities.

### Mars CTX–MOLA offsets remain unresolved

The Nili Patera review reports provider QA means around +122.5 m and +124.6 m for the two selected CTX DTMs. Paired observed-cell calculations report biases around +122.4 m and +126.3 m. High spatial correlation does not make the absolute offsets acceptable. Keep both products flagged for source/reference/registration review; do not silently bias-correct. The products are MOLA-controlled, so mutual agreement is not independent vertical validation.

### Lunar products answer different questions

The Site04 LOLA DEM and RMS layers characterize a bounded terrain patch. LROC WAC illumination is historical context. The SPICE local-horizon model is a geometric simulation at nine points. Diviner PRP values are model-derived thermal/resource products. They must remain separate and retain their support, epoch, assumptions and uncertainty. A mapped PSR polygon, cold modelled temperature or geometric shadow does not prove water ice, landing safety or rover access.

### The Atlas code is not a scientific grade until its dictionary is found

The LROC Shackleton record confirms the raw value 1 alongside coverage and geometry attributes. That verifies what the Atlas publishes, but it does not define the code. Keep it uninterpreted until an authoritative legend, schema or LROC maintainer response is available.

## Work that can continue without inventing observations

1. Re-run the failed Earth-observation refresh after the upstream Planetary Computer SAS-token endpoint recovers. The 11 December attempt returned repeated HTTP 502 responses during Sentinel-2 quicklook retrieval; preserve prior validated outputs until a complete run passes. The same audit window recorded a no-response `RemoteDisconnected` for the legacy Coastal page; the validator now recognises this exact class of transient transport failure while continuing to require every current Space 4 Climate page to return HTTP 200.
2. Archive the controlled 4/6/8 candidate results. Exact enumeration and HiGHS MILP are complete and match at all three sizes; local QAOA has 4/6 reports but the 8-candidate job was cancelled without a QAOA artifact. The remaining quantum gate is a profiled, bounded 8-candidate rerun. This is synthetic optimisation research, not planetary validation.
3. Expand Site04 sampling after a DEM coverage/support audit; publish checkpoint locations, coverage and uncertainty rather than merely increasing point count.
4. Add Diviner model-fit/calibration uncertainty only when source-native diagnostics support it.
5. Execute an agent evaluation set around missing-data abstention, source citations, scale/domain errors and provenance before increasing model autonomy.

## Inputs that require the project owner or outside specialists

| Required input | Why software cannot supply it |
|---|---|
| Actual mission UTC interval and mission geometry | A calendar-year demo is not an operator mission plan. Do not invent dates. |
| Field access, permits, qualified field lead, risk/emergency plan and instrument access | These are real-world authorization and safety decisions. |
| Instrument IDs and calibration records | These must come from the physical instruments and operators. |
| Actual samples, GNSS, spectra, grain-size, moisture and temperature records | These must be collected, time-stamped and preserved in the field. |
| Completed reviewer data-handling notice and private archive governance | The owner must verify custodian, contact route, retention/deletion, authorized roles and compensation/reimbursement. Do not guess private details. |
| Qualified external reviewer decisions | Reviewers must be independent and competent for the domain; an LLM critic is not sign-off. |
| Cloudflare deployment credentials | Needed to deploy the optional hosted Worker and verify live health/analyze endpoints. Store credentials as repository secrets, never in chat. |
| IBM Quantum API key and instance | Needed only for an actual IBM QPU run; local statevector QAOA needs no credentials. |

## Release language

Supported: “global terrain candidate discovery”, “experiment-level transferability screening”, “field protocol ready”, “bounded Space Science Intelligence”, “exploratory lunar illumination baseline” and “model-derived Diviner thermal context”.

Not supported: “globally validated analogs”, “field validated”, “independent expert approved”, “mission-specific forecast” without an operator interval, “water ice confirmed”, “rover safe”, “quantum advantage”, “AGI achieved” or “superintelligence achieved”.

## Primary in-repository evidence

- Global inventory: data/global_discovery/global_discovery.json
- Experiment transferability: data/transferability/transferability.json
- Mars CTX quality: docs/MARS_CTX_DTM_QUALITY_REVIEW.md
- Lunar evidence: docs/LUNAR_SOUTH_POLE_OPERATIONS_EVIDENCE_PLAN.md
- Diviner QA: data/moon/shackleton_diviner_qa.json
- 2027 illumination baseline: data/moon/shackleton_2027_calendar_year_illumination_baseline.json
- Field readiness/bundle: data/field_validation/measurement_readiness.json and data/field_validation/measurement_bundle.json
- Reviewer gates: docs/INDEPENDENT_REVIEWER_GUIDE.md and docs/REVIEWER_DATA_HANDLING_NOTICE_TEMPLATE.md
- Provenance graph: data/provenance/evidence_graph.json and docs/EVIDENCE_PROVENANCE_GRAPH.md
- Provenance refresh fix: merged PR #106

## NASA NTRS addition — branch status

The Mission Director source now contains a twelfth bounded tool, `search_nasa_ntrs`, using NASA STI's public citations search endpoint. URL construction and response normalization are covered by Worker unit tests. The tool returns citation metadata and abstracts only, with canonical citation pages; it does not download full text or validate claims. It is not yet deployed or live-query verified. Source registry state remains `planned` until an operational query and response audit are completed.
