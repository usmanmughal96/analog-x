# ANALOG-X validation-first research plan

**Status:** protocol and execution gates; not a report of completed validation.  
**Prepared:** 26 December 2026  
**Scope:** scientific evaluation, Earth-observation processing, independent review and field-readiness evidence.

## Executive rule

ANALOG-X must not describe a terrain shortlist, source inventory, software test or model registry as proof that an Earth location is a valid lunar/Martian analogue. The current overall project maturity remains **R2 — reproducible, evidence-integrated research prototype** under the project's internal rubric. This plan defines the evidence required before making stronger claims.

The current evidence baseline is recorded in:
- [Research maturity and impact](RESEARCH_MATURITY_AND_IMPACT.md)
- [Quantitative validation output](../data/validation/quantitative_validation.json)
- [HLS temporal inventory methods](HLS_TEMPORAL_INVENTORY.md)
- [Primary awards closeout audit](PRIMARY_AWARDS_CLOSEOUT_AUDIT_2026-12-16.md)

## 1. Validation workstreams and exit gates

| Priority | Workstream | Required work | Exit evidence |
|---|---|---|---|
| P0 | Reproducibility | Rebuild every published table/ranking from pinned inputs; verify checksums, units, missingness and deterministic outputs | Clean-run report with input commit, tool versions, checksums and row-level reconciliation |
| P0 | Ranking robustness | Recompute rankings under alternative terrain metrics, source products, feature families and weights; report rank correlation and top-K overlap | Sensitivity report with all tested configurations, not only the preferred result |
| P0 | Independent review | Return blinded terrain and ATFA review packets; record reviewer expertise, conflicts, rubric answers and disagreement | De-identified review dataset, inter-rater agreement and adjudication log |
| P1 | HLS raster processing | Retrieve authorised HLS L30/S30 reflectance and Fmask/QA assets; decode QA; co-register; preserve masks and provenance | Reproducible chip manifest with pixel-level valid/cloud/shadow/snow fractions and checksums |
| P1 | Spatial-temporal evaluation | Freeze geographically separated and temporally separated holdouts before any model fitting or tuning | Split manifest, leakage audit and baseline/model comparison on untouched holdout |
| P1 | Earth-process benchmarks | Reproduce public USGS/PAAD process evidence while preserving study-specific units, sampling design and dependence | Independent reproduction report; no cross-planet transfer claim from Earth-only reproduction |
| P2 | Pakistan field protocol | Convert four desk-evidence leads into permissioned, safe, GNSS-linked measurement plans | Approved field protocol, instrument calibration, field ledger and repeat observations |
| P2 | Model experiments | Only after P1 data and labels exist, run Prithvi/JEPA experiments against simple baselines | Reproducible model card, holdout metrics, calibration and ablation report |

## 2. Ranking robustness — minimum analysis

The quantitative audit currently marks ranking integrity as ready, but explicitly says this is schema/order integrity rather than scientific accuracy. It also reports substantial disagreement between the two Moon ranking families (Spearman 0.0291; top-25 overlap 1/25). This is a material uncertainty, not a cosmetic caveat.

For Moon and Mars separately:

1. Preserve the current declared core ranking as a baseline; do not silently replace it.
2. Recompute rankings for each defensible feature family independently.
3. Run leave-one-feature-family-out and leave-one-source-product-out analyses.
4. Compare Copernicus terrain with available independent terrain products only where coverage and measurement semantics are compatible.
5. Report Spearman and Kendall rank correlations, top-10/25/100 overlap, rank displacement and candidate inclusion/exclusion.
6. Bootstrap at the spatial-block level, not at the pixel/window level, to avoid treating neighbouring windows as independent samples.
7. Mark candidates whose inclusion depends strongly on weights or a single source as **rank-unstable**.
8. Publish the full configuration grid, including negative and inconclusive results.

Do not select a preferred weight set by looking at the eventual expert labels. If labels are later used to tune weights, reserve a separate untouched external test set.

## 3. Independent review protocol

### Existing review inventory

- 96 blinded terrain review cases are prepared; returned expert decisions are currently zero.
- 41 ATFA review cases are prepared; returned expert decisions are currently zero.
- These packets are not validation results until qualified reviewers return completed decisions.

### Required review record

Each returned record should include:
- Random case ID; no model rank, score, candidate narrative or preferred answer shown to the reviewer.
- Reviewer discipline and relevant experience; conflict-of-interest declaration.
- Evidence actually inspected, including imagery/product version and date.
- A structured judgement: support / reject / indeterminate, plus confidence and reason.
- Whether the evidence is adequate at the stated spatial scale.
- Specific missing observations that would change the judgement.

Use at least two independent reviewers per case where feasible. Preserve individual ratings before adjudication. Report raw agreement and an appropriate chance-corrected agreement statistic with confidence intervals; do not collapse disagreement into a single consensus label without retaining the originals.

### Reviewer governance

Before sending packets, the project owner must complete and approve a plain-language data-handling notice covering purpose, voluntary participation, attribution preference, storage, retention, withdrawal/contact route and whether responses may be published in de-identified form. Do not publish names, email addresses or identifiable reviewer comments without explicit permission. No reviewer invitation is authorised by this document alone.

## 4. HLS pixel-processing gate

The current HLS work is **metadata-only**: 6,646 scene hits across four Pakistan reference-window searches, 5,691 unique scene IDs, 16 seasonal candidate slots, zero reflectance pixels downloaded, zero QA pixels decoded and zero JEPA/Prithvi inference runs. These counts describe catalogue discovery, not processed observations.

### Processing sequence

1. Confirm authorised NASA Earthdata access and the terms/access conditions for each asset. Do not bypass authentication or commit credentials.
2. Resolve each selected STAC item to its actual reflectance and Fmask/QA assets; save item ID, collection, platform, acquisition time, processing version, asset URI and checksum.
3. Keep HLS L30 and S30 provenance distinct. Do not assume identical band availability or sensor characteristics.
4. Decode the documented HLS Fmask/QA bit fields using the collection's official product guide. Record cloud, cloud shadow, snow/ice, water and fill/invalid masks separately.
5. Apply documented reflectance scale factors and fill values. Preserve raw values and the exact transformation metadata.
6. Reproject/resample only under a declared grid policy. Keep a fixed 30 m analysis grid per site and record resampling method.
7. Calculate valid-pixel fraction and per-class QA fractions for each chip. Do not treat scene-level cloud metadata as pixel-level QA.
8. Compute indices only where their required bands are present and pixels pass QA. Record formula, band mapping and valid-pixel denominator.
9. Preserve missingness. Never replace cloud, shadow, snow or missing observations with zero or a fabricated spectral value.
10. Freeze a four-date seasonal stack only after each frame passes the declared quality gate. The Hispar DJF candidate has 47% scene-level cloud metadata and must remain flagged until pixel QA proves otherwise.

### Chip manifest minimum schema

Each chip record must carry: site ID; reference-coordinate/buffer definition; STAC item ID; collection; platform; tile; acquisition timestamp; processing version; band names/order; reflectance scale; CRS; affine transform; pixel size; dimensions; asset checksums; QA decoder/version; valid/cloud/shadow/snow/fill fractions; resampling; preprocessing code commit; and explicit exclusion reason if rejected.

A chip is not a field observation, mineral identification or analogue label.

## 5. Spatial-temporal holdout and model evaluation

No model inference should be presented as evidence until the raster and label gates above are met.

- Split by geographic blocks/site regions, not random pixels or adjacent windows.
- Keep all dates from a held-out site or spatial block out of training and tuning.
- Where temporal generalisation is claimed, reserve later acquisition periods as a separate temporal holdout.
- Publish split IDs and a leakage audit before model training.
- Compare against transparent baselines first: terrain-only ranking, simple spectral indices where physically appropriate, and a non-foundation-model statistical baseline.
- Treat Prithvi-EO-2.0 as a pretrained representation/backbone, not an out-of-the-box mineral or planetary-analogue classifier.
- Treat JEPA as an experimental representation-learning approach; do not claim predictive capability without a defined downstream task and held-out labels.
- Report task-appropriate metrics, class prevalence, confidence intervals, calibration, failure cases and subgroup/site performance. For imbalanced labels, include precision-recall analysis; do not rely on accuracy alone.
- Use spatial-block bootstrap or another dependence-aware uncertainty method. State when sample size is too small for a reliable estimate.
- Report model-versus-baseline performance and ablations. If no model beats the baseline robustly, report that result and do not deploy the model as a ranking authority.

## 6. Pakistan field measurement protocol

The four locations remain **research leads**, not confirmed analogues, surveyed study plots or approved field destinations.

| Research lead | Minimum field measurements | Remote-sensing linkage |
|---|---|---|
| Chagai small salt playas | GNSS facies polygons; VNIR/SWIR spectra; grain size; soil/sediment moisture; XRD/XRF mineralogy; wet/dry repeat visits | Pixel-to-sample match, surface condition and seasonal change |
| Hamun-i-Mashkel | GNSS elevation transects; shoreline/facies mapping; moisture and grain size; repeat observations across hydrological states | Ephemeral water extent, sediment change and wet/dry response |
| Koh-i-Sultan | Permissioned outcrop mapping; GNSS-linked rock/alteration spectra; petrography and laboratory chemistry tied to sample IDs | Alteration/mineral mapping with explicit lithology and scale |
| Hispar Glacier | Repeat GNSS-controlled terminus/debris observations; debris-thickness transects; surface temperature; calibrated field imagery | Glacier/debris boundary change and seasonal surface conditions |

Before any visit: obtain land/access permissions, institutional and local approvals as applicable, a safety/risk assessment, weather/route review, emergency plan and instrument calibration. Do not publish precise sensitive sampling locations without permission. Record no observation as collected until it has a timestamp, method, operator, instrument/calibration metadata, coordinate uncertainty and sample/photograph linkage.

## 7. Claim-control matrix

| Evidence state | Permitted wording | Do not claim |
|---|---|---|
| Global terrain scan and rank integrity | “Global terrain discovery and reproducible shortlist” | “Globally validated analogue map” |
| HLS metadata inventory | “Seasonal acquisition candidates identified” | “Processed four-season spectral time series” |
| HLS chips with QA | “Pixel-screened Earth-observation features” | “Ground-truth mineralogy” |
| Model registry / architecture | “Model candidates and evaluation design prepared” | “AI model validated” or “JEPA/Prithvi powered results” |
| Returned expert review | “Expert-reviewed cases,” with count, discipline and agreement | “Consensus validated” if disagreement or coverage is weak |
| Permissioned field measurements | “Field observations collected at named sites” | “Field validated” until independent comparison and protocol criteria pass |
| External reuse with evidence | “Documented third-party reuse” | “Worldwide impact” based only on repository traffic or source-country coverage |

## 8. Immediate execution checklist

- [ ] Rebuild the current quantitative validation report from a clean checkout.
- [ ] Publish ranking sensitivity and rank-instability tables for both targets.
- [ ] Complete the reviewer data-handling notice before inviting reviewers.
- [ ] Return and audit the existing 96 terrain and 41 ATFA packets.
- [ ] Acquire and decode a small, authorised HLS pilot before scaling to all sites/seasons.
- [ ] Produce QA-screened chip manifests and visual QA examples.
- [ ] Freeze spatial-temporal holdouts before any model tuning.
- [ ] Benchmark transparent baselines before Prithvi/JEPA.
- [ ] Obtain field permissions and instrument/calibration plan before collecting observations.
- [ ] Update public maturity and impact claims only when each gate has auditable evidence.

## 9. Release rule

A release may report software/data engineering completion while scientific validation remains open. Every public release must state the evidence state, dataset date, source coverage, unresolved cases and validation status. A passing CI workflow is evidence that specified software checks passed; it is not evidence that an Earth site is scientifically equivalent to a lunar or Martian environment.
