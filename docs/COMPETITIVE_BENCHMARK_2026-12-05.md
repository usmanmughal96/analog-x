# Competitive benchmark — 5 December 2026

**Purpose:** compare methods and publicly reported evidence of active 2026 NASA Space Apps planetary-analog projects, then translate the lessons into an ANALOG-X research backlog.  
**Evidence policy:** figures below are taken from public repositories, model cards, result files or demos inspected on 5 December 2026. They are not independently rerun by ANALOG-X. They are not NASA competition rankings, nor proof that a project is a Global Nominee. Grid counts, AUC values and performance metrics are not comparable unless the target, labels, task and validation split match.

## Executive finding

The strongest competitors demonstrate three things that ANALOG-X must take seriously:

1. **Target/task-specific evidence:** Team Shoemaker separates terrain and lithology and tests against known-site examples and deliberate look-alikes.
2. **Visible model cards and limitations:** TwinWorlds publishes training pairs, weights, leave-one-pair/site-out checks and reasons its model is uncertain.
3. **A complete user story:** TerraNova, Analog Twin and Earth Analog Explorer invest in 3D exploration, multi-target navigation, lighting or guided explanation.

ANALOG-X's strongest defensible differentiation is not a claim to have the best universal ranking. It is the combination of an inventory-driven global land-terrain scan, environmental exclusion screens, target-specific lunar/Mars data QA, ATFA experiment transferability, external USGS process evidence, Pakistan study leads and an offline field-evidence workflow. That combination becomes more credible only when the project clearly distinguishes processed evidence, source metadata, proxy screens, reviewer decisions and actual field observations.

## 1. Public project comparison

| Project | Publicly reported design / strength | Validation evidence and caveat |
|---|---|---|
| **Team Shoemaker — Earth's Moon Twins** ([demo](https://shoemaker-spaceapps.github.io/demo/), [repository](https://github.com/shoemaker-spaceapps/shoemaker-spaceapps.github.io)) | 22,147 Earth windows at about 10 km, compared with 13 lunar targets. AHP weights assign 42% to rock match and the rest to terrain descriptors. The team tests against known analogs and 16 deliberate look-alikes selected to have the wrong rock type. | Its published Mare general-score AUC is **0.9198** (95% interval **0.7741–0.9979**, 7 positive sites, 204 negative windows); terrain-only AUC is **0.4255** and rock-only **0.8235**. The team's own analysis says the hard negatives were selected for different rock, so lithology separation is expected; terrain alone fails. Imbrium AUC 0.9019 has one positive site and no interval; Highland result is lower / uncertain. This is a useful design lesson, but its result is Moon-specific, task-specific and not directly comparable with ANALOG-X's unlabelled global terrain rank. |
| **TwinWorlds** ([repository](https://github.com/TayyabXtreme/Twin_World_Nasa_Space_APP_Challenge_2026)) | README/model cards report 354,342 0.25° Earth land cells (about 28 km at the equator), 16 Moon/Mars targets, 33 catalogued datasets and seven feature dimensions in its unsupervised environment grouping. It also exposes a learned-weights Finder and explicit Earth/planet mismatch explanations. | Its learned-weight card reports 23 positive NASA-recognised pairs and 400 random land cells per pair as negatives. Recall in the held-out top 5% is **17.39%** for learned weights under leave-one-pair-out, versus **8.70%** for its hand-set baseline; leave-one-site-out falls to **13.04%**. The Moon subset is **0/8** in the top 5%. Its own card warns that the sample is small, sites are shared, many sites were chosen for geology/chemistry/logistics that its inputs miss, and random cells are not true negatives. Its separate clustering ARI **0.857 ± 0.122** over ten refits measures cluster stability, not analog validity. |
| **TerraNova / Team DaRK_MATTER** ([repository](https://github.com/Yakiyo/terra-nova)) | README reports 78,247 scorable 0.5° land cells (about 55 km at the equator), nine conditions, built-in Moon/Mars profiles, 3D global discovery, local high-resolution terrain views and rover-waypoint planning. | README reports ROC-AUC **1.00** on seven built-in target profiles against catalogued analog-like sites and humid / vegetated controls. Its interpretation explicitly narrows this to separating barren / analog-like land from humid or vegetated controls on a coarse grid. It is not a field-geology or mission-specific transferability test. This is a strong example of an understandable product story and a clearly scoped control task, not evidence of perfect general analog accuracy. |
| **Analog Twin** ([repository](https://github.com/escapeboy/analog-twin)) | README and metric files describe 2,315,318 indexed Earth/Moon/Mars points, roughly 926 m common terrain scale, 31 terrain features, multi-target discovery, SPICE-based solar geometry and field-campaign planning. | Its own v2 terrain known-analog test reports median site/target percentile **51.12** versus **48.54** for a random baseline of 1,000 points; its Moon subset is **51.12** versus **52.01** random, and Mars **50.91** versus **47.92**. Some catalogue sites are not evaluable or are snapped to nearby valid index points. This is a candid diagnostic rather than a claim of strong known-analog retrieval. Percentile direction and site selection need to be read with the published method. |
| **Earth Analog Explorer** ([repository](https://github.com/azrialahmad/earth-analog-explorer)) | README describes 30 sites (12 reference/seed sites plus 18 scanned candidates), approximately 6 km terrain windows, target comparisons and low-sun / bare-ground context. Its design is focused and easy to explain. | The repository documents an unresolved published-output caveat: an earlier one-direction crop bug meant many published “6 km” terrain summaries represented a roughly **6 × 12 km strip**; the fix had not yet been regenerated into the shipped values in the inspected README. The project explicitly says a full regeneration needs approval. This illustrates why source-level window geometry and regenerated outputs must be checked together. |

## 2. Do not create a false leaderboard

The reported quantities refer to different units:

- Team Shoemaker's ~10 km Earth windows;
- TwinWorlds' 0.25° grid (about 28 km at the equator, with longitude width shrinking with latitude);
- TerraNova's 0.5° grid (about 55 km at the equator);
- Analog Twin's approximately 926 m index support;
- Earth Analog Explorer's nominal 6 km window (with the published-output geometry caveat above);
- ANALOG-X's ~5.55 km candidate windows evaluated from approximately 925 m GLO-90 terrain support.

AUC, recall@top-5%, a cluster ARI, a percentile rank against random points, and a candidate count measure different things. They must not be used to rank these teams on one scale. Nor should a competitor's self-reported metric be treated as independently verified.

## 3. ANALOG-X: what is genuinely strong and what is still weak

### Evidence that can be stated

- **Global terrain inventory:** 26,475/26,475 enumerated Copernicus GLO-90 land tiles processed, zero reported tile failures and 5,852,396 terrain windows evaluated. This is complete for the listed land-tile inventory, not a global multi-sensor geology, climate or illumination survey.
- **Environmental screen:** 2,391/2,400 retained shortlist windows have land-cover records; of the 62 observed surface-screen leads, 57 pass a NASA POWER precipitation/humidity proxy and five are excluded. These are heuristic filters, not analog labels or measured field truths.
- **USGS reference data:** 45 PAAD dune-field centres across 12 countries and 18 source CSVs from five USGS data releases are downloaded / schema-audited by the release workflow. The aeolian data cover flux, wind, moisture, threshold-related fields, dune topographic-change intervals, particle size, mineralogy and geochemistry. See [the USGS process audit](USGS_AEOLIAN_PROCESS_REFERENCE_ANALYSIS.md) and [the benchmark design](AEOLIAN_PROCESS_BENCHMARK_DESIGN.md).
- **PAAD proximity audit:** median nearest reference-centre distances to the Mars sets are 179.53 km for the 1,200-window terrain shortlist, 4,309.71 km for 36 surface-screen survivors, and 9,529.39 km for 35 climate-proxy passes. The nearest centre is 19.38 km in the terrain shortlist and 112.09 km in each environmental subset. No centre is within one 5.55 km window width. These are centre-proximity diagnostics, not footprint intersections or labels.
- **Pakistan study leads:** Chagai, Hamun-i-Mashkel, Koh-i-Sultan and Hispar have desk-based Earth-observation / terrain context. They remain candidate field-study leads, not confirmed analogs or physical field observations.
- **Operational evidence workflow:** ATFA, Mission Rehearsal Lab, field capture/export and reviewer packets turn the research into a potential field-campaign process.

### Weaknesses that must remain visible

- Core terrain and secondary feature-family rankings disagree strongly (Spearman 0.0291 Moon; −0.0146 Mars; top-25 overlap 1/25 each).
- Ten core-feature weight scenarios produce top-25 overlap of 1/20/25 (min/median/max) for Moon and 3/17.5/25 for Mars; only one Moon candidate and zero Mars candidates persist in every tested scenario.
- The 96 terrain review cases and 41 ATFA site–experiment review cases have zero returned external decisions.
- The independent positive/negative label ledger is empty; AUC is correctly withheld.
- The project-specific Pakistan field observation ledger is zero.
- Target-specific global ranking profiles remain limited to Shackleton Rim and Nili Patera; nine Artemis III regions and six Mars environments are registered as planned ingestion targets, not active scored profiles.
- Global terrain support is about 925 m and does not establish rover-scale hazards or mobility.

## 4. What ANALOG-X should adopt from the benchmark

1. **Build the process-level aeolian benchmark before another generic similarity metric.** The five USGS source families now support a traceable descriptive process dossier. The next gates are footprint/CRS resolution, source-unit/method interpretation and independent pre-registered expert decisions. See [Aeolian Process Benchmark Design](AEOLIAN_PROCESS_BENCHMARK_DESIGN.md).
2. **Use task-specific hard negatives and site-level holdouts.** Borrow the experimental-design logic from Team Shoemaker and TerraNova, but do not borrow or transplant their AUC values. Keep all windows and repeated observations from one site or field campaign in one spatial group.
3. **Show a per-candidate evidence passport.** Every shortlist card should distinguish measured raster evidence, catalogue metadata, browse imagery, coarse proxy context, missing layers and next field measurements.
4. **Use model cards and failure explanations.** For each active planetary target publish the actual DEM/ROI version, coverage, masks, features, source hashes, supported task, rejected task and sensitivity result.
5. **Activate more planetary targets only after processing their own products.** Never reuse Shackleton or Nili Patera reference profiles for other Artemis / Mars locations.
6. **Keep the demo story focused.** Lead with the finding that a terrain resemblance is insufficient; show the environmental screen, process evidence, Pakistan field lead and honest validation boundary. Avoid adding another chatbot or decorative feature.

## 5. Judging and announcement status

The official NASA Space Apps schedule states that **Global Finalists are to be announced on 17 December 2026** and Global Winners on 26 January 2027. A Local Award or an attractive public repository does not establish Global Nominee or Global Finalist status. This document does not guess competitor qualification status or imply an unofficial ranking.

Official programme references:
- [2026 Space Apps Awards](https://www.spaceappschallenge.org/2026/awards/)
- [Space Apps judging guidance](https://www.spaceappschallenge.org/resources/judging/)

## 6. Benchmark provenance

Repository snapshots inspected on 5 December 2026:
- Team Shoemaker — results/auc_ci.csv, results/pipeline/T5_evaluation.csv, README and public demo.
- TwinWorlds — public/data/ml/learned-weights/model-card.json, public/data/ml/analogue-space/model-card.json, README.
- TerraNova — README and src/compute/validation.py.
- Analog Twin — docs/metrics.json, docs/limitations.md, README.
- Earth Analog Explorer — README, docs/VALIDATION.md, terrain-reader diagnostic/follow-up reports.

The metrics and implementation descriptions remain respective project teams' published claims. ANALOG-X has not independently re-run their code, reproduced their metrics or audited their source inputs. No code or project data has been copied.
