# Competitor benchmark and award strategy — 28 December 2026

This is an internal, evidence-based strategy memo for ANALOG-X. Competitor capability descriptions are taken from their public repositories/README files and are therefore team-reported unless independently reproduced. This memo is not a NASA judging score, finalist prediction or claim of superiority.

## Executive direction

Build on competitors' strongest methods without copying their product identity:

1. **Science first:** independent spatial holdouts, known-analogue positives, hard-negative look-alikes, repeatable sensitivity analysis and reviewer decisions.
2. **Data second:** turn the HLS pixel pilot into a checksummed, quality-screened, downloadable evidence product; expose provenance and missingness alongside values.
3. **Technology third:** keep calculations deterministic and inspectable; use foundation models and agent orchestration only when they add measurable value against classical baselines.
4. **Other awards:** demonstrate one real mission rehearsal, local learning outcome, accessible story and multi-region participation. Do not substitute feature count for impact.

## Public project benchmark

| Project | Publicly described strength | Transferable strategy for ANALOG-X | Caution |
|---|---|---|---|
| [ShadowAstra Atlas](https://github.com/ABRUBAB/ShadowAstra_Atlas) | Global Earth search; 24 measurements; Moon/Mars target profiles; held-out known and never-seen analogue tests; weight perturbations; open Hugging Face dataset; 3D comparisons and field-test views. | Freeze geographic holdouts; publish negative controls; quantify rank stability; keep mineral/thermal evidence as separate layers when adding it does not improve validation. | Reported numbers are the team's README claims, not independent replication. Its grid and target support differ from ANALOG-X; raw site counts are not comparable. |
| [ODYSSEY](https://github.com/MahmoudAdelbghany/ODYSSEY) | Mission-brief-to-experiment decomposition; site ranking per experiment; evidence maturity states; explicit gaps and Earth-unreproducible conditions; deterministic tools with an AI narrative layer. | Make ATFA task-specific: dust, rover mobility, geology, thermal and ice-related tests should have separate measurable requirements, site evidence and next measurements. | Its README explicitly marks some demonstration thresholds as assumptions; ANALOG-X should cite and justify each threshold before using it. |
| [TerraNova](https://github.com/Yakiyo/terra-nova) | 78,247 global cells; nine factors; per-criterion explanation; known-site catalogue and negative controls; global map and local 3D traverse/dossier. | Ensure every candidate has traceable per-factor values, an evidence dossier and a clear path from global screening to local inspection. | Its 0.5° cell support is much coarser than local terrain products; don't compare headline cell counts without scale context. |
| [Analog Finder](https://github.com/PuneetKumar1790/Analog-Finder) | Mahalanobis distance to reduce feature collinearity; benchmark against literature analogues; negative controls; ablation and 200 random weight perturbations; lightweight downloadable data. | Add feature-correlation diagnostics, ablation and a controlled positive/negative benchmark; publish a compact static data bundle and reproducible notebook. | Validation tables and thresholds are team-authored claims; our reproduction and label provenance must be explicit. |
| [Earth's Moon Twins / Shoemaker](https://www.spaceappschallenge.org/2026/) | Public demonstration describes positive analogue sites, look-alike negative controls and separate lithology/terrain comparisons. | Include "looks similar but is the wrong material/process" hard negatives, not only good matches. | Confirm exact project submission materials before attributing detailed metrics; treat this as a design pattern, not verified benchmark values. |

## Competitor-inspired feature-dependence check

Analog Finder's public method uses Mahalanobis distance to reduce correlated terrain descriptors. Rather than importing that transform without testing our data, ANALOG-X now computes a reproducible pairwise-complete Spearman audit on its retained target-specific shortlists.

| Target shortlist | Windows | Maximum absolute Spearman rho | Pairs at / above |0.70| review flag | Constant feature |
|---|---:|---:|---:|---|
| Moon | 1,200 | 0.478 | 0 / 28 | None |
| Mars | 1,200 | 0.540 | 0 / 21 computable | `slope_over_20_deg_pct = 0` |

The strongest pair for both targets is elevation IQR versus detrended roughness (Moon rho = -0.478; Mars rho = -0.540). The next strongest pair is P90 versus P95 slope (Moon rho = 0.468; Mars rho = 0.194). On the Mars shortlist, `slope_over_20_deg_pct` is zero in all 1,200 windows and therefore contributes no within-shortlist ranking information.

**Decision:** do not apply a Mahalanobis transform or change the score on this result. No pair crosses the descriptive 0.70 review flag, and the audit is conditioned on candidate selection; it cannot establish feature dependence across all 5.85 million evaluated windows. A full-population audit, spatial-block diagnostics and independent benchmark labels are needed before any scoring-model change. No p-values, confidence intervals, analogue labels or accuracy estimates are manufactured.

Reproduction: [audit script](../scripts/audit_candidate_feature_correlations.py) · [machine-readable report](../data/validation/candidate_feature_correlation_audit.json). The test suite rebuilds the report from the committed Moon/Mars shortlist input.

### What earlier global award projects teach

Across NASA Space Apps winners in 2019–2025, recurring patterns are focused scientific questions, use of real space/Earth observations, cross-source integration, clear uncertainty handling and an output that a non-specialist can inspect or act upon. Strong data projects make analysis reproducible and understandable; strong science projects expose their method and inference limits. ANALOG-X should show the full chain:

**source → quality check → comparable measurement → candidate/experiment decision → uncertainty → next observation.**

A large dataset or AI feature by itself is not a scientific result.

## ANALOG-X evidence position

### Already demonstrated

- 26,475/26,475 enumerated GLO-90 land tiles processed; 5,852,396 terrain windows evaluated. This is processing coverage, not a validated global accuracy rate.
- Moon and Mars each have a 1,200-window shortlist; land-cover enrichment is 2,391/2,400.
- Surface screening produces 62 exposed-surface leads; 57 pass the coarse NASA POWER precipitation/humidity proxy. These are heuristic research leads, not validated analogues.
- NASA POWER/ERA5 sensitivity was checked on 13 predeclared centres: eight heuristic decisions agree and five disagree. Neither product is station ground truth.
- NASADEM/Copernicus terrain comparisons and USGS aeolian field-process references provide supporting cross-checks; within-study Earth-process patterns are not planetary validation.
- NASA HLS CMR inventory: 6,646 scene-search records / 5,691 unique IDs across four Pakistan reference windows.
- The retrieved HLS pixel artifact contains 16 unique 128×128 chips, six common bands, Fmask masks and 30 m pixels. This equals 1,572,864 reflectance-band pixel values and 262,144 Fmask pixels. Five same-site/tile/collection/season mirror substitutions are logged.
- First-pass high-aerosol QA shows the sample is uneven: Koh-i-Sultan has four relatively usable seasonal chips; Chagai small playas has four with varying aerosol burden; Hamun-i-Mashkel has only two seasons meeting the current 25%-valid-pixel descriptive gate; Hispar has none. The gate is a reporting convention, not a scientific validity threshold.
- The prior HLS job failed at the provenance-rebuild step because new generated files were not staged before a Git-index snapshot. The workflow is being corrected to stage outputs before rebuilding the graph.

### Important gaps that remain

- 0 ANALOG-X physical field observations.
- 96 blind terrain and 41 ATFA review cases prepared; 0 independent decisions returned.
- No independently adjudicated planetary-analogue labels or spatially held-out accuracy result.
- Ranking sensitivity remains high under alternative metric families and weight scenarios.
- Regional terrain support near 925 m cannot establish rover-scale hazards or route safety.
- HLS covers one seasonal frame per site/season in one season-year, uses coordinate-centred 3.84 km chips, and still needs durable main-branch publication. It is not a multi-year time series.
- No JEPA/Prithvi inference is performed; no model accuracy or quantum advantage should be claimed.
- Public GitHub availability is not evidence of partner adoption, global use or community impact.

### Official 2025 Global Winner patterns and ANALOG-X adaptations

NASA's official 18 December 2025 winners release describes these examples. The strategy below translates their patterns into the analogue-science domain; it does not assume that their solutions are directly comparable to this year's judging field.

| 2025 category winner | NASA-described contribution | Transferable design pattern | ANALOG-X adaptation |
|---|---|---|---|
| **Best Use of Science — SpaceGenes+** | An interactive biology knowledge engine that helps researchers inspect molecular changes associated with radiation and microgravity. | Make specialised evidence navigable for a real researcher, not just a public dashboard. | ATFA experiment dossiers: each requirement, measurement, source, uncertainty, mismatch and next laboratory/field protocol in one inspectable path. |
| **Best Use of Data — Resonant Exoplanets** | Automated analysis of large telescope/satellite data, including JWST spectra, for exoplanet signals and possible biosignatures. | Automate a difficult data-to-discovery workflow and preserve the path from raw observations to candidate output. | Quality-controlled HLS chips → Fmask → spectral summaries → candidate-window context → downloadable manifest and source provenance. Do not present indices as mineral detection. |
| **Best Use of Technology — Twisters / SkySense** | NASA Earth observations and AI used for local weather analysis, risk assessment and safer activity windows. | Technology converts data into a timely decision, rather than adding AI for its own sake. | A later mission-window planner could combine site-level environmental context, lighting and equipment constraints, but only after source coverage, dates and uncertainty are validated. |
| **Galactic Impact — Astro Sweepers** | Automated orbital-debris compliance and risk intelligence for resident space objects. | Translate research into an operationally meaningful risk/decision product. | A site-to-experiment readiness brief that explicitly says which rehearsals are supported, which are not, and what evidence mission teams would need next. |
| **Best Mission Concept — PureFlow** | Interactive 3D habitat design and validation against space-weather threats and core life-support functions. | A plausible mission concept is a system with constraints and testable failure modes, not a visual mock-up. | Connect one Earth candidate to one experiment, CrewOps rehearsal, equipment list, measurement protocol, and non-transferable conditions. |
| **Most Inspirational — Photonics Odyssey** | A human-centred satellite-internet infrastructure proposal aimed at underserved remote communities. | Tell a credible human-benefit story and explain who gains access or capability. | Focus on Pakistan's remote science environments and how open tools could help students/researchers learn planetary field methods; only report actual beneficiaries after a real pilot. |
| **Best Storytelling — HerCode Space** | NASA heliophysics concepts taught through illustrations and a classroom-ready story. | Turn complex open data into a memorable, teachable narrative. | One seven-slide case: a Pakistan site, what the satellite sees, a misleading visual similarity, the measurement that resolves it, and what cannot be reproduced on the Moon/Mars. |
| **Global Connection — Gaia+LEO** | An optimisation framework for co-designing orbital and terrestrial data-centre networks for AI/climate workloads. | A cross-domain technical problem becomes a shared international research framework. | Publish a consented, multilingual, multi-region candidate-review protocol; invite contributions only after privacy, provenance and adjudication rules are ready. |
| **Art & Technology — Zumorroda-X** | Mini-games used to teach global agricultural adaptation to climate challenges. | Let an interactive creative experience teach a real data insight. | A small "analogue or false friend?" learning activity using real topographic/spectral examples and their evidence limits; not a synthetic score game. |
| **Local Impact — QUEÑARIS** | Combined ecological research, satellite data, drones and AI for forest/water resilience in Arequipa. | Tie geospatial technology to a specific local need and measurable partner outcome. | Work with a Pakistani university/school/local research group on an authorised learning or field-data pilot; document participation, learning and any actual observations. |

**Main lesson:** the winners did not simply display more data or more AI. They gave a defined user something actionable, made the science or system understandable, and connected the output to a real problem. For ANALOG-X, the core product remains the evidence chain from planetary reference to Earth candidate to mission experiment. The creative, mission, community and agentic layers should all reinforce that chain.

Source: [NASA, 2025 NASA Space Apps Global Winners, published 18 December 2025](https://www.nasa.gov/learning-resources/stem-engagement-at-nasa/nasa-announces-2025-international-space-apps-challenge-global-winners/).


## Ten-category strategy

The "current alignment" column is a project-team evidence read, not a probability or judge score.

| NASA award category | Current alignment | Evidence-based gap | Highest-value next proof |
|---|---|---|---|
| **Best Use of Science** | Strong thematic fit; validation incomplete | No returned independent review; no spatial holdout with adjudicated labels; ranking instability | A predeclared, geographically separated positive/negative benchmark; feature ablation; uncertainty intervals; independent domain review |
| **Best Use of Data** | Strong thematic fit; pixel pilot needs publication | HLS artifact was not yet committed; uneven aerosol quality; no judge-friendly downloadable evidence bundle | Commit chips, manifests, checksums, QA summaries and index tables; provide provenance, coverage and reproducibility notes |
| **Best Use of Technology** | Broad technical implementation; hosted inference/deployment gates remain | Hosted Worker/LLM not live; model experiments not evaluated; QAOA has classical baselines but no advantage | Deploy and health-check only the bounded read-only tooling; publish real end-to-end test traces and deterministic-vs-model baselines |
| **Galactic Impact** | Credible potential | No operational adoption, partner reuse or measured life-impact outcome | One documented experiment-transferability case with an external researcher or mission-science group |
| **Best Mission Concept** | Useful supporting capability | CrewOps is tabletop, not a validated operational plan | One complete candidate → experiment → CrewOps rehearsal → equipment/measurement plan, reviewed by a mission-operations specialist |
| **Most Inspirational** | Strong Pakistan-to-planetary-science story potential | No documented user or student outcomes | A real, consented student/researcher story with measurable learning, not invented testimonials |
| **Best Storytelling Award** | Story arc exists; demo is dense | Multiple subsystems dilute the core result | Seven-slide narrative: problem → evidence → candidate → counterexample → field experiment → uncertainty → impact |
| **Global Connection Award** | Open-source foundation only | No verified cross-country collaboration or contributor outcomes | A consented multi-region annotation/review pilot with transparent adjudication and language access |
| **Art & Technology Award** | Strong visual/technical platform | No signature authored visual explaining science in an unusually clear form | An accessible, data-faithful Earth/Moon/Mars visual narrative with spatial support, uncertainty and analogy breaks shown |
| **Local Impact Award** | Pakistan field leads create potential | No documented local partner, field authorisation or community outcome | Partner with a university/school/local science group; run a consented mapping/learning pilot and publish outcomes |

## Implementation plan

### P0 — Science and data

1. **Fix HLS publication ordering:** stage NPZ, manifest and source registry before the provenance builder snapshots the Git index; rebuild the graph and model-readiness report; upload and commit the spectral summary too.
2. **Quality-screened HLS indices:** compute NDVI, NDWI, NDSI and BSI with index-specific masks; exclude high-aerosol pixels from primary descriptive statistics; publish sample counts, IQRs and a minimum-pixel gate. Never infer mineralogy or classify analogues from these indices.
3. **Hard-negative benchmark:** create a label ledger with source citation, label scope and confidence. Separate process-specific positive examples (e.g. field-mapped aeolian sites for aeolian tasks) from look-alike negatives. Avoid treating a catalogue point as a universal positive label.
4. **Spatial holdout:** reserve whole site clusters/regions before fitting weights or models. Buffer held-out sites so nearby windows cannot leak into training. Report leave-region-out results and bootstrap intervals; do not random-split pixels.
5. **Robustness report:** feature-correlation matrix, leave-one-data-family-out, ablation, rank correlation, top-k overlap and weight perturbations. Distinguish stable properties from unstable rank order.
6. **ATFA evidence cards:** per experiment, publish measurable requirements, sources, units, support, evidence state, mismatch and proposed method to close the gap.

### P1 — Technology

- Keep the numeric engine deterministic. Use AI for bounded literature retrieval and explanation with citations, not for inventing scores.
- Use Prithvi only after a compatible HLS temporal stack, task-specific reviewed labels, spatial holdout, classical baseline and pinned checkpoint are in place.
- Keep QAOA comparisons matched to exact/MILP baselines; report no speedup or quantum advantage unless a fair benchmark establishes it.
- Keep the offline mode and exportable JSON/CSV so the app remains useful without hosted inference.

### P2 — Mission, community, and communication

- Demonstrate one mission rehearsal end-to-end, rather than adding more scenarios.
- Work with a real local institution or school only after permission and consent; record actual participant outcomes.
- Make the public report bilingual where useful, and allow reviewers to export the exact evidence used.
- Keep a compact seven-slide story and a one-page science/data factsheet.

## Release and judging boundary

NASA Space Apps 2026 project submissions closed on 15 November 2026. Post-submission repository changes improve the public research artifact but do not automatically change the submitted entry. Use supplementary material only where organisers permit it, and clearly distinguish the original submission from later research updates. The current NASA schedule lists Global Winners for 26 January 2027; do not claim finalist status unless NASA publishes it.

## References

- [NASA Space Apps 2026 challenge](https://www.spaceappschallenge.org/2026/challenges/permanent-moon-base-locations-and-mars/)
- [NASA Space Apps judging and awards guide](https://www.spaceappschallenge.org/resources/)
- [ShadowAstra Atlas repository](https://github.com/ABRUBAB/ShadowAstra_Atlas)
- [ODYSSEY repository](https://github.com/MahmoudAdelbghany/ODYSSEY)
- [TerraNova repository](https://github.com/Yakiyo/terra-nova)
- [Analog Finder repository](https://github.com/PuneetKumar1790/Analog-Finder)
- [NASA HLS v2.0 user guide and data access](https://hls.gsfc.nasa.gov/documents/)
- [NASA HLS v2.0 data access](https://hls.gsfc.nasa.gov/data-access-and-tools/)
- [ANALOG-X source repository](https://github.com/usmanmughal96/analog-x)
