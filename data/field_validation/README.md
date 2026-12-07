# Pakistan field validation campaign

**State: planned only. No site visits or new observations are claimed.**

The machine-readable station plan is [campaign_plan.json](campaign_plan.json). It defines permission and safety gates, proposed station types for four Pakistan study candidates, field measurement requirements and evidence-release procedures.

## New paired-site pilot protocol

The browser Field Validation Kit now has an AX-PAIRED-HAMUN-001 capture mode for the arm, matched pair, transect, controlled surface class, separate instrument time and permission decision. It also stores a separate transect-boundary reference containing at least ten unique surveyed vertices and a frozen orbital-map checksum. The mode does not grant access. The draft [AX-PAIRED-HAMUN-001 protocol](paired_site_experiment_protocol.json) defines a narrow field-to-orbit test for exposed dry/damp playa and basin-margin boundary mapping. It compares an ANALOG-X-selected area with a conventional expert-selected comparator under matched transect methods and independent blinded boundary adjudication. The three matched transect-pair minimum is a descriptive feasibility pilot, not a powered confirmatory experiment.

**This protocol is not formally registered, independently reviewed, permissioned or executed.** The project observations ledger remains empty and must not be populated from illustrative fixtures or external USGS studies. See the [protocol report](../../docs/PAIRED_SITE_EXPERIMENT_PROTOCOL.md).

## Field kit

Use the browser [Field Validation Kit](../../field-validation.html) to draft planned stations and, after an authorized visit, capture actual measurements. The tool stores data in the local browser only; it does not upload observations. Export JSON/CSV, retain original photo and instrument files, and submit a controlled repository change for review.

## Site-specific field priorities

- **Chagai small playas:** playa-margin to interior transects, observed crust and sediment texture, environmental measurements, and permission-led sampling only.
- **Hamun-i-Mashkel:** basin margin, playa surface and ephemeral channel/fan transitions; the paired-site pilot targets one mapping task here without inferring basin-scale hydrology.
- **Koh-i-Sultan:** expert-led outcrop and contact descriptions, including mapped tuff, agglomerate and andesitic units; no assumed basaltic match.
- **Hispar Glacier:** high-hazard, professional glacier-team-only work; begin with safe proximal viewpoints and avoid glacier-surface access without specialist risk controls.

## Evidence gate

A field record is not a verified result merely because it has been entered. Each station requires georeferenced measurements, original media identifiers, instrument/calibration details, permits/safety context and uncertainty notes. Independent review must identify the reviewer, date and scope before the evidence state can be raised. Review validates only the measured local property, not Moon/Mars equivalence, resources, landing safety or rover traversability.


The paired mode collects a primary observer code and an explicit permission decision alongside the existing permission evidence notes. The Field Kit remains local-first and does not authorize a visit.


## Boundary-error analysis

A separate projected boundary-error analysis script consumes the Field Kit's transect-boundary export and the frozen orbital GeoJSON with matching SHA-256 metadata. It requires an analyst-declared projected CRS and reports per-transect vertex distances and matched-pair differences. No synthetic test records are committed as field observations.
