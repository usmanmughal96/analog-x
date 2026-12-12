# Quantum Mission Design Lab — 12 December 2026 research results

## Scope and status

This note records the reproducible outputs available on 12 December 2026. It distinguishes the new bounded 4/6/8 candidate-count pilot from the separate higher-budget four-candidate convergence study and the broader classical MILP stress benchmark. They use different compute budgets and must not be pooled as one experiment.

The scaling run is GitHub Actions workflow [49008698184](https://github.com/usmanmughal96/analog-x/actions/runs/49008698184). At the time of this snapshot, the independent 4- and 6-candidate reports were uploaded successfully. The 8-candidate job was still in its QAOA optimisation step and had **not** uploaded an artifact. The machine-readable [partial snapshot](../data/quantum/qaoa_bounded_scaling_pilot_2026-12-12.json) preserves that as pending rather than inferring an outcome.

## Bounded candidate-count pilot

The new scaling workflow was changed to a uniform, deliberately small compute budget after the previous 8-iteration / 256-shot 8-candidate job exceeded the 45-minute Actions limit. All candidate sizes now use:

- Synthetic problem seed: 20261210.
- Candidate counts: 4, 6 and 8; exactly two selected sites per problem.
- QAOA seeds: 7 and 42; one QAOA layer.
- 64 shots per seed and COBYLA maximum two iterations.
- Exact feasible-subset enumeration, hard-constrained SciPy/HiGHS MILP and local Qiskit statevector QAOA all use the same finite input and objective for each size.
- QAOA uses local statevector primitives only; no noise model or IBM QPU.

| Candidate count | QUBO variables | Exact feasible combinations checked | MILP | QAOA exact recoveries | QAOA feasible runs |
|---:|---:|---:|---|---:|---:|
| 4 | 8 | 6 | Proven optimal; exact match | 0 / 2 | 2 / 2 |
| 6 | 10 | 15 | Proven optimal; exact match | 0 / 2 | 1 / 2 |
| 8 | 12 expected by formulation | Not reported yet | Not reported yet | Not reported yet | Not reported yet |

The 4-candidate exact optimum is `-11.3160`; MILP proves and matches it. The QAOA best feasible result is still 0.2455 objective units above exact, with feasible-shot fractions of 1.5625% and 3.125% for seeds 7 and 42.

The 6-candidate exact optimum is `-9.5065`; MILP proves and matches it. QAOA recovered the optimum in neither seed. Seed 7 produced no feasible shot; seed 42 produced one feasible shot out of 64 and its best feasible objective remained 2.5165 units above exact.

**Interpretation:** the uniformly bounded pilot confirms the exact/MILP cross-check at 4 and 6 candidates, but it is too small a QAOA compute budget to demonstrate reliable optimum recovery. These are negative/limited local-simulation results, not evidence of quantum advantage. The 8-candidate result remains pending until its own artifact is uploaded.

## Separate higher-budget four-candidate convergence study

A separate completed study used one fixed four-candidate, eight-variable synthetic problem, the same two seeds (7, 42), one QAOA layer and 512 shots, varying only the COBYLA evaluation budget.

| COBYLA budget | Exact recoveries | Mean feasible-shot fraction | Best feasible gap from exact |
|---:|---:|---:|---:|
| 4 evaluations | 0 / 2 | 2.73% | 0.2455 |
| 20 evaluations | 1 / 2 | 3.81% | 0 |
| 60 evaluations | 1 / 2 | 3.81% | 0 |

At 20 evaluations, one seed recovered the exact finite-input optimum and the other retained a 0.2455 gap. The 60-evaluation run produced the same observed outcomes as the 20-evaluation run; no additional improvement was observed. This is a two-seed study of one fixed problem, not a general QAOA convergence guarantee.

## Classical MILP scaling boundary

The classical stress benchmark is a distinct run with a 10-second time limit per candidate pool.

| Candidate count | MILP status | Exact cross-check | Relative MIP gap | Interpretation |
|---:|---|---|---:|---|
| 4 | Optimal | Passed | 0% | Proven optimum |
| 12 | Optimal | Passed | 0% | Proven optimum |
| 24 | Optimal | Passed | 0% | Proven optimum |
| 40 | Time limit reached | Exact enumeration not run | 107.1% | Feasible incumbent only; no proof of optimality |

The 40-candidate result must not be labelled solved optimally. A feasible incumbent and a large relative gap are not a certificate of the optimum.



## Completed Qiskit sensitivity workflow — 12 December 2026

The broader [Qiskit local experiment workflow](https://github.com/usmanmughal96/analog-x/actions/runs/49008697466) completed successfully, preserving seven experiment artefacts and reproducing the deterministic JSON outputs. All work remained on local Qiskit statevector primitives; the workflow imported the IBM client-side APIs and built a pilot circuit, but **no IBM QPU job was submitted** and no device noise was modelled.

| Experiment | Completed result | Interpretation |
|---|---|---|
| Matched exact / MILP / local-QAOA four-candidate pilot | Exact enumeration and MILP agree; 0/2 QAOA seeds recover the exact optimum; mean feasible-shot fraction 2.34%; best feasible gap 0.2455 | Low feasible sampling and two-seed pilot do not show QAOA beating the classical reference |
| Optimizer-budget convergence | At 4 evaluations: 0/2 exact; at 20 and 60: 1/2 exact, 3.81% mean feasible shots; 60 adds no improvement over 20 | More evaluations improved this single toy input; plateau after 20 |
| Fixed vs random initialization, 12 paired seeds | Fixed starts: 12/12 exact recoveries, 2.23% mean feasible-shot fraction. Seeded-random: 9/12 exact recoveries, 2.67% mean feasible-shot fraction | Random starts sampled feasible shots slightly more often, but three runs retained a nonzero best-feasible gap; one synthetic problem only |
| Seeded-random initialization sensitivity, four seeds | 4/4 starts recovered the finite-input exact portfolio; mean feasible-shot fraction 5.04% (range 1.00–11.08%) | Positive result on one small synthetic problem, not a reliability guarantee |
| Penalty sensitivity, one seed and three penalty weights | Weights 25/100/1000 gave 6.58%/6.25%/5.50% feasible-shot fractions; all produced the same exact best-feasible portfolio | Lower penalties increased feasible sampling in this single setting; not a universal penalty recommendation |
| Local fixed-start statevector reference | 7-qubit / 1,200-shot run: 66 feasible shots (5.50%); best feasible sample matches finite-input exact | The exact site pair covered 6 of 9 declared required objective tags; cryosphere, debris-cover and remote-sensing-validation tags remained uncovered |
| Classical MILP stress test | 4, 12 and 24 candidates proven optimal; 40 candidates hit the 10-second limit with a feasible incumbent and relative gap 1.0706 | 40-candidate result is not proven optimal; a feasible incumbent is not a proof |

All exact recoveries above refer only to the supplied four-site synthetic QUBO and its analyst-defined coefficients. The twelve seeds are initialization trials on one problem, not twelve independent problems. The local statevector baseline's selected pair—Hamun-i-Mashkel and Koh-i-Sultan—is only the finite-input objective optimum; it is not a field-campaign recommendation, validated planetary analog or approved field plan.

The consolidated [machine-readable Qiskit suite summary](../data/quantum/qiskit_sensitivity_suite_2026-12-12.json) records the completed metrics and artefact provenance. The 4/6/8 bounded scaling matrix remains separate: 4 and 6 candidate reports are complete; the 8-candidate job had not yet uploaded a report at the time of this snapshot. Do not merge the two experiment budgets or infer the missing 8-candidate result.

## Reproducibility artefacts

The source workflow uploads a separate artifact per candidate count. The 4- and 6-candidate artefacts are currently preserved in [workflow 49008698184](https://github.com/usmanmughal96/analog-x/actions/runs/49008698184). The completed matched comparison, separate convergence and classical MILP reports are also retained as workflow artefacts:

- QAOA/MILP matched experiment: artifact `16631766176`.
- Four-candidate optimiser-budget convergence: artifact `16630689784`.
- Classical MILP scaling benchmark: artifact `16631297305`.
- Bounded scaling pilot reports: artifacts `16631034407` (4 candidates) and `16631488228` (6 candidates).

The broader Qiskit workflow `49008697466` was still running its 12-seed paired initialization study at this snapshot. Its completed matched and convergence outputs are not the same as the pending 12-seed/penalty/multi-start steps. The separate QPU submission step remains opt-in and no hardware job is claimed.

## Scientific and engineering limits

- All campaign candidate pools are synthetic or illustrative. The Pakistan research-area priorities and abstract costs are not measured travel, permit, sample, crew, safety or logistics inputs.
- Exact enumeration and MILP prove only the supplied finite model and declared objective coefficients.
- The 4/6 pilot is a feasibility/scaling diagnostic with a two-iteration/two-seed budget; it is not an optimizer-quality or mission-planning recommendation.
- The higher-budget convergence result is one synthetic four-candidate problem with two seeds.
- No real QPU, hardware noise, calibration, hardware queue or hardware execution was used.
- No quantum speedup, advantage, flight use, field-campaign authorization or planetary analog validity follows from these studies.

**Current conclusion:** exact enumeration and classical MILP remain the trusted finite-input references. The low-budget local QAOA pilot is not reliably finding their optima at 4 or 6 candidates; the 8-candidate result is pending. This is the research result, not a product victory claim.
