# Independent analogue review and label-development plan

**Status (29 December 2026): preparation only; no independent decisions received.**

## Current evidence inventory

ANALOG-X now has three complementary review inputs:

- 13 NASA-documented research/training contexts in `known_analog_reference_cases.json`. None has a verified comparison footprint or independent label.
- 16 site records imported from the Planetary Analogue Catalogue (Le Cussan, 2026, CC BY 4.0). All 16 are marked **Draft** in the source catalogue; 7 published points were retained at their original published precision and 9 sensitive/region-only points were withheld. The geometry is point-only, not a field polygon.
- 7 task-specific candidate hard negatives. These are proposed failure hypotheses, not negative labels. Every decision and benchmark label remains null.
- 45 USGS PAAD v1 dune-field centres across 12 countries. The source is CC0 and author-designated for aeolian process analogy; the CSV supplies representative points and descriptive attributes, not validated site polygons or ANALOG-X benchmark labels.

These catalogues may overlap in site or setting. Do not sum them and call the total a count of unique Earth analogues. They also differ in source review status and are not interchangeable with instrumented field observations.

## Review unit: target × task × footprint × criterion

A site must not receive one universal label such as “Mars analogue”. The review unit is a specific target body and mission task at a defensible geographic footprint, with a predeclared criterion and evidence basis.

Allowed reviewer decisions:

- `positive_for_stated_task`
- `negative_for_stated_task`
- `mixed_or_partial`
- `not_evaluable`
- `insufficient_evidence`

A reviewer may decide that the same site is a useful positive for instrument rehearsal and a negative for material or environmental equivalence. That is an intended outcome, not a contradiction to be averaged away.

## Required evidence before adjudication

1. **Footprint:** surveyed or source-authorised polygon, transect, raster footprint, or explicitly documented point-support region. A catalogue centroid alone is not a field boundary.
2. **Target and task:** Moon/Mars/icy-moon target plus specific process, material, instrument, crew or operations task.
3. **Criterion:** measurable property and threshold, with source and units. If a threshold is not literature-supported, label it provisional and do not use it to create an accuracy claim.
4. **Source bundle:** primary peer-reviewed or agency data, date/version, licence, DOI/URL, scale, spatial support and known data gaps.
5. **Mismatches:** atmosphere, gravity, hydrology, pressure, temperature, mineralogy, biological state, human disturbance and operational setting as relevant.
6. **Reviewer independence:** domain, public profile/ORCID where available, conflicts of interest, date, confidence, evidence and rationale.

## Adjudication workflow

- Freeze the candidate list, task, footprint and rubric **before revealing ANALOG-X scores**.
- Two independent domain reviewers make separate decisions and write rationales. They must not see one another's decisions before submission.
- If they disagree, keep both records and obtain a third independent adjudicator. Never overwrite disagreement with a fabricated consensus.
- An independent reviewer may decline to label a case. `not_evaluable` and `insufficient_evidence` are valid decisions.
- Preserve raw reviewer decisions and the final adjudication as separate records. Do not store personal email addresses, private contact details or sensitive location coordinates in public files.

## Candidate negative controls

The seven entries in `task_specific_hard_negative_candidates.json` are **hypotheses** about task-specific mismatch: Río Tinto depositional setting, Boulby underground mine versus exposed playa, Lava Beds tube scale, McMurdo atmosphere/hydrology, Lake Vostok clean-sample uncertainty, Hamelin Pool modern oxygenated setting, and Mauna Kea Earth air/water/weathering. Each must be checked against primary sources and footprints before it can become a registered negative control.

A look-alike is not automatically a negative. A candidate is only a valid negative for a named task when independent evidence demonstrates that the specified criterion fails.

## USGS PAAD aeolian reference set

The 45 records in `paad_aeolian_reference_candidates.json` are an author-designated aeolian reference set from USGS PAAD v1 (DOI 10.5066/P9IFVZEX; CC0 1.0). They cover 12 countries and describe dune type, sediment source, composition, elevation, areal coverage, climate class and literature references.

They are useful for a named Mars aeolian-process rehearsal benchmark—e.g. bedform morphology, provenance/composition, wind/transport context or repeat topographic change—but not a generic positive set for every Mars site. Their WGS84 coordinates are representative centres, not validated polygons or complete field-study extents. The prior nearest-centre audit found the closest PAAD centre 19.38 km from the stored Mars terrain shortlist, and 112.09 km from the environmental-screen survivors; this is a proximity diagnostic, not a spatial-intersection or model-performance test.

Treat PAAD as a source-designated reference pool. Two independent aeolian specialists must still decide whether a particular centre/footprint is relevant to a specified experiment before it can enter a labelled benchmark. The imported 45 rows have `benchmark_label=null`.

## Spatially blocked evaluation gate

The existing label-validation implementation uses spatial groups as the unit of independence. Keep its current release gate:

- at least 5 held-out spatial groups;
- at least 2 held-out groups containing positive labels;
- at least 2 held-out groups containing negative labels;
- a deterministic 20% spatial-group holdout;
- 2,000-resample group bootstrap where at least 200 valid group resamples exist.

Until all conditions are met, AUC, accuracy and confidence intervals stay null. Do not randomly split neighbouring windows. Do not use the same sources to create labels and to claim independent validation.

## External catalogue attribution

The imported Planetary Analogue Catalogue is made available under CC BY 4.0. Cite Le Cussan (2026), retain the original per-site references, indicate that ANALOG-X made a derived import, and preserve source review state. The import is not an endorsement or validation by the source maintainer.

## What would close the evidence gap

The gap is not closed by adding more catalogue rows. It closes when independent reviewers return decisions for task-specific footprints, disagreements are handled transparently, spatial groups are defensible, and project-owned field observations are captured with GNSS/time/instrument/protocol/QA provenance.

**Current counts:** 81 reviewer worksheet rows (13 NASA contexts + 16 external catalogue records + 7 candidate hard-negative hypotheses + 45 USGS PAAD centres); 0 independent positive labels; 0 independent negative labels; 0 reviewer decisions returned; 0 verified field polygons; 0 ANALOG-X-owned physical field observations. The 81 rows are not necessarily 81 unique physical places.
