# ANALOG-X scientific validation and external-review status
**Evidence snapshot:** 29 December 2026  
**Purpose:** operational status and public-source crosswalk only. This file does not contain reviewer decisions, new labels, or an unpublished NASA Data to Discovery proposal.

## What exists now

| Evidence stream | Records | Verified state |
|---|---:|---|
| NASA-documented analogue reference cases | 13 | Literature/training contexts are documented; no verified comparison footprint or independent benchmark label |
| Blinded terrain review packet | 96 cases | Ready for external review; 0 returned decisions |
| ATFA site–experiment review packet | 41 cases | Awaiting domain review; 0 returned decisions |
| Task-specific hard-negative hypotheses | 7 | Candidate failure hypotheses only; 0 accepted negative labels |
| External catalogue | 16 records | All source-marked Draft; 7 point-only records and 9 with withheld coordinates; 0 verified field polygons |
| USGS PAAD | 45 reported aeolian analogue sites | Useful external reference data; point/attribute records are not task-specific truth labels |
| Physical field evidence | 0 observations | Field protocol, measurement schema, equipment matrix and campaign plan exist; field collection has not started |

**Do not collapse these streams.** The 13 literature cases are not the same cases as the 96 blinded terrain packet or the 41 ATFA site–experiment packet. The 7 hard-negative hypotheses are not negative labels. A site can be an analogue for one operational task and a poor analogue for a different physical-process task.

## Primary evidence additions for the 13 literature cases

The original record remains at `data/validation/known_analog_reference_cases.json`. The following sources strengthen reviewer context; they do **not** settle an adjudication.

| Case | Evidence to put in front of the reviewer | What it supports — and what it does not |
|---|---|---|
| Atacama, Chile | NASA's 2017 ARADS field report and the 2019 drilling / life-detection campaign papers: https://astrobiology.nasa.gov/news/nasa-tests-life-detection-drill-in-the-mars-like-atacama-desert/ · DOI: https://doi.org/10.1089/ast.2021.0174 | Strong support for instrument, drilling, sample-transfer and life-detection rehearsal in a hyperarid site; not a universal terrain or climate equivalence label. |
| Svalbard / Bockfjord | NASA NTRS paper on the Spitsbergen analogue for Comanche carbonate at Gusev: https://ntrs.nasa.gov/citations/20110003451 | Supports a specific Mg–Fe carbonate / hydrothermal comparison; reviewers must verify the exact Bockfjord facies and field footprint. |
| University Valley | University Valley dry-permafrost / ground-energy paper: https://www.cambridge.org/core/journals/antarctic-science/article/climate-and-energy-balance-of-the-ground-in-university-valley-antarctica/432141245F43EF744DD8ABDB56580A5F | Supports ice-cemented ground / dry-permafrost comparison; not a blanket Mars analogue and not a substitute for site-level ice measurements. |
| McMurdo Dry Valleys | Mars fluvial-process comparison: https://doi.org/10.1017/CBO9780511712258.005 · USGS terrestrial-analogue overview: https://www.usgs.gov/science/science-explorer/planetary-science/terrestrial-analogs | Supports selected cold-desert, cryosphere and meltwater-process work; environmental differences and microclimate must be explicit. |
| Kīlauea, Hawaiʻi | NASA Planetary Analog Explorer: https://science.nasa.gov/solar-system/analog-explorer/ | Supports volcanic / lava-cave process and field-method context. It does not establish lunar or Martian environmental equivalence. |
| Northern Iceland | NASA Artemis II geology-training account: https://science.nasa.gov/missions/artemis/nasas-artemis-ii-crew-uses-iceland-terrain-for-lunar-training/ | Direct evidence for crew geology training and basalt/breccia interpretation; training relevance is not a quantitative terrain-match label. |
| Hawaiian Apollo geology sites | NASA Apollo XIV geology training account: https://science.nasa.gov/resource/apollo-xiv-geology-training-hawaii/ | Supports field-traverse and lunar-geology training. Exact routes and the site-specific footprint remain to be recovered. |
| Medicine Lake lava caves | NASA Planetary Analog Explorer: https://science.nasa.gov/solar-system/analog-explorer/ | Supports lava-cave survey and concealed-void detection workflow context; no geometry/scale equivalence is implied. |
| Death Valley | NASA Planetary Analog Explorer, “Rocky Reconnaissance: California and Mars”: https://science.nasa.gov/solar-system/analog-explorer/ | Supports actual rover hazard-avoidance rehearsal context. It does not certify vehicle-specific safety or mechanical equivalence. |
| Pilot Valley, Utah | NASA Planetary Analog Explorer, “Looking for Life: Utah and Mars”: https://science.nasa.gov/solar-system/analog-explorer/ | Supports salt/perchlorate and habitability-protocol context; mineral occurrence and concentration require site-specific confirmation. |
| Lake Salda, Türkiye | NASA Earth Matters site comparison: https://science.nasa.gov/blogs/earth-matters/2021/02/17/what-a-lake-in-turkey-can-tell-us-about-mars/ · 2023 preservation paper DOI: https://doi.org/10.1089/ast.2022.0111 · 2026 hydromagnesite process paper DOI: https://doi.org/10.1029/2025JE009627 | Stronger mineralogical, depositional and biosignature-preservation literature for a Jezero-related question. Still facies-specific; no general Jezero equivalence label. |
| Verde Valley, Arizona | NASA Planetary Analog Explorer, “Looking for Life: Arizona and Mars”: https://science.nasa.gov/solar-system/analog-explorer/ | Supports biosignature-preservation research context; it is not direct evidence of Martian habitability or life. |
| Vikursundar / Askja, Iceland | NASA Planetary Analog Explorer, “Land Ripples: Iceland and Mars”: https://science.nasa.gov/solar-system/analog-explorer/ | Supports repeat drone-DTM monitoring of slow gravelly ripples; NASA notes the Martian ridges shown are about ten times larger, which should be part of the review criterion. |

## Candidate hard negatives: keep as hypotheses

The current seven task-scoped controls are:
1. **Río Tinto** — possible mineralogical lookalike, but depositional-process equivalence to Meridiani may fail.
2. **Boulby Mine** — evaporite mineral similarity, but an engineered underground mine is not an exposed natural playa.
3. **Lava Beds** — lava-tube survey workflow may transfer, but terrestrial tube scale does not establish lunar tube geometry or shelter-volume equivalence.
4. **McMurdo Dry Valleys** — useful cold-desert methods, but not present-day Martian atmospheric/hydrological equivalence.
5. **Lake Vostok** — subglacial access context, but clean sample / biosignature provenance is disputed.
6. **Hamelin Pool** — living modern stromatolite morphology does not by itself validate Archean/Martian biosignature-preservation transfer.
7. **Mauna Kea** — volcanic field-work and equipment rehearsal may transfer, but Earth atmosphere, water and weathering do not reproduce the airless Moon.

Each needs a named, measurable failure criterion, exact footprint, independent sources and a domain reviewer. A mixed or task-limited decision is preferable to forcing a binary negative.

## Independent datasets already in the repository

These are useful to check actual processes, not to manufacture labels:
- USGS Planetary Aeolian Analog Database (PAAD), DOI 10.5066/P9IFVZEX: https://www.usgs.gov/data/paad-planetary-aeolian-analog-database
- Colorado Plateau aeolian flux (2023), ingested from USGS ScienceBase.
- Las Vegas paleowetland aeolian dust / particle-size / mineralogy / geochemistry (2021), ingested from USGS ScienceBase.
- Lees Ferry threshold-friction-velocity, moisture and wind data (2022), ingested from USGS ScienceBase.
- Lees Ferry dune topographic-change summaries (2024), TLS and DSM summaries ingested from USGS ScienceBase.

The data should be used for process-specific comparisons such as grain size, moisture, transport threshold and repeat topographic change, with matching units, time periods and spatial support. They cannot be treated as expert labels for all lunar/Martian terrain tasks.

## Minimum review design to close the label gap

1. Assign each case to a reviewer whose expertise matches its task (planetary geology, aeolian geomorphology, cryosphere, astrobiology, volcanology, lava-tube geophysics or field operations).
2. Have **two reviewers independently** assess the same versioned case packet before either sees the other decision or any ANALOG-X rank/score.
3. Require the reviewer to cite evidence, define the target/task/footprint, state confidence, disclose conflicts, and distinguish accepted-with-scope, rejected, mixed, not evaluable and insufficient evidence.
4. Send disagreements to a **third adjudicator**. Retain disagreement and scope limitations; do not majority-vote across different scientific tasks.
5. Promote only accepted decisions using the existing importer and label validator. Keep unreviewed cases null. Keep geospatial footprint verification separate from literature endorsement.
6. For model evaluation, preserve spatial/geological group holdouts. Do not report AUC or a global accuracy metric until the existing release gate is satisfied.

The existing blinded interface and schemas are already in place: `independent-review.html`, `docs/INDEPENDENT_REVIEWER_GUIDE.md`, `docs/INDEPENDENT_LABEL_VALIDATION_PROTOCOL.md`, `docs/ATFA_EXTERNAL_REVIEW_GUIDE.md`, and the import/validation scripts. The remaining blocker is actual external reviewer submissions, not a missing field in the JSON schema.

## What remains as genuine user / field input

The Field Evidence Passport and schema can accept observations, but the project ledger remains empty. Before any observation is promoted, collect original GNSS coordinates and accuracy, station/time ID, landform/facies description, instrument make/model/serial, calibration or field-check, method, units, uncertainty, photographs/raw files, sample ID and chain-of-custody where relevant. Also record inaccessible or negative observations. Obtain landowner/authority, environmental and security permissions before fieldwork. Never fill this ledger from remote-sensing indices or literature.

**Release boundary:** until expert decisions and field observations arrive, publish candidate evidence and uncertainty only. Do not publish “independently validated”, “field validated”, or a performance metric implying ground truth.
