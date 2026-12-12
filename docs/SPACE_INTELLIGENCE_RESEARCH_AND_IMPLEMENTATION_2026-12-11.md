# Space Intelligence research and implementation plan

**Research and repository audit date:** 11 December 2026  
**Project direction:** source-grounded Space Science Intelligence for Earth–Moon–Mars research, astronaut science rehearsal and campaign planning.

## 1. Executive conclusion: build capability, not an unsupported AGI claim

ANALOG-X can become a strong agentic research system by coordinating deterministic science pipelines, source-grounded retrieval, specialist language-model reasoning, approved external tools, scientific evaluation, human review and (where authorized) real instruments.

That is a meaningful engineering goal. It is not the same as achieving artificial general intelligence or artificial superintelligence. The current application does not demonstrate human-level general competence, self-directed scientific discovery across arbitrary domains, independent scientific judgement, physical autonomy or superhuman performance. Use the name **bounded, source-grounded Space Science Intelligence** until rigorous external capability evaluation supports something stronger.

The goal is not to make one LLM claim it is superintelligent. The goal is a system whose outputs are measurably more useful, reproducible, calibrated and scientifically cautious than a general chat model working without the project's tools and evidence.

## 2. What exists in the repository now

| Layer | Implemented capability | Current boundary |
|---|---|---|
| Deterministic science specialists | Terrain morphology, NASA POWER climate/campaign context, Sentinel-2 surface screening and evidence-integrity checks | Code-defined analyses; not separate trained AI models |
| Mission Director | Optional Cloudflare Workers AI endpoint using one hosted model and an allow-listed tool loop | Worker code is in the repository; live deployment requires owner-controlled credentials and endpoint verification |
| Specialist orchestration | Standard and Deep modes; Deep dispatches three role prompts concurrently | The three roles use the same hosted model. They are advisory prompts, not independent models or human specialists. |
| Tools | Eleven allow-listed tools, one tool round and at most three tool calls | The original nine science tools plus read-only NASA PDS context/collection discovery and USGS Astrogeology ARD STAC collection/item discovery; no asset download, mission commands or physical actuation |
| Science Library | BM25 retrieval with 166 versioned passages across eight project documents | Lexical retrieval only; no embedding/vector index, external literature corpus or scientific truth score |
| Run provenance | Bounded run manifest, tool trace, candidate list and exact URL-membership audit | URL presence does not prove that it supports a sentence. Manifests are returned to the caller, not yet a complete persisted evaluation corpus. |
| Earth foundation models | Prithvi-EO 2.0 and Prithvi-WxC model catalogue/readiness | No checkpoint download, inference, fine-tuning or accuracy result. Prithvi is Earth-domain context, not a lunar/Martian classifier. |
| Quantum | Exact enumeration, hard-constrained classical MILP, local Qiskit statevector QAOA and reproducibility/sensitivity studies | No IBM QPU job and no quantum-advantage result. |
| Roman | 22 pinned engineering-reference entries from Roman Observatory, WFI and Coronagraph source families | Reference-only. Not Moon/Mars physics, a live mission ephemeris service or field-instrument calibration. |
| Human/citizen science | CrewOps tabletop mission-science exercises and Analog Scouts local annotation pilot | Not certified astronaut training; no consensus or independent labels are claimed. |
| Field operations | Measurement methods, equipment matrix, strict measurement contract and empty capture bundle | No physical ANALOG-X field records, instrument calibration or samples. |

Two archive-discovery tools have now been added to the Worker source: `search_planetary_archive` performs bounded PDS context-to-collection resolution; `search_usgs_planetary_ard` discovers USGS Astrogeology STAC collections/items and returns selected metadata (footprint, date, platform, instrument, GSD and projection). Both are read-only, metadata-only and not live until the Worker is deployed. Neither downloads, calibrates or validates imagery. Product footprint/AOI intersection and product-level accuracy/calibration review remain separate gates.

The main orchestration is in agent-worker/index.js and agent-worker/orchestration.mjs. The architecture and disclosure documents remain the authority for model/tool limits.

## 3. Recommended architecture: an evidence-first agent operating system

### A. Evidence plane — truth and traceability

Keep source data and deterministic science products outside the LLM. Every item should carry provider, source identifier, upstream revision, licence and retrieval time; observation/model/browse/metadata/reference/planned state; target body, footprint, CRS/frame, resolution and epoch; QA flags, masks, units, uncertainty, processing version and raw-file hash; and source-to-derived-artifact lineage.

A future claim graph should be added only through human-reviewed claim records. Do not infer a scientific "supports" edge because an LLM or embedding model says two sentences are similar. The provenance graph currently has source-to-artifact declarations only; this is the right conservative starting point.

### B. Planning plane — request to bounded research plan

Introduce an explicit planner that turns a request into typed subtasks: target body, experiment, region, time interval, required evidence, allowed tools, compute budget, failure conditions and human approvals. The planner must be able to return “insufficient evidence”, “mission window required” or “not executable” before invoking a model.

Freeze each research plan with an ID and version. Each specialist receives the same immutable evidence snapshot and a narrowly scoped role. The Mission Director reconciles outputs but does not convert majority agreement into truth.

### C. Specialist plane — deterministic first, model second

Keep deterministic calculators as the authority for numeric values. Use LLM specialists for interpretation and question decomposition, not for recomputing source quantities from prose. A specialist should return structured findings, citations, caveats, unknowns and requested human decisions.

Future roles worth separating:
1. Terrain/cartography analyst — frame, footprint, resolution, slope/roughness support and registration warnings.
2. Planetary-process analyst — experiment-specific transferability and failure modes.
3. Climate/campaign planner — season, thermal/climate context and requested time interval.
4. Instrument/calibration engineer — sensor suitability, calibration, uncertainty and measurement protocol.
5. Mission-operations planner — crew time, task dependencies, equipment and resource constraints.
6. Evidence librarian — source retrieval, exact versions and passage references.
7. Adversarial science reviewer — attempts to falsify conclusions, find contradictory sources and identify missing evidence.
8. Independent human reviewer — a qualified person who owns an actual review decision; never represented by an LLM role.

Only add independent model providers when they add a genuinely different capability and a measured improvement. Three prompts to one model can expose different failure modes, but their outputs are correlated.

### D. Memory and retrieval plane — persistent, versioned, scoped

The existing BM25 library is a sound low-cost first retrieval path. Benchmark it before adding vector search. Next improvements:
- Split technical sources into sections/tables with stable source IDs and exact spans.
- Retain original units, captions, page/table identifiers and upstream revisions.
- Add metadata filters for target body, instrument, mission, evidence state and time.
- Add hybrid BM25 plus embeddings only if retrieval tests show a measurable gain.
- Store vectors and run/session state in existing PostgreSQL only after schema, retention and access review.
- Keep project memory, user-provided mission context, source evidence and generated run summaries separate.

Never let retrieved source text change permissions. Treat user-uploaded, retrieved and remote source text as untrusted data.

### E. Tool and integration plane — MCP/API adapters

Use a small typed adapter for each external service. Give each agent only the tools its task needs. Each tool should declare input/output schemas, authentication scope, rate limit, data provenance and side-effect class. Read tools should be read-only by default.

External MCP connections should require explicit approval for sensitive actions. Do not store API tokens in HTML, prompts, browser local storage or public repository files. Use backend secrets or a trusted credential proxy, restrict scopes and redact tokens from logs.

### F. Evaluation and governance plane — the actual path to higher capability

Before increasing autonomy, measure:
- retrieval recall@k and source-version correctness;
- citation precision and semantic support (human-rated);
- tool selection and argument correctness;
- unit/frame/time-window preservation;
- abstention when data do not exist;
- unsupported-claim rate and confidence calibration;
- contradiction detection and conflict preservation;
- task completion, reproducibility and recovery from failed sources;
- robustness to malicious instructions embedded in source text;
- latency, cost, token/compute budget and failure rate;
- differences between Standard, Deep and deterministic-only modes.

Use a fixed, versioned benchmark and preserve every run. The initial case suite is data/ai/space_intelligence_eval_spec.json. Its status is specification-only until real model outputs have been captured and scored. A passing JSON/schema test is not a model-performance result.

## 4. Real integration versus honest simulation

Each result should be visibly typed:

| State | Meaning | Example |
|---|---|---|
| DETERMINISTIC | Calculated by a versioned deterministic method | Slope, screening, candidate ranking, exact MILP baseline |
| MODEL_INFERENCE | Actual output from a named, pinned model and runtime | Future Prithvi output after compatible HLS tensors exist |
| SIMULATION | Model of a scenario, not an instrument reading | CrewOps exercise, local QAOA statevector or hypothetical mission scenario |
| REMOTE_SOURCE | Retrieved from an external public service | NASA POWER, STAC catalogue, public archive metadata |
| REAL_SENSOR | Physical instrument observation with provenance | Future GNSS, spectrometer, soil probe or thermistor record |
| HUMAN_REVIEW | Decision recorded by a qualified reviewer | External cartography, thermal-science or field-scientist review |
| NOT_RUN / UNAVAILABLE | Capability was not executed or runtime/source unavailable | Prithvi before HLS/labels; Sentinel-2 endpoint outage |

A simulated GNSS point, synthetic soil sample, simulated sensor value or LLM-generated expert verdict must never be presented as REAL_SENSOR or HUMAN_REVIEW. Simulation can test the UI, record contract and failure handling, but cannot fill scientific evidence gaps.

## 5. Foundation models and GeoAI

Prithvi-EO 2.0 is the most relevant near-term model family because it is an Earth-observation foundation model from IBM/NASA. The current ANALOG-X Sentinel-2 profiles are single-scene feature percentiles on a 20 m analysis grid; they are not the four chronological six-band HLS V2 image tensors required by relevant EO temporal model contracts.

Recommended staged experiment:
1. Acquire four usable HLS V2 observations for one approved Earth AOI.
2. Reproduce model-specific scaling, band order, cloud/shadow/snow masks, grid, patch size and time ordering.
3. Freeze one Earth-only task such as exposed playa/vegetation/water-context segmentation.
4. Create independently reviewed labels and geographic/temporal holdouts.
5. Compare spectral-index and classical baselines with a pinned small Prithvi checkpoint, then the 100M-TL candidate.
6. Report class-wise precision/recall, F1/IoU, calibration, coverage and out-of-distribution errors.

No checkpoint is currently downloaded or inferred. Prithvi-WxC is an Earth weather/climate model family using MERRA-2, not a Moon/Mars weather model. Neither should be represented as planetary ground truth.

## 6. Quantum computing: optimisation research, not an AGI engine

Keep QAOA as a separate campaign-optimisation experiment. The project has exact enumeration and hard-constrained MILP baselines plus local statevector runs. The open 4/6/8-candidate scaling PR is synthetic and needs a reproducible CI report before it is treated as complete.

A real IBM QPU experiment is possible without committing to a paid plan, but it requires a real account and an explicitly selected Open Plan instance. IBM's current documentation describes Open Plan access as free and limited to up to 10 minutes of QPU runtime per 28-day rolling window, with instance creation in the us-east region. IBM Qiskit Runtime initialization requires an API key; an instance/CRN is recommended. Select only the open plan and fail closed if that instance is unavailable—never fall back to a paid plan.

The hardware workflow needs the owner to:
- Create/sign in to IBM Quantum Platform and create an Open Plan instance.
- Store the API key and instance CRN as repository Actions secrets, not in this conversation.
- Enable a manual, budget-capped hardware workflow.
- Record backend, device calibration snapshot, transpiled circuit depth/gates, shots, job ID, queue/runtime, mitigation settings and result.
- Run the identical finite problem through exact enumeration and classical MILP.

No QPU result, quantum advantage or speedup should be claimed unless repeatable matched hardware runs establish it.

## 7. Roman Space Telescope: engineering knowledge and parser validation

The repository pins Roman Technical Information release 1.6.0, upstream commit 14a9b0c98b0da723d0f2e4c6277956183c1fdd06, and a 22-source selected catalogue. Three representative source excerpts (CCSDS OEM, slew/settle ECSV and WFI QE ECSV) now pass parser-compatibility contracts; see [the report](../data/mission_knowledge/roman_parser_compatibility.json). NASA describes this as technical information for the Roman observatory, WFI and Coronagraph; its v1.6 release is dated 24 July 2026.

Strongest further uses:
- Expand the passing Roman OEM excerpt test into a complete CCSDS parser regression suite for ephemeris metadata, epoch, frame, units and provenance.
- Ingest WFI ECSV/PSF/filter/QE/calibration records into a generic instrument metadata schema.
- Model versioned spacecraft/instrument capability records.
- Use slew/settle/visibility tables to test generic scheduling algorithms while keeping Roman-specific constants separate.
- Build a cross-mission document parser and trace exact upstream source hashes.

Do not copy Roman L2 ephemeris or WFI detector values into lunar/Mars trajectories or field spectrometer calibrations. The existing catalogue is engineering context, not planetary evidence.

## 8. SPICE and real-time mission geometry

NAIF SPICE illumination routines can calculate phase, incidence and emission angles and return visibility/illumination flags for a target surface point. The terrain-aware path supports Digital Shape Kernel topography or a reference ellipsoid. Required kernels and geometry depend on target, illumination source, observer, frame and epoch.

A mission-specific lunar run still needs a real operator-declared UTC interval, correct time conversion, lunar orientation/planetary constants, ephemeris kernels, target terrain support and documented observer/lander assumptions. Kernel version, load order, frame, aberration correction, temporal sampling and local-horizon resolution must be recorded. The present 2027 calendar-year sample is exploratory, not a mission schedule.

## 9. Deployment and external inputs

| Capability | Already possible | External input for next live step |
|---|---|---|
| Deterministic tools and offline workflows | Available in repository | None, except fresh public source data where required |
| Cloudflare Mission Director | Worker source, eleven tools, bounded Standard/Deep orchestration | Cloudflare account ID and API token in repository secrets; deploy, then verify actual deploy step and /health + /analyze |
| Persistent run/evidence store | Neon/PostgreSQL-backed production API exists for field records | Schema and retention design for agent runs; keep keys out of browser |
| Prithvi-EO inference | Readiness registry and input contract | Four HLS dates per AOI, expert labels, model revision/license, isolated Python/GPU runtime |
| Roman reference ingestion | 22 pinned references and search tool | Parser fixtures and selected public upstream files; no credential required |
| IBM QPU | Local Qiskit simulation works without credentials | Owner IBM Quantum account, Open Plan, API key and instance CRN |
| Mission-date SPICE | Software and exploratory 2027 baseline | Operator-declared mission UTC window/platform/observer assumptions and selected kernel set |
| Field observations | Schema, methods and capture workflow | Permissions, named field lead, real calibrated instruments and site visits |
| Independent expert review | Blind review instruments and privacy gates | Owner completes notice, then qualified reviewers return decisions |

## 10. Recommended build sequence

1. Close reproducibility regressions and rerun Planetary Computer refresh when its SAS endpoint is healthy.
2. Execute the new agent benchmark against deterministic-only, Standard and Deep modes; include blind semantic citation review. Promote a mode only if it improves measured performance without weakening abstention.
3. Operationalize the Mission Director with owner-managed Cloudflare deployment, restricted tools, rate limits, run storage and health checks.
4. Benchmark BM25; add structured tables and section IDs; only add embeddings/pgvector if retrieval/citation tests improve.
5. **Expand the now-passing Roman parser fixtures:** the pinned OEM/ECSV excerpts validate time/frame/units and detector-column handling. Next parse complete pinned files with a full CCSDS/ECSV library and retain Roman-only namespaces; no Roman values enter planetary or field evidence.
6. Run an Earth-only Prithvi pilot with HLS time stacks, independent labels and held-out regions.
7. Finish QAOA scaling: exact/MILP/QAOA same-input comparison; then one approved IBM Open Plan run if the owner provides credentials.
8. Activate independent review and one permitted field campaign. No labels or field-validation claims until actual records and qualified decisions exist.
9. Run an operator-specified lunar illumination interval; expand checkpoints only where terrain and uncertainty support it.

## Research references

- [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/) — agents, tools, handoffs, sessions, guardrails, human review and tracing.
- [OpenAI guardrails and human review](https://developers.openai.com/api/docs/guides/agents/guardrails-approvals) — automatic validation versus human approval for sensitive actions.
- [OpenAI MCP connections](https://developers.openai.com/api/docs/guides/agents-api/tools/mcp) — remote tool access and credential boundaries.
- [IBM Quantum plans overview](https://quantum.cloud.ibm.com/docs/en/guides/plans-overview) — Open Plan limits and available plans.
- [IBM Quantum account initialization](https://qiskit.qotlabs.org/docs/guides/initialize-account) — API key, instance and plan selection in Qiskit Runtime.
- [NAIF SPICE illumf_c](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/cspice/illumf_c.html) — surface illumination geometry, DSK/ellipsoid and observer/source requirements.
- [NAIF generic kernels](https://naif.jpl.nasa.gov/naif/data_generic.html) — kernel families and provenance cautions.
- [NASA Roman WFI technical information](https://science.nasa.gov/mission/roman-space-telescope/wfi-technical/) — Roman release history and WFI instrument information.
- [Roman technical information source repository](https://github.com/RomanSpaceTelescope/roman-technical-information).
- [LROC Shackleton PSR Atlas record](https://lroc.im-ldi.com/atlases/psr/SP_896450_1282030) — confirms the published Data Quality value; the record does not define its code semantics.

**Product wording:** “bounded, source-grounded Space Science Intelligence” is supported by the present system. “AGI achieved”, “superintelligence achieved”, “independent autonomous scientist” and “autonomous mission control” are not.

## 11. NASA NTRS technical literature discovery

The branch adds a twelfth allow-listed Mission Director tool, `search_nasa_ntrs`, backed by NASA STI's public `/api/citations/search` endpoint. The implementation bounds queries to 240 characters and results to ten; normalizes record ID, title, abstract, report type, dates, center, subject categories, authors and report numbers; and emits canonical `https://ntrs.nasa.gov/citations/{id}` links. It deliberately omits download URLs and arbitrary response fields.

The official NTRS OpenAPI lists GET/POST citation search and record/download endpoints. ANALOG-X uses citation search only. No full-text download, bulk ingest, embedding index or scientific support judgement is implemented. The integration is in branch source with unit tests; it is not yet deployed or live-query verified. See [NTRS OpenAPI](https://ntrs.nasa.gov/api/openapi/) and [NASA STI API documentation](https://www.sti.nasa.gov/docs/20221122_OpenAPI_Documentation.pdf).
