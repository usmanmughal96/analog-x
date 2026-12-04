# PAAD reference proximity audit

**Audit status:** source-backed proximity diagnostic only; no benchmark labels, AUC, precision or recall created.  
**Source:** USGS PAAD v1, DOI [10.5066/P9IFVZEX](https://doi.org/10.5066/P9IFVZEX), CC0 1.0.  
**Reproduction:** `python scripts/audit_paad_candidate_proximity.py`.

## What was checked

The committed USGS PAAD core-attributes CSV contains **45 named dune-field reference records across 12 countries**. All 45 representative centre-coordinate pairs are finite and within WGS84 latitude/longitude bounds. The ingestion inventory records **one CSV row with a field-count mismatch**; the proximity audit retains all 45 rows, records the anomaly, and verifies the on-disk file against the inventory SHA-256 and byte count before calculating distances. The report preserves the source item's stable ID and the source schema-audit summary.

For each site, the audit finds the nearest candidate-window centre in three separate Mars candidate sets: the retained **1,200-window Nili Patera terrain shortlist**, the **36** retained candidates that pass the heuristic surface screen, and the **35** that also pass the NASA POWER precipitation/humidity proxy. It does not treat the three sets as interchangeable.

## Results

| Comparison set | Sites | Minimum | Median | Within 100 km | Within 250 km | Within 5.55 km |
|---|---:|---:|---:|---:|---:|---:|
| Mars terrain shortlist | 45 | 19.38 km | 179.53 km | 10 | 35 | 0 |
| Mars surface-screen survivors | 45 | 112.09 km | 4,309.71 km | 0 | 2 | 0 |
| Mars climate-proxy passes | 45 | 112.09 km | 9,529.39 km | 0 | 2 | 0 |

The 5.55 km threshold is shown only as a reference scale equal to one candidate-window width. **It is not a spatial-intersection test.** The source provides representative centres and approximate site-area descriptions, not verified dune-field polygons used in this join.

## Interpretation

This is a useful external-reference check because it compares the actual 45 georeferenced PAAD records with persisted ANALOG-X candidate windows, and preserves the nearest candidate IDs and distances for independent inspection.

It also exposes an important limitation: the current Mars environmental screen does not simply retrieve the PAAD reference-centre locations. The nearest centre to the terrain shortlist is 19.38 km away; after the surface screen, the nearest centre is 112.09 km away. That is a **proximity diagnostic**, not proof that the model is wrong or that these PAAD sites must match Nili Patera. PAAD is aeolian-process-specific; the current terrain screen uses regional slope/relief and broad surface/climate proxies, and does not directly score dune morphology, sediment transport, sand composition or wind thresholds.

The candidate pool is only the stored 1,200-window shortlist and its 36/35 environmental subsets—not all 5,852,396 windows. Nearest-centre distance does not prove candidate-window intersection or a match to the full field-study area. Accordingly the audit creates **zero positive/negative labels** and computes **no AUC, precision, recall or model-accuracy claim**.

## What this enables next

- Obtain defensible dune-field polygons or better documented site extents from USGS/PAAD curators where available.
- Define an aeolian-specific transfer criterion before examining candidate scores.
- Compare process variables such as bedform type, source/sand composition, wind threshold and repeat-topography at compatible spatial and temporal scales.
- Obtain independent aeolian geomorphology review before any PAAD case is admitted to a labelled benchmark.
