# Feature-weight robustness and external analog reference benchmark

**Prepared:** 2026-11-30  
**Status:** implementation merged into `main` via PR #33 (merge commit `6a530805ca8b74f42afa9a4ab4023c6d3f4598f1`); diagnostics passed the full 1,200-row Moon and Mars shortlist CI audit. Independent scientific labels and external adjudication remain outstanding.

## Why this work was added

The current global screen has a complete Copernicus GLO-90 land-tile inventory and a core-only ranking contract. Its earlier sensitivity report compared blended *rank percentiles* from two feature families. That is useful, but it does not tell us whether one of the three core terrain features dominates the released ordering.

This addition tests the existing score under controlled feature-weight perturbations and prepares an external analog-reference register. It does not replace or reorder the released shortlist.

## Feature-weight perturbation audit

The declared core score is an equal-weight mean of IQR-normalized absolute differences from the target reference profile, transformed as:

`score = 100 \times \exp(-mean(|x_j - r_j| / s_j))`

where `x_j` is the candidate terrain descriptor, `r_j` is the planetary reference descriptor and `s_j` is the corresponding Earth-reference IQR scale.

Before testing alternatives, the audit recomputes the equal-weight score from the stored candidate metrics and requires agreement with the published core score to within 0.00011 index points. If this baseline reproduction fails, all perturbation results for that target are withheld.

For each core feature independently, the diagnostic creates three alternatives while leaving the other feature factors at 1.0:

- down-weight the feature to 0.5×;
- up-weight the feature to 2×;
- exclude the feature (0×).

The equal-weight baseline plus nine perturbations produce ten scenarios per target. Each scenario records Spearman rank correlation against the published core ordering, top-25 overlap, selected candidate IDs and how often candidates remain selected.

### Full-shortlist CI result (30 November 2026)

The draft-PR CI step executed the new audit against all **1,200 Moon and 1,200 Mars candidate rows** in the committed release, and both targets reproduced the existing equal-weight scores successfully. Each target completed ten scenarios.

| Target | Top-25 overlap min / median / max | Spearman vs published core min / median / max | Candidates remaining in top 25 in every scenario |
|---|---:|---:|---:|
| Moon | 1 / 20 / 25 | 0.4546 / 0.81505 / 1.0000 | 1 |
| Mars | 3 / 17.5 / 25 | 0.4683 / 0.7884 / 1.0000 | 0 |

This illustrates why reporting only full-list correlation would be misleading: broad ordering is moderately to strongly correlated in the tested scenarios, while membership at the very top of the shortlist is more sensitive. The minimum top-25 overlap was 1/25 for Moon and 3/25 for Mars. The result supports reporting score/rank uncertainty and avoiding a single definitive winner. It does **not** say the current top-ranked sites are wrong; it says the top-25 shortlist is not robust to the tested feature-weight choices.

CI workflow: [Verify and release completed global ranking](https://github.com/usmanmughal96/analog-x/actions/runs/46423187102). The run's scientific-tests job passed, and release was correctly skipped for this draft PR; no main-branch release or deployment was performed by that workflow.


**Interpretation:** this is a local sensitivity audit over the retained 1,200-candidate shortlist. It does not rescan the 26,475-tile inventory under each altered weighting. All inputs still come from the same Copernicus GLO-90 DSM; it is not independent-source validation, model accuracy, geologic equivalence or a probability. The published ranking remains unchanged.

## External analog reference register

`data/validation/known_analog_reference_cases.json` holds source-backed contexts documented by NASA and the USGS. The register now includes **13 NASA-documented research/training contexts**: Atacama, Svalbard, University Valley, McMurdo Dry Valleys, Kīlauea/Hawaiʻi, Northern Iceland, Medicine Lake lava caves, Death Valley rover-hazard rehearsal, Utah's Pilot Valley salts, Türkiye's Lake Salda shoreline sediments, Arizona's Verde Valley, and Iceland's Vikursundar ripples. These are task-specific published contexts drawn from NASA Astrobiology/Science field-site pages and the official NASA Planetary Analog Explorer.

The registry records the USGS 2020 **Known Terrestrial Analog Sites for Planetary Science** point-layer data release (DOI `10.5066/P9J72921`, CC0 1.0). The [official catalog record](https://data.usgs.gov/datacatalog/data/USGS%3A5f88940b82cebb8c13d912ee) describes a point layer of known analog research sites. We queried the linked public ArcGIS FeatureServer and retrieved all four object IDs it currently exposes. The checked snapshot contains four named volcanic points: Pisgah Lava Flow, Holuhraun Lava Flow, Oskjuvatn and Baugur. The source `AnalogBody` field is blank for all four, so the records are not assigned to Moon or Mars targets. Files and provenance are committed at `data/validation/usgs_terrestrial_analog_sites.geojson` and `data/validation/usgs_terrestrial_analog_sites_metadata.json`; the GeoJSON SHA-256 is recorded in the sidecar.

A coordinate QA pass compares each point geometry with the source `Lat`/`Lon` attributes. Three pairs agree within 100 m. **Baugur differs by 3.5341 km**, so both coordinate representations are preserved and its location is flagged for source review. This discrepancy is substantial relative to a 5.55 km candidate window. No point-to-window benchmark match is made from Baugur until it is resolved. The source gives points, not field-study polygons or route footprints, and the four records are not positive/negative classifier labels.

Each research-context case currently has:

- a task-specific description and primary-source URLs;
- a null `benchmark_label`;
- an `awaiting_independent_adjudication` review state;
- an unverified spatial-footprint state and explicit limitations.

The NASA gallery adds task-specific examples such as Death Valley rover hazard-avoidance rehearsal, Pilot Valley perchlorate/salt context, Lake Salda/Jezero sediment context, Verde Valley biosignature-preservation research and Vikursundar repeat drone-DEM monitoring. Exact field polygons and station coordinates are not published in the gallery record used here, so these cases remain footprint-unverified. These cases are **not** positive examples, negative examples, ANALOG-X field observations or classifier ground truth. The registry builder enforces null labels and reports zero AUC-eligible labels. A named site cannot be geocoded to a 5.55 km candidate window by guessing a centroid.

## Retrieved spatial snapshot

The live source download and integrity check ran in PR CI: [run 46424260788](https://github.com/usmanmughal96/analog-x/actions/runs/46424260788). It confirmed a complete 4/4 object-ID retrieval, WGS84 geometry conversion, and the coordinate-field comparison. The downloaded GeoJSON and sidecar are preserved in the repository. This does not expand the source beyond the four features exposed by that layer, and it does not resolve the absence of target/task attributes or field-study polygons.

## USGS point proximity to the ranked shortlists

The quantitative-validation pipeline now calculates each source point's nearest great-circle distance to a candidate centre in each retained 1,200-window shortlist. It computes results separately from the FeatureServer geometry and from the source `Lat`/`Lon` attributes; this is particularly important for Baugur.

CI result: [workflow run 46425183100](https://github.com/usmanmughal96/analog-x/actions/runs/46425183100).

| USGS point | Moon nearest shortlisted centre | Mars nearest shortlisted centre | Source coordinate QA |
|---|---:|---:|---|
| Pisgah Lava Flow | 229.2056 km | 100.2607 km | Within 0.1 km |
| Holuhraun Lava Flow | 618.2644 km | 84.7069 km | Within 0.1 km |
| Oskjuvatn | 606.0241 km | 73.2525 km | Within 0.1 km |
| Baugur | 614.5373 km | 84.6188 km | 3.5341 km discrepancy; review required |

Distances above use FeatureServer geometry. The attribute-coordinate distances are separately preserved in the generated quantitative report. **None of these four points is close to a candidate centre within a 5.55 km window.** The comparison is limited to the 1,200 retained candidates per target; it does not search all 5,852,396 evaluated windows.

This result must not be interpreted as four false negatives or as proof the sites are unsuitable. The USGS records are volcanic process-context points, the `AnalogBody` values are empty, and the source does not provide exact field-study polygons, target-specific tasks or mission criteria. A nearest-centre metric is not a window-intersection test or ground-truth evaluation. It is a useful diagnostic showing that the current terrain-profile shortlist does not reproduce these four specific point locations.

## Additional USGS aeolian reference dataset: PAAD

The USGS release [PAAD: The Planetary Aeolian Analog Database](https://www.usgs.gov/data/paad-planetary-aeolian-analog-database) (DOI `10.5066/P9IFVZEX`, CC0 1.0) is now ingested from its ScienceBase item. The committed core-attributes CSV contains **45 named dune-field reference records across 12 countries**. All 45 representative centre coordinates are valid WGS84 latitude/longitude pairs; the source item ID, byte count and SHA-256 are recorded in `data/validation/sciencebase_priority_data_inventory.json` and `data/validation/paad_reference_inventory.json`.

A reproducible proximity audit is published at `data/validation/paad_candidate_proximity_audit.json` and documented in [PAAD Candidate Proximity Audit](PAAD_CANDIDATE_PROXIMITY_AUDIT.md). It compares all 45 site-centre points with (a) the 1,200 retained Mars terrain shortlist, (b) the 36 Mars surface-screen survivors and (c) the 35 Mars climate-proxy passes. The median nearest-centre distances are 179.53 km, 4,309.71 km and 9,529.39 km respectively; the nearest centre in the terrain shortlist is 19.38 km away, versus 112.09 km for either environmental subset. No PAAD centre lies within 5.55 km of any centre in these sets.

This is an **external reference-proximity diagnostic**, not an accuracy benchmark. PAAD is specific to aeolian sites and processes, while the Nili Patera shortlist uses regional terrain morphology and broad surface/climate proxies. A dune field is not an automatic positive label for every Mars terrain feature. Its centre coordinate and approximate areal coverage are not verified field-study polygons, so nearest-centre distance does not prove candidate-window overlap or task transfer. No positive/negative labels, candidate verdicts, AUC, precision or recall are created. The next benchmark gate is to obtain defensible footprints and a preregistered aeolian-process criterion, then seek independent specialist adjudication.

## Negative-control policy

The registry currently contains no hard-negative controls. A site must not be called a negative merely because NASA or USGS did not list it as an analog.

A future negative control must be a plausible, task-specific lookalike with a defined footprint and independent evidence that it fails the named physical/process criterion. The schema validator requires the task, failure criterion, footprint reference, independent HTTPS source provenance and a null label pending review. Controls must be preregistered before inspecting ANALOG-X scores.

## Path to a defensible benchmark

1. Retrieve the USGS point-layer payload from the DOI/catalog record and record the exact file URL, timestamp, checksum, licence, CRS and attribute dictionary.
2. Determine whether records have sufficient task/target semantics; split broad entries into evidence-backed cases without inferring missing detail.
3. Reconcile each usable feature with the candidate-window footprint at matching spatial support. Preserve unmatched points and boundary ambiguities.
4. Add independently supported, task-specific hard negatives; freeze the control list before score inspection.
5. Invite qualified reviewers to independently adjudicate positive, negative, inconclusive or insufficient-evidence cases while blind to ANALOG-X scores and ranks.
6. Only after reviewer returns, use the private review key to import labels and run the spatially grouped evaluation. Review the spatial-group design and the rank-stratified sampling scheme before reporting metrics.

The existing blind review packet deliberately samples across six rank strata. Any resulting metric must be described as performance on that review sample and its stated criterion. It must not be presented as an unbiased estimate of prevalence or universal analog accuracy. AUC is withheld unless the existing minimum spatial-group and class-distribution gates pass; additional independent regions and reviewer agreement analysis are still needed.

## What this work does not close

- It does not obtain reviewer decisions.
- It does not create a Pakistan field dataset or populate `data/field_validation/observations.json`.
- It does not prove Chagai, Hamun-i-Mashkel, Koh-i-Sultan or Hispar are planetary analogs.
- It does not establish rover trafficability or mission safety.
- It does not change the released candidate rankings.

## Sources

- USGS, [Known Terrestrial Analog Sites for Planetary Science](https://www.usgs.gov/data/known-terrestrial-analog-sites-planetary-science), DOI [10.5066/P9J72921](https://doi.org/10.5066/P9J72921), publication date 2020-12-18, CC0 1.0.
- NASA Astrobiology, [Astrobiology Field Sites / Research Locations](https://astrobiology.nasa.gov/research-locations/): Atacama, Kīlauea, McMurdo Dry Valleys, University Valley and Svalbard entries describe different processes and experimental uses; they are not blanket analog labels.
- NASA, [Artemis II crew geology training in Iceland](https://science.nasa.gov/missions/artemis/nasas-artemis-ii-crew-uses-iceland-terrain-for-lunar-training/): a crew-training context, not a claim of environmental equivalence.
- NASA, [Apollo XIV geology training in Hawaii](https://science.nasa.gov/resource/apollo-xiv-geology-training-hawaii/): a historical lunar-geology field-training context, not independent validation of ANALOG-X scores.
- NASA Science, [Planetary Analog Explorer](https://science.nasa.gov/solar-system/analog-explorer/): gallery descriptions of task-specific field-research contexts at Medicine Lake, Death Valley, Pilot Valley, Lake Salda, Verde Valley, Vikursundar/Askja, Kīlauea and Atacama. The gallery does not supply exact field-study polygons for this register.
- USGS, [Known Terrestrial Analog Sites data catalog record](https://data.usgs.gov/datacatalog/data/USGS%3A5f88940b82cebb8c13d912ee).
