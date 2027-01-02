# ANALOG-X Best Use of Technology — Readiness Audit

**Audit date:** 30 December 2026  
**Repository baseline:** `main` at `0339130fde8dced3f790894a1a2dc83abf850a94`  
**Purpose:** distinguish working technology from prototypes and research plans, then define the shortest credible path to a compelling Best Use of Technology demonstration.

> **Bottom line:** ANALOG-X has a substantial, reproducible software and data-engineering foundation. Its strongest technology-award opportunity is not adding more AI/quantum labels; it is integrating the existing capabilities into one visible, repeatable mission-rehearsal workflow. The hosted LLM, JEPA and QPU paths must not be presented as live capabilities today.

NASA describes Best Use of Technology as the project that exemplifies the most innovative use of technology. The 2026 judging guide also evaluates impact, creativity, validity, relevance and presentation. Therefore, the technology must be both genuinely useful and easy to see working—not merely listed in an architecture diagram. Official references: [2026 Judging & Awards Guide](https://www.spaceappschallenge.org/resources/judging-awards-guide/) · [2026 Global Awards](https://www.spaceappschallenge.org/2026/awards/).

## 1. Technology maturity scorecard

Status definitions:

- **Operational:** executable code or a reproducible workflow exists and is testable in the current repository/release.
- **Prototype:** a working bounded experience exists, but it is not validated for operational or scientific use.
- **Source-only / deployment-gated:** implementation exists in source, but production deployment or live inference is not verified.
- **Research design / not implemented:** architecture, registry or contract exists; the model/system has not been run.
- **Planned / external dependency:** needs external data, reviewers, credentials, permissions or field activity before it can be demonstrated.

| Technology / module | Current maturity | Evidence and boundary |
|---|---|---|
| Deterministic Agent Bay / science triage | **Operational (offline)** | Rule-based evidence review over the published science pack; four deterministic specialist outputs cover terrain, climate/campaign, surface/process and evidence integrity. These are not four trained AI models. |
| Global terrain discovery and environmental screening | **Operational, with scientific limits** | Reproducible GLO-90 discovery, candidate screening and QA pipelines; outputs are research leads, not validated analogues or rover-safety decisions. |
| FastAPI science/data services | **Operational / CI-tested** | Versioned read-only science routes and data-manifest adapters; production smoke checks have been used. API availability does not make the underlying data independently validated. |
| GitHub Actions scientific automation | **Operational** | Automated data contracts, reproducibility checks, ingestion and regression workflows. This is a real strength: the project can show how results are rebuilt and tested. |
| Science Library retrieval | **Operational lexical retrieval; not semantic RAG** | Two committed BM25 indexes contain 171 + 221 = **392 passages across 20 source documents**. No embeddings/vector index or semantic reranker is established. The 15-case Space Intelligence evaluation file is a specification only; it has no model results. |
| Mission Director / hosted LLM tool calling | **Source-only / deployment-gated** | Worker source includes `@cf/openai/gpt-oss-20b`, allow-listed tools, bounded tool calls and run manifests. The agent registry says live deployment requires Cloudflare credentials and verification. Do not call this a live hosted AI agent until /health and /analyze are verified on the deployed Worker. |
| Deep specialist review | **Source implemented; hosted path gated** | Three role-specific prompts can run concurrently using the same hosted model, then be synthesized. They are not independent models or human experts. |
| NASA PDS / USGS ARD / NASA NTRS discovery | **Worker-source tools; deployment-gated** | Bounded metadata discovery and normalizers exist. They do not by themselves download, calibrate or validate planetary imagery, or perform full-text literature review. |
| Prithvi model capability advisor | **Operational deterministic catalogue lookup** | Matches task/input requirements to a model registry. No checkpoint download, tensor preparation, inference or fine-tuning is demonstrated. |
| JEPA Space-Observation Lab | **Research design only** | Readiness artifact explicitly blocks inference: no paired SAR/optical raw chips, no four-date stack manifest, no checkpoint, no training/inference, no holdout/calibration/OOD pass and zero independent labels. |
| JEPA → QUBO bridge | **Implemented fail-closed contract; inactive** | Accepts only fully provenance-tracked, calibrated, independently reviewed predictions. No valid prediction bundle exists; JEPA-derived QUBO rewards are disabled. |
| QAOA / quantum mission design | **Local research prototype** | Local Qiskit statevector QAOA is compared with exact enumeration and hard-constrained SciPy/HiGHS MILP on synthetic cases. Latest runtime diagnostic records six optimizer runs, 24 objective evaluations and **zero exact-optimum recoveries**. No QPU job, hardware noise model or quantum advantage is claimed. |
| CrewOps | **Offline tabletop prototype** | Two illustrative scenarios, editable task/time assumptions, role/tool lists, interruptions, task chronology and debrief export. Not astronaut training, flight software or a validated human-factors tool. |
| Analog Scouts | **Local annotation prototype** | Browser-local point/line annotation with provenance export; no upload by default. No volunteer dataset, consensus labels, expert adjudication or NASA partnership exists. |
| SPICE / Shackleton illumination | **Narrow scientific-computation pilot** | Nine-point local-horizon screening for an explicit UTC interval using SPICE and LOLA inputs. Not a full-area illumination map or landing/site-suitability assessment. |
| Roman engineering knowledge lookup | **Operational reference-only lookup** | Search over 22 pinned engineering references. Useful for software/instrument precedent; not lunar/Mars terrain evidence or field-instrument calibration. |
| Independent expert review and field operations | **Not yet operational** | Review instruments and field protocols exist, but there are no returned external decisions and zero ANALOG-X project-specific field observations. |

### Important documentation consistency issue

The two current committed Science Library indexes contain **392 passages (171 + 221)**. Some existing roadmap/playbook text reports older totals (356 or 377). Before presenting retrieval counts to judges, regenerate the published index metadata and make every page read one generated manifest. Do not choose whichever number looks strongest.

## 2. What is genuinely differentiated

ANALOG-X's best technology story is the combination of:

1. **Planetary-to-terrestrial evidence pipeline:** multiple NASA and partner datasets, global terrain processing, explicit source and QA boundaries.
2. **Deterministic specialist reasoning:** separate terrain, climate, surface/process and evidence-integrity checks before any optional language-model synthesis.
3. **Evidence retrieval with provenance:** versioned source passages and bounded archive discovery, rather than an ungrounded chatbot.
4. **Mission rehearsal:** turning a candidate research environment into a structured crew science exercise with tasks, time budget, tools and debrief.
5. **Reproducible optimisation research:** exact and MILP baselines around QAOA, including honest negative results.

The differentiator should be described as **evidence-to-experiment orchestration**: ANALOG-X connects planetary reference data, Earth candidate evidence, a mission task and a rehearsal plan while exposing what is missing. That is a more defensible innovation claim than “AI-powered autonomous Moon/Mars planning.”

## 3. Main gap: the modules do not yet land as one demonstrated workflow

Today, a judge can open the main portal, CrewOps, Analog Scouts, JEPA Lab, Quantum Lab and Space Intelligence pages as separate experiences. The core deterministic evidence and data services are real, but the highest-impact modules are split across pages and have different maturity levels. The hosted model path is not verified live; JEPA has no trained model; QAOA remains a synthetic local experiment; CrewOps is a tabletop simulation.

**The missing proof is one user journey that visibly carries the same mission objective and candidate through evidence retrieval, analysis, experiment design and a crew rehearsal—without silently switching to mock results or overstating validation.**

## 4. Prioritised implementation plan

### P0 — Build the integrated Mission Rehearsal demonstrator

**Priority: highest · Implement before adding another model**

Create one guided workflow in the main ANALOG-X experience:

1. **Choose target and mission task:** Moon or Mars; select a defined science/operations objective.
2. **Resolve candidate leads:** show the candidate list with the source and evidence state attached.
3. **Run deterministic checks:** terrain support, climate context, surface/process context and data completeness. Show unavailable evidence as unavailable—not as zero risk.
4. **Retrieve source evidence:** return the best-matching Science Library passages and structured product records, with exact source links, acquisition dates, units, resolution and caveats.
5. **Generate a rehearsal plan:** map the chosen task to a CrewOps scenario, time budget, roles, instruments, observation fields and known interruptions.
6. **Produce a mission brief:** export a versioned JSON/PDF-style report containing the chosen candidate, evidence ledger, task sequence, equipment needs, uncertainty, missing measurements and human-approval gates.

**Acceptance criteria**
- A judge can complete the workflow in under three minutes without reading the README first.
- The same candidate ID and mission objective persist across every stage.
- Every displayed scientific value links to a committed source record or API response.
- The output clearly separates measured evidence, deterministic screening, hypothesis and simulation.
- No hosted LLM, JEPA or QAOA result is required for the core journey; offline mode must work.
- Automated tests cover at least one Moon and one Mars path, missing-data handling, provenance links and export reproducibility.

### P1 — Make Space Intelligence verifiably live (only if credentials are available)

- Deploy the existing Cloudflare Worker on the no-cost configuration and verify the real production `/health` and `/analyze` endpoints.
- Keep the model server-side; retain the existing allow-list, bounded tool budget, request limits and explicit no-side-effect policy.
- Add a visible “deterministic offline” vs “hosted model” mode indicator so judges know which path actually ran.
- Require claim-level source references and an abstention path. The current URL-membership citation audit is not semantic citation validation.
- Run the existing 15-case evaluation specification, then expand to 30–50 reviewed cases. Report retrieval recall@5, citation correctness, unsupported-claim rate, abstention performance, latency and failed cases separately.
- If credentials are unavailable, keep the hosted model clearly marked as source-implemented / not deployed. Do not block P0 on it.

### P2 — Improve the retrieval and provenance layer

- Build a single generated manifest for the two BM25 indexes and all published counters.
- Add source filters for target body, instrument, product type, date, spatial support, evidence class and license.
- Add a small human-reviewed retrieval benchmark; test recall@5 and whether cited passages actually support the answer.
- Keep lexical BM25 as the baseline. Add embeddings/pgvector only if a benchmark demonstrates a measurable gain on difficult scientific queries.
- Add contradiction-aware retrieval: return supporting and contradicting records, not only top-ranked matches.

### P3 — Make QAOA a rigorous, bounded research submodule

- Preserve exact enumeration and hard-constrained MILP as the reference solvers.
- Fix the current low feasible-shot rate / zero exact recovery before increasing problem size.
- Run multi-seed matched experiments on frozen problem instances; report feasibility, objective gap, runtime, optimizer convergence and solver status.
- Only after synthetic baselines are stable, encode a small real campaign-planning problem with documented travel, time, instrument and permit constraints.
- Treat QAOA as an optional comparison, not the core mission planner. Do not claim quantum advantage without a matched hardware study.

### P4 — Turn JEPA into a real experiment, not a label

- Acquire rights-cleared, paired Sentinel-1/Sentinel-2 observations and a valid four-date HLS stack for one Earth-only task.
- Freeze CRS, registration, radiometry, cloud/shadow masks, band order, temporal sampling and input hashes.
- Obtain independent labels and geographic/temporal holdouts.
- Pin one model/checkpoint and run a baseline-first experiment with uncertainty, OOD and calibration reporting.
- Keep the existing QUBO bridge disabled until every gate in `data/ai/jepa_readiness.json` passes.
- Never market an Earth EO model as a Moon/Mars classifier.

### P5 — Validate the human and field-facing prototypes

- CrewOps: have field-science/human-factors reviewers assess scenario realism, usability and debrief quality; run a small approved study before claiming training benefit.
- Analog Scouts: approve image rights and privacy/training materials, conduct a beta test, collect blinded independent annotations, measure agreement and obtain expert adjudication.
- Field evidence: complete permissions, instrument/calibration records and safe protocols before collecting observations. Do not infer field validation from institutional activity or external reference datasets.

## 5. Suggested judge-facing live demonstration

Use a single task, not a tour of every module:

**“Plan a Mars aeolian-process field rehearsal.”**

- Start with the Mars target and a clearly identified research task.
- Show how ANALOG-X narrows the Earth candidate leads and why some evidence remains unresolved.
- Open the terrain and source-evidence cards; show a planetary reference product and the limits of its spatial support.
- Retrieve the relevant process-method passages from the Science Library.
- Launch the matching CrewOps tabletop scenario, select a time budget and show task/tool sequencing.
- Export the rehearsal brief with source links, evidence status and next measurements.

This demonstrates real data engineering, deterministic analysis, retrieval, human-in-the-loop planning and usable software in one coherent sequence. A Moon task can be the alternate route. Keep QAOA, JEPA and hosted LLM as clearly labelled research extensions unless their live evidence gates have passed.

## 6. What not to do next

- Do not add more agent names, model logos or technology badges.
- Do not describe deterministic specialists as separately trained AI models.
- Do not imply three independent Deep agents when they share one model.
- Do not describe BM25 as vector/semantic RAG.
- Do not call a model registry an inference integration.
- Do not call local statevector QAOA a quantum-computing advantage or hardware run.
- Do not call CrewOps astronaut training or Analog Scouts a NASA citizen-science programme.
- Do not claim field validation, external expert approval or planetary-site suitability without the corresponding evidence.

## 7. Final readiness judgement

**Strongest today:** reproducible data/software engineering, deterministic evidence triage, automated QA, and a credible mission-rehearsal concept.

**Most important weakness:** fragmented user journey and insufficiently demonstrated integration of the advanced technology modules.

**Highest-return next move:** complete P0—the integrated, offline-capable Mission Rehearsal demonstrator—and update the seven-slide demo only after that workflow is genuinely working. It is the best way to make ANALOG-X's innovation obvious while keeping every claim defensible.

This audit is a repository-based engineering assessment, not a prediction or guarantee of a NASA award outcome.
