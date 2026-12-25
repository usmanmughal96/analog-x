# ANALOG-X Research Maturity and Global Impact Register

**Snapshot:** 25 December 2026  
**Assessment type:** evidence-based project self-assessment; not an external audit, TRL certification, NASA endorsement or impact evaluation.

## Executive verdict

ANALOG-X is an **evidence-rich research prototype** with a strong data-engineering and source-reproducibility base. Its global data footprint is real and inspectable. Its scientific transfer claims, field validation, independent review, operational utility and external adoption are not yet demonstrated.

The defensible contribution today is a public workflow that connects planetary and Earth datasets to task-specific rehearsal questions, shows where analogy transfer can fail, and identifies the next measurements needed. It is not a validated global analogue classifier, rover safety system, or mission-authorised site-selection tool.

## 1. Maturity rubric

The levels below are an internal project rubric. They are not NASA Technology Readiness Levels and should not be presented as a formal TRL assessment.

| Level | Meaning | Evidence required |
|---:|---|---|
| 0 | Not started | No implementation, data or approved protocol |
| 1 | Designed / catalogued | Research design, source metadata, schemas and tests exist |
| 2 | Reproducible prototype | Real inputs are processed; outputs and limitations can be regenerated |
| 3 | Integrated and repeatable | Multiple independent source families and end-to-end workflow repeat reliably |
| 4 | Independently evaluated | Qualified external reviewers and blind, spatially held-out evidence support bounded claims |
| 5 | Operationally demonstrated | A real operator or research team uses it in a controlled field/mission-rehearsal decision and outcomes are independently measured |

## 2. Current maturity profile

| Dimension | Level | Evidence already present | What prevents the next level |
|---|---:|---|---|
| Global terrain discovery and data engineering | **3 / 5** | 26,475 / 26,475 Copernicus GLO-90 land tiles processed; 5,852,396 terrain windows; reproducible candidate and data-contract workflows | Independent source-family robustness, scientific labels and an external replication |
| Earth field-process reference data | **2 / 5** | Five USGS CC0 releases, 18 checksummed CSVs, source-native process summaries; additional bounded Grand Canyon datasets | Harmonised task definitions, verified spatial footprints, source-author clarification and independent aeolian review |
| Moon/Mars product integration and QA | **2 / 5** | Selected LOLA, Diviner, MOLA, HiRISE and CTX products; explicit resolution, coverage and source-quality boundaries | Co-located independent vertical references, uncertainty propagation and specialist planetary review |
| Transferability / analog evaluation | **1 / 5** | ATFA framework, 10 Earth environments, two target bodies, nine task tracks; 96 blind terrain cases and 41 ATFA cases prepared | Zero returned expert decisions; no independent labels or spatially blocked accuracy estimate |
| AI / JEPA / foundation models | **1 / 5** | JEPA research design, readiness audit, fail-closed EIG-to-QUBO bridge, Prithvi input requirements | No trained JEPA checkpoint, inference, calibrated uncertainty, spatial/temporal holdout or Prithvi run |
| Project-owned field validation | **0 / 5** | Field protocols, schemas, station/equipment plans and offline capture kit | Zero project-specific candidate-site observations, registered instruments or raw field files |
| Independent review and scientific adoption | **0 / 5** | Review packets and governance tooling prepared | Owner notice incomplete; zero returned terrain or ATFA decisions; no confirmed external institutional deployment recorded |
| Mission-operational utility | **0 / 5** | Experiment pathways and future rover/UGV test design | No named platform-specific engineering envelope, instrumented trial, blind outcome or operational decision study |

**Overall label:** research prototype, with stronger engineering maturity than scientific-validation or adoption maturity. A single averaged score is intentionally not reported: averaging unlike dimensions would hide the field/review bottlenecks.

## 3. Global reach: what is demonstrated, and what is not

### Demonstrated global data footprint

- The global terrain inventory spans **26,475 / 26,475** enumerated Copernicus GLO-90 land tiles across 24 processing shards and evaluates **5,852,396** terrain windows. This is global-scale dataset processing, not global field coverage.
- The external USGS PAAD reference layer contains **45 representative dune-field centres across 12 countries**. These are reference centres, not 45 verified ANALOG-X experiments or users.
- The platform joins selected Earth, lunar and Martian data products and public NASA/USGS/USAP research references.
- Four Pakistan research windows are documented as candidate field-rehearsal settings: Chagai, Hamun-i-Mashkel, Koh-i-Sultan and Hispar. None is represented as a confirmed planetary analogue or a completed ANALOG-X field campaign.
- Public code, methods, schemas, evidence registers and the GitHub Pages research workspaces are available for inspection and reuse. Individual source datasets retain their own licences and attribution requirements; the repository's MIT licence does not relicense third-party data.

### Worldwide adoption and real-world impact

**Not demonstrated yet.** The current project records do not establish external institutional deployment, independent scientific review, third-party field use, publications citing ANALOG-X, or a mission decision changed by the platform. The prepared review packets have zero returned decisions and the project field ledger has zero physical observations.

Do not substitute any of the following for impact:
- global tile counts or country coverage;
- repository visits, clones or automated crawls without verified human/use context;
- NASA/USGS/USAP source inclusion as though those agencies endorsed the project;
- internally generated test records as independent user feedback;
- a Global Nominee status as proof of scientific adoption or mission utility.

## 4. Public impact measurement plan

The [machine-readable external-use register](../data/impact/external_use_register.json) starts empty by design. Add an entry only when the event has a verifiable artefact and permission to disclose it.

| Impact dimension | Evidence to collect | Minimum proof before claiming impact |
|---|---|---|
| External research use | Named institution/team, module used, research question, date and public reference or approved private confirmation | Verifiable confirmation from the external user; distinguish pilot evaluation from sustained use |
| Independent scientific review | Reviewer role/qualification, blinded case IDs, signed decisions, rationale and disagreement record | Completed governance notice and returned review packet; report scope and reviewer agreement |
| Citations and reuse | DOI, paper, report, code fork or dataset citation | Published citation or an independently traceable derivative |
| Field impact | Protocol executed, site permissions, GNSS stations, calibrated instruments, raw files and QA | Reproducible field bundle plus independent review; keep ANALOG-X observations separate from external datasets |
| Operational value | Baseline-vs-ANALOG-X site choice, predicted vs observed task outcome, time/cost/error measures | Pre-registered comparison and blind outcome assessment |
| Public engagement | Unique human sessions, repeat sessions, geography at coarse country level, downloads and feedback | Privacy-preserving analytics with bot filtering and retention notice; do not treat raw page hits as research adoption |

### Initial public snapshot

The repository currently has **1 GitHub star and 0 forks** in the API snapshot used for this assessment. These are low-signal public-interest indicators only, not proof of global research adoption. No verified third-party institutional deployments or outcome-changing use cases are entered in the project impact register.

## 5. Highest-value work to advance maturity

### P0 — unlock independent review

1. Complete the owner-controlled reviewer data-handling notice with actual custodian, secure contact route, retention period, authorized roles and compensation terms.
2. Invite qualified planetary geomorphology, aeolian-process, lunar-terrain and field-method reviewers through the approved route.
3. Collect signed, evidence-backed decisions for the existing 96 terrain and 41 ATFA cases. Keep insufficient-evidence and disagreement labels; do not force binary labels.
4. Preserve spatial grouping and class-balance gates before calculating any AUC, accuracy or generalisation metric.

### P0 — establish one project-owned field experiment

Use the draft **AX-PAIRED-HAMUN-001** as the first bounded field campaign only after access, security, safety, local-partner and instrument-calibration gates are satisfied. Compare the ANALOG-X-selected window with an independently expert-selected comparator. Pre-register boundary-mapping error, GNSS method, transect design, moisture/electrical-conductivity methods, grain-size sampling, repeat timing and exclusions. Archive raw files and checksums. Do not call it field validation until data are collected and independently reviewed.

### P1 — add a real Mars environment evidence stream

NASA PDS lists the Mars 2020 MEDA Environmental Calibrated Data Collection (DOI **10.17189/1522849**), with collection metadata spanning 19 February 2021 to 14 September 2026 in PDS collection version 17.0. The archive provides per-sol sensor CSV products and XML labels. The present ANALOG-X branch registers MEDA as metadata-only: raw inventory and science files have not been ingested or analysed.

Recommended intake:
- acquire the PDS collection inventory and bundle documentation, then record the exact version and SHA-256;
- begin with calibrated wind, air/ground temperature, pressure, humidity and radiation/dust products, and derived products where the PDS README recommends them;
- retain per-sol product labels, time conversions, units, invalid/missing fields and version numbers;
- exclude humidity data before Sol 63 and wind data before Sol 36 from scientific analyses, as required by the PDS archive guidance;
- analyse a declared Sol/time sample first, then broaden only after schema and QA checks.

MEDA is not an Earth-field substitute: Mars atmosphere, pressure, gravity, dust and instrument context differ. Use it to define and compare process regimes, not to copy Earth thresholds directly onto Mars.

### P1 — complete Antarctic field references

Two further USAP-DC records are added to the metadata register:
- **10.15784/602087:** drone-borne visible/near-IR reflectance over wet and dry McMurdo Dry Valleys soils, approximately 960–1700 nm at ~6 nm spectral resolution; listed 52.8 MB CSV ZIP; CC BY 4.0.
- **10.15784/602080:** laboratory field-capacity measurements for McMurdo Dry Valleys soils; listed CSV; CC BY 4.0.

These are metadata-only until raw payloads are downloaded, checksummed, parsed and schema-audited. The useful scientific join is spectra ↔ measured soil moisture ↔ soil electrical conductivity / field capacity, where exact co-location and sampling support permit. The existing three USAP records also remain metadata-only.

### P1 — close climate and terrain source sensitivity

The ERA5 cross-check implementation already exists, but the 13-centre retrieval and full-coverage output are still pending. Run it as a bounded diagnostic and preserve the fact that reanalysis is not ground truth. Separately compare selected Earth GLO-30 terrain diagnostics with AW3D30 or another independently produced DEM after co-registration and native-support checks. Do not re-rank from mismatched grids.

### P1 — create temporal Earth-observation inputs before JEPA inference

Build co-registered, QA-screened multi-date HLS/Sentinel-1/Sentinel-2 chips for declared candidate windows with cloud/shadow masks, acquisition geometry, timestamps and spatially blocked train/validation/test splits. Then benchmark a simple classical temporal baseline before JEPA. A model architecture and EIG bridge are not a trained model or prediction result.

### P2 — test operational usefulness

Name a specific UGV/rover analogue and engineering envelope. Compare expert-selected, conventional imagery-selected and ANALOG-X-selected sites under the same task and instruments. Pre-register route-prediction error, mapping error, wheel slip, sinkage, traction, energy, task completion and repeatability. Obtain independent engineering and planetary-science review before any operational-suitability claim.

## 6. A defensible global-impact claim for public use

> ANALOG-X is a public research prototype that processes a global Copernicus land-terrain inventory, links selected Earth, Moon and Mars evidence, and turns candidate environments into task-specific field-rehearsal plans with explicit transfer limits. Its reference evidence includes USGS planetary aeolian sites spanning 12 countries and measured Earth-process datasets. Independent reviews, project-owned field observations and third-party operational adoption are still pending; the platform does not claim validated planetary analog accuracy or rover safety.

## 7. Release gate

The project may advance its public impact status only when the external-use register is updated with evidence. The project must not self-award an impact tier from its own page views, internal test results, source counts or generated reports.

Related records:
- [Scientific validation gap register](SCIENTIFIC_VALIDATION_GAP_REGISTER.md)
- [Operational readiness and validation gates](OPERATIONAL_READINESS_AND_VALIDATION.md)
- [Primary awards closeout audit](PRIMARY_AWARDS_CLOSEOUT_AUDIT_2026-12-16.md)
- [External ground-reference evidence](EXTERNAL_GROUND_REFERENCE_DATA.md)
- [NASA MEDA intake specification](MARS_MEDA_DATA_INTAKE.md)
- [Machine-readable maturity record](../data/impact/research_maturity.json)
- [External-use ledger](../data/impact/external_use_register.json)
