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

## 9. Comparative scan of public competing project artifacts

This is a **repository/documentation benchmark**, not a judging result. It compares public descriptions and implementation claims visible in competitor READMEs. The metrics below are self-reported by those teams unless separately confirmed by a cited source; methods, code and data would need independent reproduction before any scientific ranking.

| Public project | Publicly described strength | Evidence/claim disclosed by the project | Critical comparison with ANALOG-X |
|---|---|---|---|
| [TwinWorlds](https://github.com/TayyabXtreme/Twin_World_Nasa_Space_APP_Challenge_2026) | Large multi-target browser platform, broad agency-data inventory, learned feature weights, AI guide and 3D globe. | README describes 354,342 land cells, 16 planetary targets and 33 datasets. It reports cluster stability ARI 0.86 ± 0.12; its learned-weight model reports leave-one-pair-out Recall@top 5% of 17%, versus 22% for hand-set weights. | Strong breadth and visual storytelling. Its own reported learned-weight result does not beat the hand-set baseline; the README’s self-reported measures are not independent confirmation. ANALOG-X offers deeper explicit data-release accounting, failure-boundary documentation and review gates, but has fewer planetary target profiles in its published evidence snapshot. |
| [TerraNova](https://github.com/KraKEn-bit/TerraNova) | Global 3D search, nine environmental/terrain criteria, explainable scoring, traverse and mission dossier. | README describes 78,247 land cells at 0.5° (~55 km near the equator) and reports ROC-AUC 1.00 against 16 catalogued analog sites versus humid/vegetated negative controls. | Strong global browsing and understandable benchmark display. AUC separates broad analog-like/barren controls from humid/vegetated controls; it is not proof of specific Moon/Mars site suitability. ANALOG-X has finer ~925 m regional terrain context and a larger GLO-90 inventory, with more explicit statements about independent validation not yet being available. |
| [ODYSSEY](https://github.com/MahmoudAdelbghany/ODYSSEY) | Experiment-first mission planning, deterministic evidence tools, 31 dimensions, evidence-gap explanations and offline workflow. | README reports 39 curated sites, 107 screened candidates and 80 generated regions; 119 automated tests passing; ML surrogates predict a domain rubric, not independent ground truth. | The closest conceptual competitor to ANALOG-X's task-first approach and a strong benchmark for demo clarity. ODYSSEY is more explicit about experiment-to-requirement decomposition; ANALOG-X's differentiator is its global screening scale, ATFA failure analysis, reproducibility artifacts, Pakistan field leads and specialized evidence workspaces. |
| [Earth's Moon twins — Team Shoemaker](https://shoemaker-spaceapps.github.io/demo/) | Focused lunar-south-pole analogue work with high-resolution terrain/rock context and validation-oriented analysis. | Public project description reports 22,147 Earth terrain windows, 13 lunar locations, 65 robust candidates and a combined terrain/rock AUC of 0.92. These remain team-reported results pending reproduction. | The strongest narrow lunar-science comparator in this scan. ANALOG-X is broader across Moon and Mars and mission/field workflow, but should not claim superiority in lunar site discrimination without reproducing the competitor's benchmark under comparable targets, labels, support and holdout design. |
| [Earth Analog Explorer](https://github.com/azrialahmad/earth-analog-explorer) | Clear 3D terrain comparisons, low-sun mismatch context, adjustable weighting and AI analysis interface. | README describes 30 sites and three terrain metrics; it openly notes that a terrain-window crop issue affected published values and that full regeneration is pending. | Strong user-facing explanation of a bounded terrain model. ANALOG-X has broader data and science scope; the competitor is a useful example of honestly documenting a release caveat and explaining the score to users. |

### What this comparison means

1. There is no single “largest project” metric that settles the competition. TwinWorlds has a very large cell count and broad target inventory; TerraNova has an understandable negative-control ROC presentation; ODYSSEY has a compelling task-to-experiment story; Team Shoemaker has a strong focused lunar benchmark.
2. ANALOG-X's most defensible position is **breadth with explicit failure analysis and reproducible evidence accounting**, not a claim to have the highest accuracy or best planetary ranking.
3. To strengthen the case, reproduce one competitor-style benchmark only where the underlying labels are scientifically appropriate. Do not compare TerraNova's barren-versus-humid separation AUC with ANALOG-X's currently withheld independent analogue AUC as though they measured the same outcome.
4. The final demo should borrow ODYSSEY's clarity of task → requirements → site → gap → next measurement, and Team Shoemaker's focus on a scientifically bounded question, while retaining ANALOG-X's broader Earth–Moon–Mars and field-validation story.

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


**Recommendation: advance as a strong research prototype; do not describe as independently validated or operationally mission-ready.**

The project should protect the credibility it has earned through transparent limitations. The most important evidence that could change this assessment is not more feature count: it is qualified external reviewer decisions, spatially independent validation, calibrated and permitted field observations, and a demonstrated experiment in which the evidence changes a real site or campaign decision.

## 10. References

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
