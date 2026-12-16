# ANALOG-X Quantum Mission Design Lab

**Release status:** QUBO and exact classical baseline implemented; local ideal-statevector QAOA runner implemented; IBM Qiskit hardware execution not yet performed.  
**Research question:** can hybrid quantum-classical optimisation help select a diverse, constraint-respecting set of Earth field sites for a defined planetary experiment campaign?

## Why this is a suitable quantum-computing experiment

The global GLO-90 scan is a raster-processing problem and should remain on classical geospatial infrastructure. The plausible quantum research use is a different problem: discrete choices across sites, objectives, equipment, schedule and campaign constraints.

Selecting a portfolio of sites is combinatorial. The first experiment expresses a small site portfolio as a Quadratic Unconstrained Binary Optimisation (QUBO) model and maps it to a diagonal Z Hamiltonian that can be supplied to Qiskit QAOA. IBM's QAOA tutorial documents the QUBO-to-Hamiltonian mapping, QAOAAnsatz and Runtime primitives: https://qiskit.qotlabs.org/docs/tutorials/quantum-approximate-optimization-algorithm. This repository currently targets Qiskit SDK 2.6.2.x and IBM Quantum Runtime 0.52.x. Runtime 0.52 moved the top-level `Estimator` and `Sampler` imports to the current client-side implementations; the older server-side V2 primitives were deprecated in Runtime 0.50. See the [Runtime migration guide](https://quantum.cloud.ibm.com/docs/en/guides/migrate-to-client-side-primitives) and [release notes](https://quantum.cloud.ibm.com/docs/en/api/qiskit-ibm-runtime/release-notes).

## First problem: select a field-site portfolio

Input variables for each candidate site:

- A declared planning-priority assumption.
- Candidate experiment/objective tags.
- An environment-family tag used to penalise redundant site selection.
- An abstract campaign-cost unit.
- A candidate status and evidence state.

The example contains four existing ANALOG-X candidate research areas: Chagai small playas, Hamun-i-Mashkel, Koh-i-Sultan and Hispar Glacier. Their tags are carried from the candidate research records, but the priority values and cost units in this quantum example are illustrative scenario assumptions. They are not measured analog suitability, money, travel distance, site access or field approval.

The model rewards objective coverage and complementary environments, penalises duplicated objective coverage, enforces a selected-site count with a quadratic penalty, and enforces a budget using binary slack variables. A sampled solution is only accepted if its decoded site set meets the original cardinality and budget constraints.

## Current implementation

- quantum/field_campaign_qubo.py builds the QUBO using only the Python standard library.
- The model includes an exact feasible-subset enumeration baseline for the finite input.
- The same QUBO is converted to Pauli Z and ZZ terms using x_i = (1 - Z_i) / 2.
- quantum/qaoa_runner.py is an optional Qiskit SDK 2.6+ / IBM Quantum Compute Service runner via the `qiskit-ibm-runtime` client (pinned to 0.52.x) using the current client-side Estimator and Sampler primitives in job mode.
- The runner compares QAOA samples against the exact classical baseline and verifies both selected-site cardinality and the exact encoded budget-slack equality before marking a sample feasible. The optional dependency floor is pinned to Qiskit 2.6.2+ and Runtime 0.52.0+, where the top-level `Estimator` and `Sampler` imports resolve to the current client-side implementations.
- tests/test_field_campaign_qubo.py checks exact constraints and verifies that the QUBO energy equals its Pauli-Z computational-basis energy for every bitstring in the small test instance.

## Hard-constrained classical MILP benchmark

A separate conventional baseline now formulates the same unpenalized portfolio objective as a mixed-integer linear program (MILP):

- Binary variables select sites.
- One binary auxiliary variable represents each nonzero pairwise site interaction.
- Three linear inequalities enforce each pair product exactly.
- Selected-site count and abstract cost budget are hard constraints, not large QUBO penalty coefficients.
- The objective coefficients are shared with the QUBO builder. For any feasible portfolio, the hard-constrained MILP objective must equal the QUBO energy after exact budget-slack decoding; the code checks this identity.

Run the reproducible benchmark from the repository root:

    python quantum/classical_milp_baseline.py --sizes 4 12 24 40 --seed 20261209 --time-limit-seconds 10 --exact-max-sites 24 --output /tmp/analogx_classical_milp_benchmark.json

Run its regression tests:

    python -m unittest tests.test_quantum_milp_baseline -v

The four-candidate reference case is the existing Pakistan research-area example, but its priorities and costs remain illustrative. The 12-, 24- and 40-candidate cases are deterministic synthetic stress inputs; their IDs, priorities, environment families, objective tags and abstract costs are not real locations or field logistics. Exact enumeration cross-checks the MILP result through 24 candidates. The 40-candidate case is given a ten-second MILP time limit and reports its incumbent, optimality status and relative MIP gap; a feasible incumbent at the time limit is not a proven optimum. GitHub Actions preserves the JSON output as a 30-day artifact.

### First reproducible benchmark snapshot — 9 December 2026

The first CI run completed the hard-constrained MILP benchmark using SciPy 1.18.1 / HiGHS. The original four-candidate illustration, plus deterministic synthetic cases at 12 and 24 candidates, all reached an optimal solver status and matched exact feasible-subset enumeration. The 40-candidate synthetic case returned a feasible three-site incumbent after the ten-second limit, but did not prove optimality; the reported relative MIP gap was **1.071**. The full result, including solver time, binary-variable counts, exact-combination counts and selected synthetic IDs, is preserved in [the machine-readable snapshot](../data/quantum/classical_milp_benchmark_2026-12-09.json) and [the source workflow run](https://github.com/usmanmughal96/analog-x/actions/runs/48232963980).

These are not QAOA comparisons. The existing QAOA experiment is still only the four-site illustrative case, and the larger candidate sets are synthetic optimisation stress inputs—not Pakistani field sites, measured costs or analog evidence.

This is a stronger conventional baseline for future matched optimisation experiments, not a QAOA-versus-MILP result: the current QAOA statevector experiments still use only the original four-site input. No QAOA run is performed by the MILP benchmark, no IBM hardware is accessed, and no quantum advantage is claimed.

## Matched exact / MILP / local-QAOA experiment

`quantum/matched_qaoa_milp_benchmark.py` runs one frozen deterministic synthetic 4-candidate pilot portfolio through three methods using the same site records, unpenalized objective, selected-site count and abstract budget:

1. Exact feasible-subset enumeration, as the finite-input reference.
2. SciPy/HiGHS MILP, with hard cardinality and budget constraints.
3. Local Qiskit statevector QAOA, using a QUBO encoding of that same objective and strict post-sampling checks against the original site-count and budget constraints.

The two seeded QAOA starts are 7 and 42. The four-candidate pilot is intentionally close to the previously validated seven-qubit statevector footprint. Expand to 6–12 candidates only after the matched comparison passes and measured runtime is practical. The QAOA report retains qubit count, shots, feasible-shot fraction, optimizer evaluations, best feasible portfolio and energy gap from exact. The MILP report retains status, MIP gap, node count and the feasible-QUBO-energy cross-check. Wall-clock times are intentionally omitted from the byte-reproducible JSON because they depend on the CI runner and shared environment.

Run the pilot from the repository root:

    python quantum/matched_qaoa_milp_benchmark.py --candidate-count 4 --problem-seed 20261210 --qaoa-seeds 7 42 --reps 1 --shots 64 --maxiter 4 --milp-time-limit-seconds 10 --output /tmp/analogx_matched_qaoa_milp.json

### First matched result snapshot — 9 December 2026

The CI comparison used eight QUBO binary variables (four site variables plus four budget-slack bits), two candidate selections, budget 15 and six possible combinations. Exact enumeration and the hard-constrained MILP both selected `synthetic_site_001` plus `synthetic_site_004`, at cost 9, with QUBO energy **−11.316**. The MILP proved optimality (zero reported MIP gap) and its decoded feasible-QUBO energy matched the exact result.

The local QAOA run used two seeded starts (7 and 42), one repetition, 64 shots per seed and a deliberately short four-evaluation optimizer cap. Both seeds produced feasible samples, but only **1/64** and **2/64** shots were feasible (2.34% mean). Neither seed recovered the exact optimum: best feasible energy gaps were **0.2455** and **1.6840**. Both optimizer runs reported `optimizer_success=false`, so this is a bounded feasibility/consistency pilot, not a tuned QAOA optimization result. The full results are preserved in [matched_qaoa_milp_2026-12-09.json](../data/quantum/matched_qaoa_milp_2026-12-09.json) and [the source workflow run](https://github.com/usmanmughal96/analog-x/actions/runs/48236381369).

The two process runs under `PYTHONHASHSEED=17` and `991` produced byte-identical JSON. No IBM QPU was used, no device noise was modelled, and no quantum advantage or speedup is claimed. All candidate records and coefficients are synthetic algorithm-test inputs, not real sites, costs, field observations or analog evidence.

### First convergence result — 9 December 2026

The same eight-qubit synthetic QUBO was run with seeds 7 and 42, 512 shots per run and COBYLA evaluation caps of 4, 20 and 60. Exact enumeration and the MILP again agreed on the finite-input optimum: synthetic_site_001 plus synthetic_site_004, cost 9, energy **−11.316**.

| COBYLA max evaluations | Optimizer success | Mean feasible shots | Best feasible gap from exact | Exact optimum recovered |
|---:|---:|---:|---:|---:|
| 4 | 0/2 | 2.73% | 0.2455 | 0/2 |
| 20 | 2/2 | 3.81% | 0.0000 | 1/2 |
| 60 | 2/2 | 3.81% | 0.0000 | 1/2 |

Seed 7 improved from a feasible but suboptimal sample (gap 0.2455) at four evaluations to the exact optimum at 20 evaluations. Seed 42 remained at the same feasible but suboptimal sample (gap 0.2455) at all three budgets. Its feasible-shot rate stayed at 4.10%; seed 7's rate increased from 1.37% to 3.52%. Overall mean feasibility improved by **1.074 percentage points**, from 2.734% to 3.809%.

The 60-evaluation cap produced no change relative to 20 because COBYLA stopped successfully after 18 or 19 objective evaluations when its trust-region radius reached its lower bound. At the four-evaluation cap both seeds stopped because the maximum function-evaluation count had been reached. The optimizer-success flag is a local optimizer stopping condition, not proof of global QAOA convergence.

Expected-QUBO-energy reduction also increased between budgets, but that expectation includes the QUBO penalty contribution from infeasible states. It is not interchangeable with feasible-portfolio quality; seed 42's expected energy slightly worsened at budget 4 even though it produced some feasible samples. Read the expected-energy trace and feasible-shot results separately.

The full summary is committed in [qaoa_convergence_study_2026-12-09.json](../data/quantum/qaoa_convergence_study_2026-12-09.json); the complete per-evaluation objective traces are retained in the [30-day CI artifact](https://github.com/usmanmughal96/analog-x/actions/runs/48239215241). Two hash-seed runs (17 and 991) produced byte-identical JSON.

This is still one four-candidate synthetic input and only two seeds. It is a useful controlled pilot, not general QAOA performance evidence, field optimisation or a hardware result. No IBM QPU, device noise model, speedup or quantum advantage is involved.

Run its tests:

    python -m unittest tests.test_matched_qaoa_milp_benchmark -v

The workflow runs the same experiment twice under different Python hash seeds and byte-compares the output before preserving a 30-day artifact. Any QAOA bitstring is independently checked for exact cardinality and budget-slack equality; infeasible samples are excluded. This is a small synthetic optimisation-method comparison, not a physical site-ranking or field-planning result. It does not use IBM hardware, model device noise, measure quantum speedup or establish quantum advantage. The result should be read as an initial controlled comparison only; one synthetic candidate set and two QAOA starts are not broad algorithm benchmarking.

## Benchmark protocol before any quantum claim

For every instance, record:

1. Candidate count and QUBO variable/qubit count.
2. Classical exact enumeration for small instances; hard-constrained MILP (SciPy/HiGHS) for larger instances, recording incumbent, relative MIP gap, node count and time-limit status.
3. Best feasible objective value and feasibility rate from QAOA samples.
4. Runtime separated into compilation, queue, execution and classical optimisation time.
5. Circuit depth, two-qubit gate count, shots, backend name and calibration date.
6. Sampling variability across multiple seeds and repetitions.
7. Energy gaps and solution gaps relative to the classical baseline.
8. The effect of problem size, penalty scaling and constraint encoding.

A single successful QAOA run is not evidence of quantum advantage. Current quantum hardware is noisy and practical performance benefits over classical optimisation remain an active research question. Do not claim quantum speedup unless a controlled, fair benchmark demonstrates it.

## Run the classical formulation

From the repository root:

    python quantum/field_campaign_qubo.py --input quantum/examples/pakistan_field_campaign.json --output quantum/field_campaign_qubo_report.json

This requires only the Python standard library.

## Local Qiskit statevector experiment (no account or hardware)

Use Qiskit's reference primitives to run an ideal, local statevector QAOA experiment:

    python quantum/local_qaoa_runner.py --input quantum/examples/pakistan_field_campaign.json --output quantum/local_qaoa_result.json --reps 1 --shots 2000 --maxiter 80 --seed 7

The script uses `StatevectorEstimator` for exact expectation-value evaluation and `StatevectorSampler` for finite-shot output sampling. It compares the best feasible sampled portfolio with the exact classical baseline, validates the encoded site-count and budget constraints, and records the energy gap and feasible-shot fraction.

This is an ideal, noiseless statevector simulation, not a model of IBM hardware noise, device calibration, queue time or hardware performance. A successful local run is not evidence of quantum advantage. See IBM's [exact Qiskit SDK primitive simulation guide](https://quantum.cloud.ibm.com/docs/en/qiskit/simulate-with-qiskit-sdk-primitives) and [primitive implementation overview](https://qiskit.qotlabs.org/docs/guides/primitives).

## Local QAOA penalty-sensitivity experiment

The local sensitivity runner compares the same candidate-site QUBO at penalty weights 25, 100 and 1,000:

    python quantum/local_qaoa_penalty_sensitivity.py --input quantum/examples/pakistan_field_campaign.json --output quantum/local_qaoa_penalty_sensitivity.json --penalties 25 100 1000 --reps 1 --shots 1200 --maxiter 45 --seed 7

Only the cardinality and budget penalty coefficients change; the site set, objective tags, planning priorities, abstract cost units, initial parameters, seed, reps and shots are held fixed. The script checks that the exact feasible portfolio and its energy do not change under penalty-only adjustments, then compares local QAOA feasible-shot fraction and sampled feasible energy gaps.

This is a small-instance encoding diagnostic. It can reveal a trade-off between constraint penalty strength and the probability of sampling feasible bitstrings; it cannot establish universal parameter settings or quantum advantage. The initial four-site input remains illustrative, not a validated or authorized field campaign.

The 9 December CI rerun of this experiment used one fixed seed, 1,200 shots per setting and a 45-evaluation COBYLA cap. Penalties 25, 100 and 1,000 produced feasible-shot rates of **6.58%**, **6.25%** and **5.50%**; all three returned the same exact finite-input portfolio with zero best-feasible gap. The lowest penalty had the highest feasible-shot rate only in this one setting. The accompanying four-seed random-angle diagnostic recovered the exact finite-input portfolio in 4/4 runs, with a mean feasible-shot rate of **5.04%** (range 1.00%–11.08%). See the [9 December local sensitivity summary](../data/quantum/local_qaoa_sensitivity_2026-12-09.json) and its [30-day CI artifacts](https://github.com/usmanmughal96/analog-x/actions/runs/48248516411). The [7 December robustness snapshot](../data/quantum/qaoa_robustness_sweep_2026-12-07.json) predates the canonical sorted-tag/math.fsum QUBO objective assembly now shared with the MILP baseline; its outputs are retained as a separate historical implementation snapshot, not pooled with this rerun.

## Optional IBM Quantum hardware execution

Local Qiskit development and statevector experiments do not require an IBM account, API key or cloud service. Install the optional dependencies in an isolated environment:

    pip install -r quantum/requirements.txt

For a real QPU experiment, IBM's current service name is **IBM Quantum Compute Service** (the former Qiskit Runtime service; the Python integration package and `QiskitRuntimeService` client retain their existing names). IBM's current setup path requires an IBM Cloud account, an active IBM Quantum Compute instance, and an API key. The instance is identified by a CRN. See IBM's [account setup](https://quantum.cloud.ibm.com/docs/en/ibm-quantum-platform/cloud-setup), [credential initialization](https://quantum.cloud.ibm.com/docs/en/ibm-quantum-compute/initialize-account), and [first hardware circuit guide](https://qiskit.qotlabs.org/docs/guides/hello-world).

Configure credentials outside the repository. The runner accepts:

- `IBM_QUANTUM_TOKEN`: API key created in IBM Quantum Platform.
- `IBM_QUANTUM_INSTANCE`: instance CRN. Recommended for explicit account/instance selection; omit only when a default instance is configured in the saved account.

Never commit API keys, saved account files, or private credentials. For hosted workflows, store them as repository or environment secrets and expose them only to a manually approved job. Do not paste them into issues, pull requests, source files or chat.

A real hardware job requires an explicit opt-in flag so the ordinary script invocation cannot unexpectedly submit a remote job:

    export IBM_QUANTUM_TOKEN="<store outside the repository>"
    export IBM_QUANTUM_INSTANCE="<IBM Cloud instance CRN>"
    python quantum/qaoa_runner.py --input quantum/examples/pakistan_field_campaign.json --reps 1 --shots 1000 --maxiter 60 --submit-hardware-job

Use a specific `--backend` only after checking the account's available, operational QPUs, qubit count, usage limits and expected queue. The report records the backend, calibration date when exposed by the provider, transpiled circuit depth and two-qubit gate count, remote job identifiers, shots, feasibility rate, sampled energy gap and wall times. Optimizer wall time includes remote estimator wait; it is not pure device execution time.

**Hardware status:** no IBM QPU job has been submitted by this project so far. The hardware path is implemented but remains unverified against a live IBM account until credentials and an eligible instance/backend are configured. Local statevector results must never be presented as QPU measurements or quantum advantage.


## Reproduced local CI benchmark snapshot — 7 December 2026

The optional Qiskit CI workflow completed a local ideal-statevector run on the illustrative four-site input. The full machine-readable summary, including the source workflow run and experiment settings, is committed at [`data/quantum/local_qaoa_ci_benchmark_2026-12-07.json`](../data/quantum/local_qaoa_ci_benchmark_2026-12-07.json).

| Diagnostic | Reproduced result |
|---|---:|
| QUBO variables / simulated qubits | 7 |
| QAOA reps / shots | 1 / 1,200 |
| Feasible sampled shots | 66 / 1,200 (5.5%) |
| Best feasible sample energy gap from exact baseline | 0.0 |
| Exact feasible combinations checked | 5 of 6 |
| Penalty 25 feasible-shot fraction | 4.00% |
| Penalty 100 feasible-shot fraction | 3.58% |
| Penalty 1,000 feasible-shot fraction | 5.50% |

The best feasible sample matched the exact finite-input baseline: Hamun-i-Mashkel plus Koh-i-Sultan, with two selected sites and seven abstract cost units. This pair is a consequence of the current analyst-set tags, weights and abstract cost units; it is **not** an analog suitability ranking, field expedition recommendation or access approval. The sampled feasible fraction also matters: 94.5% of the primary run's shots were infeasible and must be rejected by the explicit constraint checks. The current 9 December run is preserved separately from the 7 December snapshot because the QUBO objective builder was subsequently changed to canonical sorted-tag/math.fsum assembly.

The penalty sweep changed only the cardinality and budget penalty coefficients. In this single seed and small ideal-statevector experiment, 1,000 yielded the highest feasible-shot fraction among the three tested values. It does not establish a universal optimum penalty or algorithmic advantage. Qiskit ran locally; no IBM QPU was used, no device noise was modelled, and no quantum speedup is claimed.

Source run: [GitHub Actions Qiskit smoke and local benchmark](https://github.com/usmanmughal96/analog-x/actions/runs/47865874122).

## Hash-seed-stable robustness experiment (7 December 2026)

To address QAOA parameter-order variability across Python processes, the runner sorts Qiskit parameters by stable name, pins Qiskit/NumPy/SciPy versions, and executes each experiment twice under different Python hash seeds. Baseline, penalty and four-seed reports were compared byte-for-byte; all three checks passed. The observed parameter order is β[0], γ[0].

### Baseline

The fixed-initialisation seven-qubit, one-repetition run used 1,200 shots. It produced 66 feasible shots (5.50%) and a best feasible sample matching the exact classical finite-input optimum, Hamun-i-Mashkel plus Koh-i-Sultan. This optimum covers only the supplied four-site synthetic QUBO and its analyst-set objectives.

### Four-seed sensitivity

| Seed | Feasible shots / 1,200 | Feasible rate | Objective evaluations | Best feasible energy gap |
|---:|---:|---:|---:|---:|
| 7 | 49 | 4.08% | 24 | 0.575 |
| 19 | 52 | 4.33% | 25 | 0.000 |
| 42 | 103 | 8.58% | 18 | 0.000 |
| 101 | 37 | 3.08% | 20 | 0.000 |
| **Total / mean** | **241 / 4,800** | **5.02%** | — | **Exact in 3/4 runs** |

Seed 7 returned the feasible but suboptimal Chagai small playas plus Hispar Glacier portfolio; the other three seeds recovered the exact Hamun-i-Mashkel plus Koh-i-Sultan finite-input optimum. About 94.98% of all sampled shots were infeasible. This is an important limitation, not a hidden result.

### Penalty sensitivity

| Penalty weight | Feasible shots / 1,200 | Feasible rate | Best feasible energy gap |
|---:|---:|---:|---:|
| 25 | 48 | 4.00% | 0.000 |
| 100 | 43 | 3.58% | 0.000 |
| 1,000 | 66 | 5.50% | 0.000 |

The fixed-initialisation penalty sweep changes only the cardinality/budget penalty coefficient on the same finite input. Its highest feasible sampling rate at penalty 1,000 is an outcome of this one toy instance, not a universal parameter recommendation.

Full machine-readable output: [qaoa_robustness_sweep_2026-12-07.json](../data/quantum/qaoa_robustness_sweep_2026-12-07.json). Source run: [GitHub Actions 47876141797](https://github.com/usmanmughal96/analog-x/actions/runs/47876141797).

All runs use ideal local StatevectorEstimator/StatevectorSampler simulation. No IBM QPU, device noise or remote job is involved. No quantum advantage, field logistics, campaign suitability or planetary mission claim is supported.


## Optimiser-budget convergence study

The first matched pilot exposed a low feasible-shot rate at the four-evaluation COBYLA cap. The next controlled step keeps the same deterministic four-candidate synthetic input, exact enumeration reference, hard-constrained MILP reference, QAOA depth and seeded initial angles, while increasing only the COBYLA maximum-evaluation budget.

Default study: seeds 7 and 42; budgets 4, 20 and 60; one QAOA repetition; 512 shots per run. Each seed uses the same seeded-random initial angles at each budget. The report retains the full expected-QUBO-energy trace, optimizer status/message, iteration and evaluation counts, feasible-shot fraction, best feasible portfolio, and best-feasible energy gap from exact. It also computes paired per-seed gap improvement against the first (four-evaluation) budget. Expected energy and feasible-sample quality are deliberately reported separately: lower expected QUBO energy does not necessarily mean better feasible portfolios.

Run from the repository root:

    python quantum/qaoa_convergence_study.py --problem-seed 20261210 --qaoa-seeds 7 42 --budgets 4 20 60 --reps 1 --shots 512 --output /tmp/analogx_qaoa_convergence.json

Run tests:

    python -m unittest tests.test_qaoa_convergence_study -v

GitHub Actions runs this study twice under different Python hash seeds, requires byte-identical JSON, and stores the report as a 30-day artifact. The six-run study is still one synthetic, ideal-statevector pilot with two starts; COBYLA reaching its evaluation cap is not convergence, and the results do not establish noisy-hardware performance, speedup or quantum advantage.

## Paired fixed-versus-random initialisation study

The first paired comparison has completed on one frozen four-candidate synthetic QUBO. Four seeds (7, 19, 42 and 101) were each run under fixed and seeded-random initial angles, holding QAOA depth, COBYLA budget (20 evaluations), 512 shots, objective, site count and abstract budget constant. Exact enumeration checked all six feasible two-site subsets; the hard-constrained MILP proved optimal and matched the exact energy before QAOA ran.

| Measure | Fixed initial angles | Seeded-random initial angles |
|---|---:|---:|
| Runs with at least one feasible sample | 4 / 4 | 4 / 4 |
| Mean feasible-shot fraction | 2.34% | 3.08% |
| Runs recovering exact finite-input optimum | **4 / 4** | **1 / 4** |
| Mean best-feasible gap from exact | 0.0000 | 0.54375 |

The random mode sampled feasible outputs more often on average, but its best feasible result was exact in only one of four seeds; the fixed mode reached the exact finite-input solution in every seed. This is a mixed, low-power result from one synthetic instance, not evidence of general optimizer superiority. Expected objective-energy changes remain distinct from sampled feasible portfolio quality. The [machine-readable summary](../data/quantum/qaoa_initialization_seed_study_2026-12-09.json) and [original CI run/artifact](https://github.com/usmanmughal96/analog-x/actions/runs/48241178873) preserve the result.

The completed follow-up expands the comparison to 12 paired seeds (5, 7, 13, 19, 23, 37, 42, 59, 73, 89, 101 and 107) while keeping the synthetic input and all other settings frozen. Fixed initialization recovered the exact finite-input optimum in **12/12** runs; seeded-random initialization did so in **9/12**. Both modes returned at least one feasible sample in all 12 runs. Mean feasible-shot fractions were **2.23%** (fixed) and **2.67%** (seeded-random), while mean best-feasible energy gaps were **0.00000** and **0.18125** respectively. Random starts had a higher feasible-shot fraction in 7 paired seeds, tied in one and were lower in four; its three non-exact best-feasible outcomes were seeds 19, 42 and 101. These are descriptive results on one synthetic input, not 12 independent problem instances or evidence of universal initialization superiority. The [committed 12-seed summary](../data/quantum/qaoa_initialization_seed_study_12seed_2026-12-09.json) records all paired outcomes; the [corrected-head CI run and 30-day artifact](https://github.com/usmanmughal96/analog-x/actions/runs/48248516411) contain the full optimizer traces. The reports were byte-identical under Python hash seeds 17 and 991.

Run the four-seed reference pilot from the repository root:

    python quantum/qaoa_initialization_seed_study.py --problem-seed 20261210 --seeds 7 19 42 101 --reps 1 --shots 512 --maxiter 20 --output /tmp/analogx_qaoa_initialization.json

Run tests:

    python -m unittest tests.test_qaoa_initialization_seed_study -v

The 12-seed expansion remains a single synthetic input and ideal local-statevector exercise; no IBM QPU, device noise, physical field logistics, speedup or quantum-advantage claim is made.

## JEPA expected-information-gain bridge

ANALOG-X now has a separate research path for uncertainty-aware cross-modal / temporal Earth-observation JEPA. The recommended first use case is to learn representations from paired Sentinel-1 SAR and Sentinel-2 optical observations, estimate calibrated predictive uncertainty, and propose which follow-up observation is expected to reduce uncertainty about a declared Earth-side research target.

The bridge is implemented in [quantum/jepa_observation_bridge.py](../quantum/jepa_observation_bridge.py). It accepts only an approved prediction bundle with a completed pinned model run, SHA-256 weight and input-manifest provenance, exact coverage of every QUBO candidate, per-candidate EIG/uncertainty intervals and source IDs, passed spatial and temporal holdouts, passed calibration and OOD evaluation, independent review approval and data-rights approval.

The field-campaign QUBO accepts an optional expected-information-gain reward. Its weight defaults to zero, so the existing Pakistan example and benchmark outputs are unchanged. A valid prediction bundle produces a new enriched input with per-site EIG values and provenance. Exact enumeration and the hard-constrained MILP must be run on that identical enriched input before local QAOA is compared.

Example (only after the prediction bundle genuinely passes the contract):

    python quantum/jepa_observation_bridge.py --input quantum/examples/pakistan_field_campaign.json --predictions /path/to/validated_jepa_prediction_bundle.json --information-gain-weight 1.0 --output /tmp/pakistan_campaign_with_jepa_voi.json
    python quantum/field_campaign_qubo.py --input /tmp/pakistan_campaign_with_jepa_voi.json --output /tmp/pakistan_campaign_with_jepa_voi_qubo.json

**Current project status:** the existing four Sentinel-2 profiles are single-scene percentile summaries; there is no paired Sentinel-1/Sentinel-2 chip set, four-date per-site stack, JEPA checkpoint, trained model, calibrated EIG prediction or independent model approval. Therefore no JEPA values are currently supplied to QUBO and no quantum-JEPA / HQ-JEPA experiment has been run by ANALOG-X. The bridge is an executable gate, not evidence of model performance.

Do not conflate three separate ideas: the existing QAOA planner optimizes a discrete portfolio; HQ-JEPA proposes a quantum-fidelity regularizer during representation learning; Quantum-JEPA proposes a circuit Born prior for sampling latent futures. Each requires its own matched classical baseline. See the [JEPA Space-Observation Lab](../jepa-lab.html) and [full research audit](JEPA_SPACE_OBSERVATION_LAB.md).

## Limits and next work

- Replace illustrative site-planning weights with reviewed campaign requirements and defensible logistics inputs.
- Model travel routing, crew time, tool availability, sampling capacity and permitting as separately validated constraints.
- Compare QAOA with exact enumeration and hard-constrained MILP on the same finite objective and constraints before considering hardware; report any time-limited MILP incumbent with its relative gap rather than calling it optimal.
- Test QAOA on deliberately small instances first; use hardware only when access, budget and an experiment plan are approved.
- Do not feed the global candidate ranking into quantum optimisation as if it were validated ground truth.
- A site portfolio recommendation does not authorise travel or establish field access, analog transferability, safety or mission suitability.

## Controlled 4/6/8-candidate scaling study

The next size-sensitivity experiment holds the two-site cardinality, deterministic objective builder, one-layer QAOA depth, QAOA seeds (7 and 42), **64 shots per seed and a two-evaluation COBYLA cap** fixed while increasing only the size of each synthetic candidate pool (4, 6 and 8). This is an intentionally bounded feasibility/scaling pilot after the 8-candidate case exceeded the previous 45-minute job limit at the eight-iteration/256-shot budget. At each size, exact feasible-subset enumeration and a hard-constrained SciPy/HiGHS MILP are run against the exact same finite input before local QAOA. The workflow fails closed unless MILP proves optimality and matches the exact objective for every case. The shared small budget makes 4/6/8 runs comparable with one another; it is not an optimizer-convergence result and must not be compared for solution quality with the separate higher-budget four-candidate convergence study.

Run locally from the repository root:

```bash
python quantum/qaoa_scaling_study.py --candidate-counts 4 6 8 --problem-seed 20261210 --qaoa-seeds 7 42 --reps 1 --shots 64 --maxiter 2 --milp-time-limit-seconds 20 --output /tmp/analogx_qaoa_scaling.json
python -m unittest tests.test_qaoa_scaling_study -v
```

The dedicated [QAOA scaling workflow](../.github/workflows/qaoa-scaling-study.yml) runs independent 4-, 6- and 8-candidate matrix jobs with fail-fast disabled and preserves one 30-day artifact per size. The bounded 4-candidate PR smoke is run twice under different `PYTHONHASHSEED` values and byte-compared; the full scaling matrix is not duplicated. The machine-readable reports preserve candidate count, QUBO variable count, exact combinations checked, MILP status/gap/nodes, QAOA seed outcomes, feasible-shot fractions and best-feasible gaps. Wall-clock times are not included in the bounded pilot reports.

This is a synthetic algorithm-size diagnostic only. The candidate pools at different sizes are separately generated; comparisons are matched within each size, not cross-size physical-location matches. Exact optimality is only for each finite synthetic input. Ideal statevector QAOA is not hardware execution, and the study does not claim speedup or quantum advantage. No actual travel, sampling, permits, crew or field-logistics observations are encoded.


## Reproduced bounded pilot results — 12 December 2026

The first two per-size reports from the uniform bounded scaling matrix are now preserved in [the machine-readable partial status snapshot](../data/quantum/qaoa_bounded_scaling_pilot_2026-12-12.json) and [the consolidated research results note](QUANTUM_RESEARCH_RESULTS_2026-12-12.md).

| Candidate count | Exact / MILP | Local QAOA (2 seeds) | Result |
|---:|---|---|---|
| 4 | Six feasible subsets enumerated; MILP proves and matches exact energy (-11.3160) | 0/2 exact recoveries; both seeds return feasible samples; best gap 0.2455 | Classical reference passes; low-budget QAOA did not reach optimum |
| 6 | Fifteen feasible subsets enumerated; MILP proves and matches exact energy (-9.5065) | 0/2 exact recoveries; only one seed returns a feasible sample; best gap 2.5165 | Classical reference passes; local QAOA feasibility is inconsistent |
| 8 | Not yet reported | Not yet reported | Separate job remains in progress; no result should be inferred |

The 4-candidate higher-budget convergence study remains separate: at a 20-evaluation COBYLA budget one of two seeds found the exact toy optimum; the 60-evaluation setting produced the same observed outcomes and added no improvement. The 40-candidate classical MILP stress case reached its 10-second limit with a feasible incumbent and a relative gap of approximately 1.071; it did not prove optimality. These results are synthetic optimization-method diagnostics, not field-campaign recommendations or quantum advantage evidence.
