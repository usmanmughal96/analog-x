# ANALOG-X Scientific Validation: next execution sprint

**Snapshot:** 9 December 2026  
**Purpose:** convert the existing research-processing foundation into independently reviewable evidence without promoting proxies, source metadata or engineering checks into scientific validation.

## Current verified position

The repository's latest quantitative validation report has status diagnostic_only. The global ranking release is structurally ready: 26,475 of 26,475 enumerated Copernicus GLO-90 land tiles processed, 5,852,396 terrain windows evaluated, 1,200 retained candidates per target and 24 of 24 processing shards received. Structural readiness does not establish ranking accuracy.

The environmental screen covers the retained 1,200-candidate shortlists, not all 5.85 million windows. It reports 2,391 of 2,400 land-cover records, 62 observed surface-screen leads and 57 climate-proxy passes. These thresholds remain heuristic.

The current core-versus-secondary terrain-family rank correlation is 0.0291 for the Moon and -0.0146 for Mars; top-25 overlap is 1 of 25 for each target. Weight-sensitivity diagnostics also show that top-set membership changes under alternative feature weights. These are diagnostics from the same GLO-90 DSM, not independent truth tests.

The independent analog-label validation report has zero labels for both Moon and Mars, no spatial groups, and no AUC. The blinded terrain review packet contains 96 cases; the ATFA packet contains 41 site-track cases. Both are review instruments, not reviewer decisions. A private multi-rater intake now preserves more than one decision per opaque terrain case and builds a de-identified descriptive agreement report; no external review responses have been received. The terrain-review browser desk and private importer now require and retain `data_handling_acknowledgement: true` for completed assessments. However, the public reviewer data-handling notice remains an incomplete template: its custodian, private contact route, authorized archive-access roles and retention/deletion details must be completed before identifiable reviews are invited or imported. The ANALOG-X physical field-observation ledger contains zero observations. The campaign-portfolio optimisation module now has a conventional hard-constrained SciPy/HiGHS MILP baseline sharing the unpenalized objective coefficients with the QUBO builder. The committed 9 December benchmark reports optimal MILP solutions matching exact enumeration for the four-site reference and deterministic 12- and 24-candidate synthetic cases. The 40-candidate synthetic case produced a feasible incumbent at the 10-second limit but did not prove optimality. The committed run reported relative MIP gap 1.071; an independent corrected-head CI rerun reported 1.067 with the same incumbent. The dual bound varied slightly at the time limit, so these are two timed-out solver snapshots, not competing optimal answers. These are finite optimisation-method checks, not field evidence. The first matched fixed-versus-seeded-random local QAOA initialization pilot is complete on the same four-candidate synthetic input: fixed initialization recovered the exact finite-input optimum in 4/4 runs (2.34% mean feasible shots), while seeded-random initialization did so in 1/4 (3.08% mean feasible shots). The expanded 12-seed comparison is also complete on that same frozen input: fixed initialization recovered the exact optimum in 12/12 runs, compared with 9/12 for seeded-random; mean feasible-shot fractions were 2.23% and 2.67%, respectively. All 24 runs returned a feasible sample, and the paired results are byte-reproducible under two Python hash seeds. The expanded result is still a single synthetic instance, not a benchmark across 12 independent problems; it does not establish a universally better initialization strategy. No IBM QPU job, device-noise study or quantum-advantage result exists. See the [four-seed pilot](../data/quantum/qaoa_initialization_seed_study_2026-12-09.json), [12-seed result](../data/quantum/qaoa_initialization_seed_study_12seed_2026-12-09.json), and [corrected-head CI artifact](https://github.com/usmanmughal96/analog-x/actions/runs/48248516411).

## Sprint objective

Deliver one independently reviewable experiment benchmark and prepare one permitted, instrumented Earth field pilot. Do not expand the universal ranking score or label candidates automatically.

## Workstream A — obtain independent terrain decisions

**Pre-invitation blocker:** complete and approve the owner-controlled fields in [REVIEWER_DATA_HANDLING_NOTICE_TEMPLATE.md](REVIEWER_DATA_HANDLING_NOTICE_TEMPLATE.md): named custodian/role, private contact route, authorized archive-access roles, retention/deletion trigger and any compensation arrangement. Confirm any applicable institutional or ethics requirements. Supply the completed notice to reviewers and capture their explicit acknowledgement. The browser desk and importer enforce `data_handling_acknowledgement: true`, but the software control does not complete the notice or replace legal, institutional or ethics review. Do not solicit identifiable review returns while this gate is open.

1. After the notice gate is closed, recruit reviewers with demonstrable expertise in planetary geomorphology, terrestrial geomorphology, remote sensing and/or field geology. Match the review case to the reviewer's actual expertise.
2. Send the exact-version public blinded 96-case packet, its scope instructions and return schema. Keep the owner-private case key outside the repository and outside reviewer materials.
3. Ask for independent positive, negative, inconclusive or insufficient-evidence decisions, rationale and independent references. Do not expose ANALOG-X scores, ranks or the private mapping.
4. Archive every returned reviewer decision in the private multi-rater response ledger; retain positive, negative, inconclusive, insufficient-evidence and explicit disagreement outcomes. Run the de-identified agreement report before any adjudication.
5. Define spatial groups before inspecting score values. Preserve nearby or geologically related cases in the same group. Keep the raw response archive and owner-private case key outside the repository.
6. Keep AUC withheld until the existing gate is satisfied: at least five held-out spatial groups, both classes present, and at least two held-out groups for each class.

Exit condition: a private, versioned reviewer-level response archive; a de-identified report of response coverage and disagreement; an explicit, separately documented adjudication record for any binary candidate label; and a reproducible spatially blocked evaluation report. Never convert reviewer agreement into truth automatically. If the group/class threshold is not met, report that honestly and continue collecting evidence.

## Workstream B — independently review experiment transferability

The same completed data-handling notice gate applies to ATFA reviewers. The ATFA response schema already includes its acknowledgement field; capture it only after the completed notice has been supplied. Do not invite identifiable returns before the owner-controlled notice fields are complete.

1. Use the 41-case ATFA site-by-experiment packet; do not ask reviewers to score whole-site resemblance.
2. Recruit domain reviewers for the relevant experiment track only: aeolian process, playa sedimentology, volcanic geology, cryosphere or remote sensing.
3. Require rationale, confidence, independent source references, scope boundaries, missing evidence and proposed rule changes.
4. Preserve disagreement and insufficient-evidence results.
5. Do not calculate inter-rater agreement as if repeated tracks at one site were independent sites.

Exit condition: independently returned site-track decisions, with a documented review scope and source audit. A review validates only the stated narrow rehearsal claim, not planetary equivalence or mission suitability.

## Workstream C — finish the first process-specific benchmark

Use the existing USGS aeolian datasets as external Earth-study evidence. The current releases contain source CSVs covering mass flux, wind, moisture, threshold-related fields, dune topographic change, grain size, mineralogy and geochemistry. The Grand Canyon intake has additional source-definition and geometry issues recorded in its schema-1.4.0 audit.

Priority actions:

- Resolve the Grand Canyon source-author questions about the exact-20% inactive-cover definition, geometry issues, River KM discrepancies and footprint/centreline correspondence. No labels or site-ID joins should be created before resolution.
- Keep Ztot distinct from direct aeolian mass flux.
- Confirm units, measurement methods, time support, footprint, CRS and uncertainty for every variable before comparing source families.
- Define a narrow Mars process question and preregister the comparison variables, expected differences, negative cases, holdout groups and stopping criteria before examining model outcomes.
- Evaluate the Earth process benchmark first as a within-Earth reproducibility exercise. Only later test a specifically justified Earth–Mars transfer claim.

Exit condition: an executable protocol, versioned inputs, exact processing outputs, source-native units, bounded interpretation and independently reviewed criteria. Data ingestion alone is not a completed benchmark.

### Completed diagnostic extension — Lees Ferry repeated-location trends (7 December 2026)

A second, all-days analysis now complements the existing first-to-last paired endpoint diagnostic. It aggregates paired moisture and empirical PI-SWERL measurements by day at each coordinate location, estimates per-location Theil–Sen slopes, keeps Sandbar and Dunefield separate, and reports leave-one-location-out sensitivity. In the 40-row USGS threshold file, all 8 Sandbar locations show decreasing trends in both variables; all 4 Dunefield locations show increasing moisture, while threshold decreases at 3 of 4. Sandbar has four paired days per location; Dunefield has only two, so its slopes are two-point changes rather than multi-day trend estimates. The source file is SHA-256 pinned and a regression workflow rebuilds the report byte-for-byte. This strengthens the within-study descriptive record but does not complete the Earth-process benchmark or establish causation, independent analog labels, or Earth–Mars transfer.

## Workstream D — close priority planetary reference-quality gaps

### Moon / Shackleton

- Run the mission-date SPICE illumination workflow for an explicit UTC interval supplied by an authorized mission/research user.
- Extend beyond the current nine Site04 checkpoints where source support allows.
- Quantify DEM registration and error covariance; distinguish interpolated terrain coverage from positive-return support.
- Obtain the lunar atlas data-quality code legend and independent lunar cartography review.
- Propagate Diviner model, fit, calibration and registration uncertainty; current spatial bootstrap intervals are not total uncertainty.

### Mars / Nili Patera

The latest processed quality report has ten controlled CTX catalogue footprints intersecting the original MOLA window and two selected remote COGs processed. The second COG has 431 paired observed MOLA cells, +126.2574 m descriptive DTM–MOLA mean bias and 3×3 block biases of +108.6409 to +148.9612 m; one sample-wide mean-offset decomposition leaves 16.3157 m RMSE only as a diagnostic. These CTX DTMs are MOLA-controlled, so the residuals are not independent validation and the offset subtraction is not a correction or datum transformation.

- Resolve the CTX–MOLA vertical offsets before treating CTX as an absolute elevation reference.
- Demonstrate horizontal and vertical reference-frame equivalence, temporal support and gridding semantics.
- Seek co-located HiRISE/CTX/HRSC evidence for the declared comparison footprint or formally preregister a new AOI.
- Do not subtract a sample-wide bias and call the resulting surface corrected without independent control.
- Obtain independent planetary geomorphology review of the selected process and footprint.

Exit condition: a target-specific data-quality report with quantified remaining uncertainty and an independent review record. This does not establish rover mobility.

## Workstream E — prepare the Pakistan field pilot

The existing campaign plan is preparation only. It does not authorise access or travel. No ANALOG-X field observations are currently recorded.

Before any field visit:

- Confirm local permission, site access, environmental/protected-area rules and current safety/security conditions with competent local partners.
- Name a qualified field lead, instrument operator, data manager and emergency contact.
- Pre-register station IDs, methods, units, repeats, timestamps, coordinate method and uncertainty.
- Record instrument make/model/serial, calibration or field-check method, raw-file IDs, original photographs and sample custody.
- Preserve non-observations and inaccessible stations.
- Have a second person check the data package before controlled publication.

The Chagai playa campaign is a possible first narrow pilot only if access, security, weather, field-team competence and method feasibility are confirmed. Hispar remains a professional glacier-team-only concept; do not treat it as a low-risk volunteer activity.

Exit condition: an authorized pilot with raw instrument/media records and a reproducible station-level QA report. An observation validates only the local property measured, not Moon/Mars equivalence.

## Workstream F — maintain a transparent release

For each new release, publish:

- Input source IDs, licences, versions and SHA-256 values.
- Processing version, configuration and test results.
- Observed, model-derived, proxy, metadata-only, missing and unresolved evidence separated.
- Independent reviewers and their scope, without exposing private contact information.
- Failed checks, disagreements and unresolved source questions.
- The exact claim that each dataset can and cannot support.

## Workstream G — compare local QAOA with a strong classical baseline

The first constrained portfolio MILP baseline is now committed. It uses the same unpenalized objective coefficients as the QUBO, represents pairwise interactions with binary product variables, and enforces selected-site count and abstract budget as hard constraints. The first benchmark run reached proven optimality and matched exact feasible-subset enumeration for the four-site reference and 12- and 24-candidate deterministic synthetic cases. The 40-candidate case produced a feasible incumbent at a ten-second time limit but remained unproven. The committed run reported relative gap 1.071; a corrected-head CI rerun reported 1.067 with the same incumbent, showing time-limit bound variation rather than a proven optimum. Full values and limits are in [the benchmark snapshot](../data/quantum/classical_milp_benchmark_2026-12-09.json) and [repeat CI artifact](https://github.com/usmanmughal96/analog-x/actions/runs/48248516411).

This is **not** a QAOA-versus-MILP result. Current QAOA statevector experiments use only the four-site illustrative input. No QAOA experiment has yet been run on the larger synthetic inputs; no IBM QPU job or quantum advantage is claimed.

Next computational experiment:

1. Choose one small deterministic synthetic problem (initially 4 synthetic candidates, then 6–12 only if matched-run statevector runtime permits) and freeze its seed, objective coefficients, selected-site count and budget.
2. Solve exactly by enumeration, solve with the hard-constrained MILP, then run local statevector QAOA on the exact same finite input.
3. Check the raw sampled bitstrings against hard cardinality and budget constraints; report feasible-shot rate, best feasible objective gap, exact/MILP agreement, wall time, qubits, shots, seed and optimizer evaluations.
4. Repeat enough seeds to show variability. Preserve an MILP time-limit incumbent and gap explicitly; never describe it as optimal when the solver did not prove optimality.
5. Keep all larger benchmark candidates synthetic and labelled as algorithm tests, not real sites or field logistics.

The first matched exact/MILP/QAOA pilot is implemented and reproduced; its low feasible-shot result is preserved in [the matched report](../data/quantum/matched_qaoa_milp_2026-12-09.json). The follow-on COBYLA convergence study is also complete and reproducible: on the same four-candidate synthetic input, mean feasible-shot fraction rose from 2.73% (4-evaluation cap) to 3.81% at 20/60 evaluations. Seed 7 recovered the exact optimum at 20 evaluations; seed 42 remained feasible but suboptimal. COBYLA stopped after 18/19 evaluations at both the 20 and 60 caps, so the larger cap added no benefit. The full summary is in [the convergence result](../data/quantum/qaoa_convergence_study_2026-12-09.json), with full objective traces in the linked CI artifact.

The four-seed paired initialization pilot is complete and byte-reproducible. On this one synthetic four-candidate input, fixed starts recovered the exact finite-input optimum in 4/4 runs; seeded-random starts recovered it in 1/4. Mean feasible-shot fractions were 2.34% (fixed) and 3.08% (seeded-random), demonstrating why feasible-shot rate and best-feasible quality must remain separate endpoints. The seeded-random mode's three non-exact best-feasible gaps averaged 0.54375 QUBO-energy units; all eight runs still produced at least one feasible shot. This is not enough evidence to select a universally better initialisation strategy.

The 12-seed synthetic initialization result is recorded in [the committed summary](../data/quantum/qaoa_initialization_seed_study_12seed_2026-12-09.json). A separate local statevector sensitivity pass on the four-site illustrative Pakistan portfolio also completed: penalties 25/100/1000 yielded 6.58%/6.25%/5.50% feasible-shot rates, while four random initial-angle seeds all returned the same exact finite-input best portfolio (mean feasible-shot rate 5.04%). These are different finite-input runs and are not pooled with the 12-seed synthetic comparison. The combined details are in the [9 December sensitivity summary](../data/quantum/local_qaoa_sensitivity_2026-12-09.json) and [corrected-head CI run](https://github.com/usmanmughal96/analog-x/actions/runs/48248516411). The 40-candidate MILP gap also varied from 1.071 to 1.067 across 10-second runs with the same feasible incumbent; neither timed-out run proved optimality. Before moving to 6–8 candidate synthetic scaling, review the full artifacts and keep outcomes separated by input and objective-builder revision. Expected-QUBO-energy reduction remains distinct from best-feasible portfolio quality; local COBYLA termination is not a global convergence guarantee. No real site/logistics inputs or IBM hardware are introduced.

Exit condition: same-input exact/MILP/local-QAOA runs remain reproducible, all feasible samples pass the original hard constraints, results include adequate seed variability, solver optimality/gap is correct, and no speedup or quantum-advantage claim is made. Hardware remains a later, separately approved experiment.

## Stop conditions

Do not:

- calculate or publish AUC from unreviewed or score-derived labels;
- call a climate proxy or terrain resemblance a planetary analog label;
- treat PAAD centres as field polygons or automatic positives;
- equate separate USGS sites by chainage alone;
- recode Grand Canyon source polygons to resolve the exact-20% wording mismatch;
- infer water, ice, mineralogy, resource grade or rover safety from browse imagery or coarse terrain metrics;
- call the Pakistan campaign completed before actual, permitted, calibrated field measurements exist.

## Recommended sequence

1. Complete the reviewer data-handling notice and private archive governance details before inviting identifiable terrain or ATFA reviewers.
2. Then send the exact-version blind review packets to appropriately qualified reviewers; preserve every decision and disagreement without auto-labeling.
3. In parallel, request source-author clarification for Grand Canyon and resolve CTX–MOLA and lunar uncertainty questions.
4. Complete a matched small synthetic exact/MILP/local-QAOA comparison, without presenting it as a planetary or field result.
5. Select one low-complexity, permission-feasible Pakistan process experiment and preregister it.
6. Implement only the analysis needed for that experiment and publish the result with its limitations.

## Independent-review release gate — 10 December 2026

The blind terrain review packet (96 cases) and ATFA site × experiment packet (41 cases) are prepared as review instruments. They do **not** imply that reviewers have been invited or that any independent decisions have been received.

A reproducible readiness gate now audits the unfinished reviewer data-handling notice, packet counts, review-return count, independent binary-label count and project field-observation count. Its current status is `blocked_pending_owner_notice_completion`: five owner-controlled notice fields remain unresolved (custodian, private contact route, retention/deletion trigger, authorised access roles and compensation arrangement). The gate therefore says external invitations are not yet allowed. It also records zero external ATFA decisions, zero independent labels and zero project-specific field observations; ROC-AUC/accuracy and project field-validation claims remain prohibited.

Run:
```bash
python scripts/audit_independent_review_release_gate.py
python scripts/audit_independent_review_release_gate.py --check
```

This is a process-readiness check, not an ethics approval or an independent scientific review. The owner must supply and verify the notice fields and any required institutional/ethics arrangements. The gate never sends invitations, edits reviewer packets, creates labels or changes the physical observation ledger.

A non-empty label/observation file does not unlock a metric or validation claim: the release audit requires the existing per-target spatial-group holdout (five held-out groups, at least two supporting each class) and an independently reviewed measurement bundle with an `accepted_with_scope` reviewer decision and GNSS/instrument/raw-file provenance. See [Independent Review Release Gate](INDEPENDENT_REVIEW_RELEASE_GATE.md).
