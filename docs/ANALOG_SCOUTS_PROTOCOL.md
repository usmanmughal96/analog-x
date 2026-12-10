# ANALOG-X Analog Scouts: citizen-science pilot protocol

**Release status:** local annotation prototype and draft protocol; no volunteer dataset collected, no NASA affiliation, and no scientific validation claimed.

## Research purpose

Analog Scouts is intended to collect structured annotations of visible features in properly sourced Earth, Moon and Mars images. The initial pilot focuses on three annotation tasks:

1. Aeolian bedform morphology: points and crestline segments.
2. Visible surface-unit or texture boundaries.
3. Boulder, block-cluster and crater-edge observations.

The initial output is a provisional annotation record. It is not a mineralogical interpretation, geological map, planetary analog label, hazard assessment or rover-trafficability decision.

## Why citizen science may fit

NASA's researcher guidance says citizen science can help volunteers collect new data, extract value from existing data and analyze large datasets. It also recommends defining a NASA-relevant task, choosing a community/platform, creating training material and conducting a beta test. NASA says citizen-science projects must meet the same scientific standards as other SMD investigations. Guidance: https://science.nasa.gov/wp-content/uploads/2023/05/CitSci_For_Researchers_Read_Only.pdf

NASA's Planetary Science Division already lists projects such as Cloudspotting on Mars and Lunar Melt. Analog Scouts should complement existing activities and use their public data only under their original reuse terms; it should not duplicate those projects or imply NASA endorsement. Directory: https://science.nasa.gov/planetary-science/psd-citizen-science/

Zooniverse also invites NASA-relevant research teams to collaborate on volunteer workflows: https://www.zooniverse.org/get-involved/collaborate

## First prototype

- Contributors select target body/environment and one annotation task.
- Contributors identify source product/accession, source URL, acquisition date and reuse status.
- Contributors load a local image in the browser and create point or line annotations.
- Image coordinates are normalized to the image footprint.
- Exported JSON contains annotation geometry, label, confidence, timestamp, MIME type, file size, reuse status and SHA-256 when browser support is available. The user's local filename is deliberately omitted to reduce accidental personal-data disclosure.
- The image itself is not embedded in the export and is not uploaded.
- Unknown or restricted rights keep the contribution provisional and block redistribution.

## Proposed research-quality workflow

### 1. Prepare an approved image manifest

For every image, record provider, product identifier, processing level, acquisition date, spatial footprint, CRS when relevant, pixel scale, source URL, access date, license/reuse terms, SHA-256 and known image-processing steps. Do not launch volunteer tasks against a source whose reuse terms are unclear.

### 2. Train and beta-test

Prepare a tutorial, label definitions, scale examples, boundary cases, uncertainty guidance and a short competency check. Conduct a small beta test and revise confusing labels before wider recruitment.

### 3. Blind independent annotations

Target at least three independent annotators per image for the initial pilot. Hide existing annotations and expert references until the contributor submits. Mix known-control images into the queue, with control frequency and performance evaluation defined before analysis.

### 4. Measure agreement and adjudicate

Report annotation completeness, per-label agreement, uncertainty, inter-annotator disagreement and control-image performance. Use a suitable agreement statistic for the actual geometry and class design; do not force a single kappa statistic onto all annotation types. Preserve disagreement and send uncertain cases to qualified experts.

### 5. Promote data cautiously

An annotation can only be promoted from provisional to reviewed after a documented adjudicator decision, reviewer qualification, date, source reference and rationale. A reviewed image feature remains an image interpretation, not a direct field observation or a planetary analog label.

## Privacy, safety and data policy

- Do not ask volunteers for precise identity, home address, phone number or sensitive details.
- Use a pseudonymous contributor token only if justified by an approved protocol.
- Do not encourage visits to remote, hazardous, protected or restricted areas.
- The current prototype accepts local image files only and does not transmit content.
- Do not redistribute uploaded or exported imagery unless the source rights expressly allow it.
- For field observations, use the separate ANALOG-X Field Validation Kit and its permissions, safety, calibration and provenance gates.

## What is not yet established

- No NASA citizen-science partnership, selection, funding or endorsement.
- No volunteer recruitment or submitted records.
- No annotation consensus or expert-adjudicated dataset.
- No evidence that volunteer annotations improve ANALOG-X scientific results.
- No public submission campaign should start until image rights, training, beta-test, privacy, research governance and adjudication are approved.

## Local multi-contributor comparison tool

The Analog Scouts page imports individual JSON exports and groups records only when campaign ID, target body, task ID and source image SHA-256 agree. The optional contributor code is a study-issued pseudonym constrained to an opaque alphanumeric/underscore/hyphen token; exports do not request names, emails, home locations or local image filenames.

The first comparison report provides contribution counts, per-label and per-geometry descriptive counts, heuristic normalized-coordinate point-proximity groups, duplicate-code warnings, potential label disagreements and a raw pairwise nominal-label agreement fraction among the annotations grouped together. For candidate point groups with at least two coded contributors, it now reports a raw pairwise nominal-label agreement fraction: matching labels divided by all annotation pairs inside those heuristic groups. The result records the number of candidate groups, pairs and agreeing pairs; it is explicitly not chance-corrected kappa, verified geometry matching, consensus or expert accuracy. When there are no eligible pairs the value is null and the status is `not_estimable_no_multi_contributor_point_groups`. The configured tolerance is 0.015 normalized-coordinate distance units, not a physical scale. It retains line annotations without automatic clustering.

The groups are candidate overlaps, not object matching, validated inter-annotator agreement or consensus. The new pairwise fraction is conditional on this heuristic matching and is descriptive only; it is not chance-corrected and must not be reported as kappa or expert correctness. Study teams must preregister geometry-matching tolerances, image sampling, control items and the appropriate agreement statistic before publishing inferential results.


## Manifest-driven task and annotation validation

The browser workspace loads `data/citizen_science/task_manifest.json` before enabling image annotation, contribution import or export. The JSON manifest is the single source of truth for task IDs, permitted labels and geometry types; the frontend no longer maintains a separate hardcoded label dictionary.

Changing the task clears in-progress annotations so features collected under one protocol cannot silently be exported under another. Imported contributions must match a task in the current manifest, use one of that task's permitted labels and geometries, carry confidence values from 1 to 3, and express every point/line vertex in normalized image coordinates from 0 to 1. A point must contain exactly one vertex; a line must contain exactly two.

Contribution export requires the browser's Web Crypto SHA-256 implementation to succeed. If the checksum cannot be calculated, export is blocked rather than writing a null checksum that the comparison tool cannot later validate. This is still a client-side integrity check: it records the hash of the selected file, does not verify source ownership or reuse rights, and does not prove that two contributors are distinct people.


## Contributor quick calibration gate

The local annotation page now requires a three-question observation quick-check before a contributor can draw or export annotations. It reinforces three rules: describe visible texture/albedo rather than inferring mineral composition from RGB colour; use the uncertain label when scale or appearance is ambiguous; and complete an independent pass before viewing others' annotations.

The check runs in the browser, stores no answer choices and exports only a protocol identifier, completion flag and completion timestamp. Changing the annotation task clears in-progress annotations and requires the quick-check again. This is onboarding friction intended to reduce avoidable label misuse; it does not establish contributor expertise, guarantee annotation quality, replace a tutorial or certify independence. A public campaign still requires a reviewed training package, beta testing, control images, privacy/governance review and expert adjudication.


## Conservative treatment of uncoded annotations

The batch comparison now excludes point annotations with no coordinator-issued contributor code from proximity groups used to flag multi-code overlap. They remain in the total annotation and contribution counts and are reported separately as uncoded point annotations excluded from overlap. A point group is a multi-code candidate only when at least two distinct pseudonymous codes are present. Distinct codes still do not verify distinct human identities; duplicate codes are reported, and no consensus or independent-observer agreement is claimed. Line annotations remain unclustered.


## NASA citizen-science companion projects (reference-only)

The Analog Scouts page now links to three current official planetary-science citizen activities in a separate panel:

- **Lunar Melt:** NASA describes volunteers marking craters and boulders in Lunar Reconnaissance Orbiter imagery around impact-melt flows. This is a close reference for surface-feature annotation practice.
- **MoonDiff:** NASA's catalogue describes comparison of 1960s lunar imagery with modern images. This is a useful companion for time-separated image analysis, while registration, resolution and illumination must remain explicit.
- **Cloudspotting on Mars: Shapes:** NASA describes volunteer mapping of cloud formations in Martian atmospheric images. Atmospheric observations remain separate from ANALOG-X surface morphology.

These are external activities with their own tutorials, contribution systems and data-use requirements. ANALOG-X is not affiliated with or endorsed by them. No external contributor data or NASA project labels are imported into the local Analog Scouts pilot. Check the originating project's terms before reusing imagery, annotations or exports.

