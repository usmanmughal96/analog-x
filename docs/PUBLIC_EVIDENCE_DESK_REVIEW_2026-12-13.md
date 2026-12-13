# ANALOG-X — Public-Evidence Scientific Desk Review

**Review date:** 13 December 2026  
**Project snapshot reviewed:** main at e2ced8466f366f07d0d0fb50c79c8c369880af20 (13 December 2026)  
**Evidence snapshot in the project README:** 12 December 2026  
**Status:** AI-assisted literature and public-artifact desk review; **not an independent human peer review, NASA assessment, certification, or endorsement**.

> This document is deliberately transparent about authorship and evidence. It is a structured critical review prepared from the public ANALOG-X repository/demo and publicly available NASA, USGS and research sources. No external reviewer has returned a decision for the project's 96 terrain cases or 41 ATFA site–experiment cases as of the reviewed snapshot. This document must not be entered into the independent-review database or counted as an external reviewer decision.

## 1. Executive assessment

ANALOG-X has a strong and unusually explicit research-engineering foundation for a NASA Space Apps participant project. Its clearest contribution is not a claim that one Earth location is a complete Moon or Mars twin. It is the attempt to connect planetary reference data, Earth screening, experiment-specific transferability, stated failure conditions, and a proposed next measurement in one auditable workflow.

The public evidence supports a **strong relevance and technical-integration case**. The greatest weakness is not a lack of features or data volume; it is the gap between reproducible screening outputs and independently validated scientific conclusions. The project itself correctly reports zero project-specific physical field records, zero returned terrain-review decisions, zero returned ATFA decisions, and no rover-scale mobility validation.

**Overall desk-review conclusion:** promising, technically substantial research prototype with a defensible evidence-first direction. It is not yet a validated planetary-analogue selection system or an operational mission-planning/safety product. The next meaningful gain is independent review and task-specific ground measurements, not another layer of interface or AI functionality.

## 2. Provisional rubric assessment

NASA Space Apps lists five judging criteria—Impact, Creativity, Validity, Relevance and Presentation—and describes a 1-to-5 scale. The ratings below are **the desk review author's provisional reading of public project evidence**, not NASA scores, judge feedback, or a forecast of competition outcomes.

| Criterion | Indicative desk rating | Evidence supporting the rating | Main reservation |
|---|---:|---|---|
| Impact | 3 / 5 | Links open planetary/Earth data to researchable field experiments; the Pakistan candidates create a plausible local research pathway. | No project-specific field campaign, adopted partner workflow, measured user outcome or demonstrated operational saving is documented. |
| Creativity | 4 / 5 | ATFA failure analysis, experiment-level planning, separate evidence states, CrewOps and Analog Scouts create a distinctive combination. | The novelty claim should be framed around integration and traceable failure analysis, not as the first planetary analog tool; comparable public platforms exist. |
| Validity | 3 / 5 | Source provenance, reproducibility, explicit scale statements, QA reports and fail-closed review gates are substantial strengths. | Independent labels and physical observations are absent; ranking sensitivity is material; several target products are modelled or historical; global terrain support is not rover scale. |
| Relevance | 5 / 5 | Directly addresses the challenge of identifying and characterising Earth locations relevant to permanent lunar-base and Mars mission contexts. | The application should keep planetary task relevance ahead of peripheral capabilities such as quantum computing. |
| Presentation | 3 / 5 | Working public portal, seven-slide demo, inspectable repository, and explicit done/open/next distinctions. | Dense technical slides, small amounts of content per slide and many modules risk obscuring the core scientific contribution for a non-specialist judge. |

No aggregate score is calculated. The scale is ordinal, the ratings are provisional, and no official NASA weighting or judge calibration is available to this desk review.

## 3. Major strengths

### 3.1 A useful scientific framing

The project's most defensible message is: **choose a site for a defined investigation, identify what is and is not analogous, and specify what measurement would close the gap.** This is preferable to treating a high terrain or climate similarity value as proof of mission suitability.

The USGS description of terrestrial analogs supports the use of Earth landforms and processes for planetary research, training, instrument testing, traverse planning and field simulation. It also cautions implicitly against treating analogues as identical planetary environments: the scientific value comes from studying comparable processes and understanding material/context differences.

### 3.2 Reproducibility and explicit boundaries

The public repository records a complete enumerated GLO-90 land-tile inventory (26,475 tiles) and 5,852,396 evaluated terrain windows. Separately, the published environmental screen concerns the retained 2,400-candidate set, with 2,391 processed; it does **not** constitute a surface/climate screen of all 5.85 million windows. The README also distinguishes ranking-file integrity from scientific accuracy.

This distinction should remain prominent. A successful schema/order/unique-ID check establishes that a ranking file is structurally reproducible; it does not establish that its top-ranked locations are true planetary analogues.

### 3.3 A valuable approach to failed analogies

The absence of a single blended “analogue score” and the use of task-specific failure analysis are genuine strengths. A site may support one experiment and fail another. The reviewer should be able to see the measurement, the source, the spatial/temporal support, the uncertainty, and the reason a claim is withheld.

### 3.4 Real external geoscience context for the Pakistan leads

Published regional work indicates that the four Pakistan study areas are not arbitrary map pins. However, the strength of evidence differs by place and must be described accurately:

- **Chagai / Koh-i-Sultan:** A 2024 GEOLOGICA paper by Khalil and colleagues used ZY1-02D hyperspectral observations (166 bands across approximately 0.4–2.5 μm) to map alteration minerals over about 8,000 km² in the western Chagai belt. The authors report field inspection of three targets, including Koh-i-Sultan, and confirmation of Cu–Au mineralisation at those targets. This supports the regional value of alteration-mineral mapping and field/spectral follow-up. It does **not** validate ANALOG-X's Sentinel-2 profile, prove an analogue to a specific lunar/Martian lithology, or establish rover trafficability.
- **Hamun-i-Mashkel:** A historical NASA NTRS report identifies Hamun-i-Mashkhel as a playa with possible evaporite/brine relevance, but explicitly discusses uncertainty and the possibility that aeolian sand transport may dilute or redistribute saline material. This is a useful hypothesis source, not confirmation of brine, mineral composition, or present-day site condition. The correct next step is a modern field/spectral/soil-water evidence plan.
- **Hispar Glacier:** Published remote-sensing work uses Landsat and Sentinel-2 to examine glacier and supraglacial-lake change between 1990 and 2019, reporting that many mapped ponds occur in debris-covered zones. Separate published work documents Hispar Glacier's 2013–2017 surge using remote sensing. These sources support cryosphere and debris/ice observation research. They do not make Hispar a direct lunar south-pole analogue; its proposed role should be a process- and instrument-method rehearsal with explicit Earth/Moon/Mars environmental differences.
- **Chagai small playas:** The project should keep these as provisional targets unless each playa polygon, surface material, seasonal state, and field/spectral evidence are individually documented. Regional literature about Hamun-i-Mashkel must not be silently transferred to every nearby playa.

## 4. Principal scientific risks and limits

### 4.1 Ranking stability and independent truth

The README reports low agreement between two terrain descriptor families and sensitivity of candidate ordering to weights. In the ten core-feature scenarios, top-25 overlap ranged from 1 to 25 for Moon (median 20) and 3 to 25 for Mars (median 17.5); only one Moon candidate and no Mars candidate remained in every tested top-25. The scenarios reuse the same GLO-90 source and are sensitivity diagnostics, not independent validation.

**Review finding:** the rank should be communicated as a candidate-screening priority conditional on the selected descriptors and weights. Do not describe it as a stable analogue verdict. Preserve the current AUC holdout gate and do not publish AUC, precision, recall or accuracy values without an independent, spatially separated reference-label design.

### 4.2 Spatial support and rover-scale interpretation

The global GLO-90 terrain descriptors are reported at approximately 925 m analysis support. This is suitable for broad regional screening, not wheel-scale roughness, obstacle detection, bearing strength, sinkage, shear strength, route safety or rover trafficability. The separate high-resolution planetary products do not remove this limitation from the global Earth ranking.

**Required presentation change:** attach a spatial-support label to every comparison and export. Use terms such as “regional terrain-context lead” rather than “safe site”, “landing site”, “rover-ready”, or “mission-qualified”.

### 4.3 Planetary reference uncertainty

The repository reports lunar LOLA terrain/illumination context and model-derived Diviner summaries, with historical LROC WAC illumination products. Historical illumination is not an operator-specified mission-date forecast. The current lunar uncertainty statement should continue to distinguish interpolated grid coverage from direct laser-return support and spatial representativeness from instrument/model error.

For Mars, the selected CTX DTMs are MOLA-controlled; the repository's CTX–MOLA differences are diagnostics, not independent validation or corrections. The Nili Patera high-resolution DTM footprint is not co-located with the original MOLA AOI. These limitations should remain visible anywhere Mars topography is shown.

### 4.4 Environmental screening is not geology

The land-cover and NASA POWER steps screen exposed-surface and broad climate proxies for the retained candidate shortlist. They do not establish mineralogy, geochemistry, subsurface ice, brine, dust flux, grain-size distribution, geotechnical strength or in-situ resource availability. A missing/cloud-obscured observation is unresolved, not a failure; a proxy pass is not geological confirmation.

### 4.5 Independent review and field status

The current public evidence snapshot records:
- 96 blinded terrain cases with zero returned external decisions;
- 41 ATFA site–experiment cases with zero returned external decisions;
- zero ANALOG-X project-specific physical field observations;
- no completed rover/UGV mobility assessment.

The release gate's owner-controlled reviewer notice fields are therefore substantive governance prerequisites, not bureaucratic details. They must be completed before invitations are sent. No AI-authored or internet-derived review should be inserted as a human review decision.

### 4.6 Citizen-science and quantum claims

Analog Scouts is a useful local-first annotation prototype, but it should not claim citizen-science consensus, volunteer accuracy or a NASA partnership until an adjudicated pilot exists. Qiskit/QAOA work is a bounded, synthetic, local-statevector exploration with exact/MILP baselines. It should be described as an experimental mission-campaign optimisation study, not quantum advantage, flight planning, or a demonstrated operational benefit.

## 5. External literature implications for the design

Stern et al. (2025), in an open-access *Journal of Geophysical Research: Planets* review framework for Ocean Worlds analog sites, argue that field-site choice should be driven by the science question or engineering goal, then traced through required observables, measurements/instrumentation, sampling and logistics, and explicit limits. The framework stresses spatial heterogeneity, temporal variability, statistical sufficiency, access, permitting, safety and community engagement. It is Ocean-Worlds-focused, so ANALOG-X should cite it as a **methodological analogue-assessment framework**, not as direct Moon/Mars validation.

The framework suggests a concrete upgrade to ANALOG-X: every field experiment should contain a short science-traceability record:

1. Question / hypothesis.
2. Planetary process or operational parameter being rehearsed.
3. Earth-site observable and target observable.
4. Measurement method, instrument, units and spatial/temporal support.
5. Sampling design, controls, replicates and uncertainty.
6. Confounders and Earth-to-planet differences.
7. Access, permits, safety, environmental stewardship and local/community engagement.
8. Decision rule: what result supports, weakens or rejects the proposed analogy.

NASA's 2026 lunar-south-pole research also reinforces the need for mission-window context: one published study identified candidate landing sites near permanently shadowed regions and modelled illumination over defined future mission-season intervals. ANALOG-X should therefore keep historical WAC layers separate from mission-date SPICE analysis and require an explicit UTC interval before calling a result mission-specific.

## 6. Recommended action register

| Priority | Action | Acceptance evidence |
|---|---|---|
| P0 | Finish reviewer data-handling notice fields (custodian, private contact route, retention/deletion, authorised access and compensation statement). | All owner-controlled fields complete; gate audit passes; only then send invitations. |
| P0 | Obtain genuinely independent review of terrain and ATFA packets. | Reviewer qualifications/conflicts recorded; independent decisions timestamped; dissent and uncertainty preserved; no AI-generated decisions. |
| P0 | Keep ranking output labelled “screening” and retain all sensitivity diagnostics. | Every output and slide distinguishes file integrity, proxy filtering, expert validation and field validation. |
| P0 | Tighten the seven-slide story around the experiment-first workflow. | A non-specialist can explain the problem, workflow, evidence, limitation and impact after one viewing. |
| P1 | Convert the four Pakistan candidate narratives into task-specific evidence matrices. | Each site has a named hypothesis, source-backed setting, observable, method, sample design, uncertainty, access/permitting and next measurement. |
| P1 | Complete the existing per-target spatially blocked holdout design. | At least five held-out groups and at least two groups per class, with leakage controls and a frozen analysis plan; publish metrics only if the gate passes. |
| P1 | Build a co-located field validation pilot before claiming site fidelity. | Permitted field plan, GNSS, calibration, raw-file hashes, repeat/replicate records, sample provenance and independent accepted-with-scope review. |
| P1 | Separate process analogues from material/operational analogues. | Every claim identifies whether it is landform, process, spectral/mineralogical, thermal, geotechnical or human-operations relevance. |
| P2 | Run expert-adjudicated Analog Scouts pilot. | Volunteer instructions, calibration task, blinded labels, independent adjudication and disagreement statistics. |
| P2 | Extend quantum work only after classical decision value is established. | Real mission-sized constraints, classical baselines, reproducible seeds, runtime/cost comparison; QPU only if access is available. |

## 7. Recommended Pakistan site evidence matrix

| Candidate | Defensible present claim | Best next experiment | Do not claim yet |
|---|---|---|---|
| Chagai small playas | Regional arid-basin / exposed-surface mapping lead; site-specific salt/evaporite status is unconfirmed. | Multi-date Sentinel-2 + hyperspectral where available; field spectra, XRD/XRF or equivalent lab assay; soil crust and grain-size transects; paired wet/dry observations. | Confirmed brine, mineral identity, or direct lunar/Martian equivalent. |
| Hamun-i-Mashkel | Historical NASA literature identifies a possible evaporite/brine playa context with explicit aeolian-dilution uncertainty. | Map playa facies and sand pathways; seasonal repeat spectra; salinity/ion chemistry and shallow sediment sampling under permitted protocol. | Present-day accessible brine or confirmed evaporite composition. |
| Koh-i-Sultan | Published 2024 work reports field-confirmed Cu–Au mineralisation at a Koh-i-Sultan target and regional hyperspectral alteration mapping. | Co-register project imagery with published study footprint; compare spectral libraries; field spectra and laboratory mineralogy on authorised samples. | Sentinel-2 mineral identification, same target polygon, or Mars mineralogical equivalence. |
| Hispar Glacier | Published remote sensing documents glacier, debris and supraglacial-lake dynamics. | Repeat seasonal imagery; debris-thickness/thermal transects; lake boundary and elevation-change checks; instrument observation protocol. | Lunar polar equivalence, rover trafficability or a direct Mars ice analogue. |

All field activity requires separate land access, permits, safety review, local engagement and environmental safeguards. This desk review does not establish access or recommend an unscreened field visit.

## 8. Judge-facing 30-second explanation

> Moon and Mars analogues are task-specific: a place that looks similar can still fail the experiment. ANALOG-X connects open Earth and planetary data to candidate environments, shows where each comparison breaks, and turns those gaps into testable field measurements. Its global terrain inventory is a screening layer—not a rover-safety map—and its Pakistan locations are research leads, not claimed planetary twins. The outcome is a reproducible mission-rehearsal plan that shows what we know, what we do not, and what to measure next.

## 9. Expanded comparative scan of public competing project artifacts

**Snapshot date:** 13 December 2026. This is a public-artifact benchmark of live project pages and public repositories, not a verified list of all submissions, Global Nominee list, NASA judging result, or independent replication study. Numerical results below are attributed to the project teams unless an external source is stated. Counts from different spatial supports, target scopes, and labels are not directly comparable.

### Strongest scientific and mission-workflow comparators

| Public project | Publicly described approach | What its own public evidence says | Critical reading and comparison with ANALOG-X |
|---|---|---|---|
| [TwinWorlds](https://github.com/TayyabXtreme/Twin_World_Nasa_Space_APP_Challenge_2026) | Broad multi-agency platform, 3D Earth/Moon/Mars views, live analog finder, 16 planetary targets, two ML models and an AI guide. | README describes 354,342 Earth land cells, 33 datasets (27 NASA, 3 ESA, 2 CSA, 1 JAXA), and 16 planetary targets. Its learned-weight model reports leave-one-pair-out Recall@top 5% of 17%, versus 22% for hand-set weights. Its unsupervised model reports cluster stability ARI 0.86 ± 0.12. | Strong breadth and high visual polish. The project's own numbers show that learned weights do not outperform the hand-set baseline on its stated test; its ML result is not proof of accurate planetary-site selection. ANALOG-X has a more explicit provenance/limitations and validation-gate story, but fewer pre-profiled planetary targets in the published snapshot. |
| [TerraNova — Team DaRK_MATTER](https://github.com/Yakiyo/terra-nova) | Global 3D screening with nine Earth predictors, target profiles for the Moon and Mars, site dossiers, traverse planning and mission dossiers. | README describes 78,247 land cells at 0.5° (~55 km at the equator), 16 known analog sites including humid/vegetated negative controls, and ROC-AUC 1.00 for separating analog-like/barren locations from humid/vegetated controls across seven built-in targets. | Strong global visualization and a numerical validation narrative. The team's own interpretation says this is a screening test distinguishing broad barren/analog-like land from humid farmland/rainforest—not field geology or specific Moon/Mars site suitability. ANALOG-X has much finer selected-region terrain context (~925 m) and a larger GLO-90 inventory in window count, but lacks equivalent completed independent-label validation. |
| [Earth's Moon twins — Team Shoemaker](https://shoemaker-spaceapps.github.io/demo/) · [detailed methods/results](https://shoemaker-spaceapps.github.io/explore/) | Focused lunar analogue benchmark using terrain and lithology, Earth hard negatives, robust candidate selection and per-target explanation. | The team reports 22,147 10-km Earth windows, 13 lunar targets, 15 known sites and 16 look-alikes, plus 65 candidates that rank in the top 100 on two separate scores. Mare Tranquillitatis: combined rock+terrain AUC 0.92 (95% interval 0.77–1.00); rough-ground target: AUC 0.90 but with only one known site; highland result: 0.53 (0.29–0.83), explicitly marked low confidence. The team states that terrain alone gives 0.43 and rock alone 0.82 for the mare test, and that the rock hard negatives were selected to have the wrong rock. | This is a particularly serious **Moon-specific** competitor because it publishes target-specific test design, hard negatives and uncertainty intervals. Its own caveats matter: the 0.92 result is for a specific mare/rock discrimination task and its interval overlaps the rock-only result; it does not establish a general Earth-to-Moon analog score or Mars capability. ANALOG-X is broader across Moon/Mars and research workflows, but must not claim better lunar discrimination without reproducing a comparable experiment. |
| [ODYSSEY](https://github.com/MahmoudAdelbghany/ODYSSEY) | Experiment-first mission planning; breaks a mission brief into experiments, requirements, site rankings, evidence checks, validation gaps and campaign plans. | README reports 39 curated sites, 107 screened candidates, 80 generated regions, 31 dimensions and 119 passing automated tests. Its ML surrogates predict its own domain rubric rather than independent ground truth; the README explicitly says no curated site was recommended for one geology task when the lunar lithology did not match. | Probably the closest conceptual competitor to ANALOG-X's experiment-first and missing-evidence approach. ODYSSEY is especially strong at explaining how one mission brief becomes concrete experiment requirements. ANALOG-X's strongest differentiators are its global terrain screening, ATFA failure analysis, planetary raster/source QA, Pakistan research pathway and wider field/review workspaces. |
| [Analog Twin](https://github.com/escapeboy/analog-twin) | Multiscale terrain and lighting analogue search, mission-week sunlight, lunar south-pole site finder, global analog atlas and evidence-constrained AI campaign planner. | README describes a 2,315,318-point terrain index, six context measurements at a larger window, a best 28-day Earth sunlight window, and a crew planner with three live Shackleton runs (median 28.7 seconds). Crucially, its own validation section says the terrain method is **still not validated** by its known-analog test: v1 median percentile 59.64 versus random 48.07; v2 51.12 versus random 48.54, with Moon and Mars breakdowns that do not show consistent improvement. | A strong engineering and mission-operations comparator: time-window illumination and campaign planning are meaningful differentiators. Its own negative validation result is an important caution. ANALOG-X has a larger stated GLO-90 window inventory but should compare support, features, and target coverage—not raw point counts. |
| [EarthTwin](https://github.com/es-ratt/earthtwin) | Mission-selected, curated site comparison with data status, confidence, editable weights, "Why not others?" explanations and source register. | README describes 18 Earth candidate sites, 10 Moon and 6 Mars targets, 14 datasets, 360 Earth feature values and 86 target values (72 measured, 14 deliberately empty). It reports 55 pipeline and 32 backend tests. It warns that most confidence is low, some top picks change with 10-percentage-point weight shifts, Earth ice is modelled, and rock cover/thermal inertia are left empty where same-unit data are unavailable. | Good model transparency and a useful explanation of rejected sites. It is a curated 18-site study rather than global search, and its team weights/scales remain provisional. ANALOG-X is broader in candidate discovery and source-product QA; EarthTwin's "why not others" and explicit missing values are UX practices worth learning from. |
| [Earth Analog Explorer](https://github.com/azrialahmad/earth-analog-explorer) | Interactive 3D terrain and lighting comparison, editable weights, AI analysis assistant and 30-site ranking. | README describes 30 curated/discovered sites, three terrain metrics and a bounded DEM-tile scan, not an exhaustive Earth scan. It openly discloses a terrain-window crop bug affecting published values and that a full regeneration is pending. | Strong usability and readable model breakdown. ANALOG-X has substantially broader evidence and scientific workflows; the competitor is a good example of honestly documenting a release caveat and keeping lighting distinct from terrain similarity. |

### Additional public entries with narrower or prototype scope

| Public project | Publicly disclosed scope | Critical reading |
|---|---|---|
| [Planetary Explorer](https://github.com/ErenDurham/planetary-explorer) | README describes a Mars-first release with eight real Mars reference sites, 16 one-degree Earth regions across five continents, six measured features, a GLO-90/NASA POWER discovery layer and 244 offline tests. Regional terrain support is described as approximately 3.7 km; Moon navigation is explicitly deferred. | Strong Mars-only evidence traceability and automated testing, but it is narrower than the full Moon-and-Mars challenge in its current release. Its careful separation of landing suitability from analog similarity is a useful product-design practice. |
| [Analog Fingerprint](https://github.com/Gharbawy1/Nasa-2026) | Bilingual English/Arabic narrative plus purpose-weighted fingerprint cards, uncertainty, missing-data penalties and accessible interactive tool. | The README explicitly says the fingerprint values and Earth grid are demo data / method preview, while the metadata, lunar terrain and imagery are real. It should be treated as a polished concept/UI prototype, not evidence of computed analog results yet. |
| [AnaloGraph — Mars Next Door](https://space.tau.ac.il/NASA_Space_Apps_Challenge_2026) | Tel Aviv University's Space Engineering Center lists this project as its local event's **Judges' and Mentors' Favorite** for this challenge. Its public summary says it ranks Earth locations for four Mars mission types against six Mars sites. | This is a useful external signal of local-event recognition and mission-specific presentation. It is **not** a NASA Global Finalist result, and the university page provides limited technical detail, so no scientific-performance comparison is inferred. |

### What the expanded comparison means for ANALOG-X

1. **There is no single winner by feature count.** TwinWorlds and Analog Twin describe millions of global Earth points; TerraNova publishes an AUC screening test; Team Shoemaker has a bounded lunar hard-negative benchmark; ODYSSEY and Analog Twin translate mission tasks into operations; EarthTwin is strong on explicit value status and confidence.
2. **ANALOG-X's clearest competitive identity remains breadth with explicit failure analysis and reproducible evidence accounting.** It is not yet justified to claim top accuracy, the best planetary ranking, the strongest lunar benchmark or the most effective field plan.
3. **The scientific validity gap is shared, but not identical.** TerraNova's AUC is against broad environmental negative controls; Shoemaker's best AUC is a target-specific mare/lithology test; Analog Twin openly reports that its known-analog terrain test does not beat its random baseline; TwinWorlds discloses weak learned-weight recall; EarthTwin labels low confidence and provisional parameters. Those are different questions and cannot be collapsed into one leaderboard.
4. **The best design lessons to adopt are clear:** ODYSSEY's experiment → requirement → site → evidence-gap flow; Shoemaker's target-specific hard-negative test and interval display; Analog Twin's mission-week illumination and campaign context; EarthTwin's explicit missing-value and confidence presentation; TwinWorlds' easy entry into 3D exploration. ANALOG-X should borrow these selectively without diluting its science-first core.
5. **A public local award is not a global result.** AnaloGraph's Tel Aviv "Judges' and Mentors' Favorite" recognition is a separate local-event outcome, not evidence of its NASA global standing or of ANALOG-X's standing.

## 10. Final desk-review decision

**Recommendation: advance as a strong research prototype; do not describe as independently validated or operationally mission-ready.**

The project should protect the credibility it has earned through transparent limitations. The most important evidence that could change this assessment is not more feature count: it is qualified external reviewer decisions, spatially independent validation, calibrated and permitted field observations, and a demonstrated experiment in which the evidence changes a real site or campaign decision.

## 11. References

1. NASA Space Apps Challenge, [2026 Judging & Awards Guide](https://www.spaceappschallenge.org/resources/judging-awards-guide/) (five criteria; global judging phases and award definitions).
2. NASA Space Apps Challenge, [2026 Project Submission Guide](https://www.spaceappschallenge.org/resources/project-submission-guide/) (project communication and demo guidance).
3. U.S. Geological Survey, [Terrestrial Analogs: Using Earth to Study Space](https://www.usgs.gov/science/science-explorer/planetary-science/terrestrial-analogs) (uses in science, training, instrument testing, traverse planning and field simulation).
4. Hunter, M. A. (2020), USGS, [Known Terrestrial Analog Sites for Planetary Science](https://doi.org/10.5066/P9J72921), DOI: 10.5066/P9J72921 (public reference point layer of known planetary analog sites).
5. Stern, J. C., Graham, H. V., Burcar, B., Martin, E. S., Noell, A., Hand, K., et al. (2025), [A Comprehensive Framework for Assessing Terrestrial Analogue Field Sites for Ocean Worlds](https://doi.org/10.1029/2024JE008803), *Journal of Geophysical Research: Planets*, 130, e2024JE008803. DOI: 10.1029/2024JE008803. Methodological framework; Ocean Worlds scope.
6. Khalil, Y. S., Ashraf, M., Wenyuan, L., Liu, L., & Azeem, M. (2024), [Mapping of Alteration Minerals to Find New Porphyry Copper-Gold Targets in Chagai Belt, Balochistan](https://geologica.gov.pk/volume8/29/04/2024/mapping-of-alteration-minerals-to-find-new-porphyry-copper-gold-targets-in-chagai-belt-balochistan-using-false-color-composite-spectr-alangle-mapper-field-sampling-and-spectral-measurement-technique/2245/), *GEOLOGICA*, Vol. 8, Article 1.
7. NASA Technical Reports Server, [Playas and possible related saline deposits](https://ntrs.nasa.gov/api/citations/19740023693/downloads/19740023693.pdf) (historical discussion of Hamun-i-Mashkhel; hypotheses and transport uncertainty, not modern field confirmation).
8. Qureshi, J. A., Ali, S., Khan, G., Bano, I., & Hussain, S. (2021), [Inter-Decadal Dynamics of Glacier Area and Supra-glacial Lakes Over Hispar Glacier, Western Karakoram](https://psa.pastic.gov.pk/article/137244/inter-decadal-dynamics-of-glacier-area-and-supra-glacial-lakes-over-hispar), *International Journal of Economic and Environmental Geology*, 12(3), 18–24.
9. Rashid, I., Abdullah, T., Glasser, N. F., Naz, H., & Romshoo, S. A. (2018), [Surge of Hispar Glacier, Pakistan, between 2013 and 2017 detected from remote sensing observations](https://doi.org/10.1016/j.geomorph.2017.12.018), *Geomorphology*. DOI: 10.1016/j.geomorph.2017.12.018.
10. [Assessing Potential Landing Sites With Favorable Illumination and Accessible, Potentially Volatile-Rich Permanently Shadowed Regions Within Artemis Candidate Landing Regions](https://doi.org/10.1029/2025JE009434), *Journal of Geophysical Research: Planets* (2026). DOI: 10.1029/2025JE009434.
11. U.S. Geological Survey, [Grand Canyon topographic-change, vegetation-change and aeolian drift-potential data release](https://doi.org/10.5066/P13RVYDL) (14 October 2026; six sites, annual lidar and nearby wind-station context).

**Access date for web references:** 13 December 2026.
