# ANALOG-X AI, Space Intelligence and RAG Roadmap

**Audit date:** 13 December 2026  
**Scope:** current `main` after PRs #107–#117, including the expanded Science Library and retrieval audit, independent QAOA/classical checkpoints, provenance manifest, public portal, Worker source, FastAPI/Neon backend and research scripts.

This document distinguishes implemented code, optional paths whose live deployment was not verified, and proposed capabilities. A model-generated statement is not a measurement or independent scientific validation.

## 1. Current capability audit

| Capability | Current state | What is actually present |
|---|---|---|
| Offline science reasoning | **Implemented** | The Agent Bay runs deterministic specialist evidence checks against the published JSON science pack. It separates terrain, NASA POWER climate, Sentinel-2 context and evidence completeness. |
| Multi-specialist evidence workflow | **Implemented as deterministic code** | Four specialist reports are assembled before optional model inference: terrain morphology, climate/campaign, surface/process and evidence integrity. These are not four separately trained AI models. |
| Hosted LLM / tool calling | **Source implemented; inactive in this release** | `agent-worker/index.js` defines the optional Cloudflare Workers AI model `@cf/openai/gpt-oss-20b`, a 12-tool allow-list, one tool-call round (up to three calls) and final evidence synthesis. The public portal's active AI path remains deterministic/offline; this release does not expose hosted model inference. |
| Structured retrieval | **Implemented** | The Worker reads the candidate catalogue, NASA POWER index/site files, terrain comparison, lunar LOLA output and Sentinel-2 context index. The coordinate scout can query NASA POWER and Planetary Computer STAC. Three additional read-only tools discover NASA PDS context/collections, USGS Astrogeology ARD STAC collections/items, and NASA NTRS technical citation/abstract metadata. They do not download or validate planetary imagery or ingest full NTRS reports. |
| Full document RAG / vector search | **Primary + supplemental lexical RAG indexes built; runtime rollout partly gated** | The primary builder retains 8 Markdown documents / 167 passages; a supplemental builder adds 11 documents / 189 passages. The Pages release packages 19 documents / 356 passages. All 17 expected Markdown source refs across the 15-case evaluation specification are represented. The latest offline mirror of Worker BM25 measured source-document micro-recall of 41.2% @1, 76.5% @3, 88.2% @5 and 100% @10; @10 remains diagnostic because the Worker API is capped at five results. The Diviner and global README sources remain just outside raw top five (ranks 6 and 7). A source-local reviewer-status passage now brings all three expected reviewer documents into the raw top five for REVIEW-001 (ranks 1, 2 and 5). A separate one-passage-per-source selector reaches 17/17 (100%) @5 on the same 15 cases, but is not held-out validated or deployed. These are document-retrieval results, not answer accuracy or semantic citation support. The Worker source can merge the supplement, but production Cloudflare deployment remains skipped pending `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`. No embeddings, vector index, reranker or model-answer scores are claimed. | Test retrieval recall, citation correctness, abstention and source coverage; add pgvector only after a benchmark demonstrates a material benefit. |
| Deep learning / Earth-observation model | **Not implemented** | The declared science stack contains NumPy, Rasterio and SciPy. No trained PyTorch/TensorFlow/scikit-learn imagery model or model-training pipeline was found. Existing spectral profiles are deterministic screening descriptors, not learned classifications. |
| Space-science computation | **Partly implemented** | The Shackleton illumination script uses NAIF SPICE kernels and a 5 m LOLA tile for a nine-point local-horizon screening calculation over an explicitly supplied UTC interval. It is not a full-site illumination map or operational suitability model. |
| Quantum optimisation | **Implemented as local research experiments** | Exact enumeration, hard-constrained SciPy/HiGHS MILP and local Qiskit statevector QAOA are compared on synthetic inputs. The 12-seed experiment and local sensitivity reports are committed. No IBM QPU execution or quantum advantage is claimed. |
| Autonomous research agent | **Optional and currently disabled** | The Copilot CLI workflow supports one bounded task and a draft PR. Its latest preflight reported that `COPILOT_AGENT_ENABLED` was blank; it made no model request and consumed no Copilot AI credits. |

### Where to verify the implementation

- [Agent Bay / public portal](https://usmanmughal96.github.io/analog-x/)
- [Agent Worker source](../agent-worker/index.js)
- [Cloudflare Worker setup guide](AGENTIC_AI_SETUP.md)
- [AI-use disclosure](AI_DISCLOSURE.md)
- [FastAPI field and science API](../backend/app.py)
- [Shared science data routes](../backend/integrated_data_api.py)
- [Shackleton SPICE illumination workflow](../scripts/model_shackleton_mission_illumination.py)
- [Quantum Mission Design Lab](QUANTUM_MISSION_DESIGN_LAB.md)
- [Copilot research workflow](../.github/workflows/analogx-copilot-research.yml)

## 2. Reusable architectural ideas from the NSA public repositories

These repositories are useful as public software-design references; they do not imply an endorsement of ANALOG-X. The recommended approach is to borrow patterns, not import their complete platforms.

| Public repository | Useful pattern for ANALOG-X | What not to do |
|---|---|---|
| [DataWave](https://github.com/NationalSecurityAgency/datawave) | Metadata-first ingestion and search; fuse structured and unstructured sources; keep source identity and access policy attached to records. | Do not introduce its Java/Accumulo/Hadoop/Zookeeper microservice stack for this small science portal. |
| [LemonGraph](https://github.com/NationalSecurityAgency/lemongraph) | A provenance graph linking entities, evidence, relationships and history. | Do not add a graph database before a simpler PostgreSQL schema demonstrates the need. |
| [Emissary](https://github.com/NationalSecurityAgency/emissary) | Modular pipeline stages: discover, identify, coordinate, transform, analyse and review. | Do not introduce a distributed P2P workflow framework where GitHub Actions and bounded scripts already suffice. |
| [Timely](https://github.com/NationalSecurityAgency/timely) | Time-series thinking for repeated observations and monitoring. | Do not deploy a separate Accumulo-based time-series database; existing PostgreSQL/Neon is the sensible first store. |
| [QGIS Earth/Sun/Moon plugin](https://github.com/NationalSecurityAgency/qgis-earthsunmoon-plugin) | Ephemeris, UTC discipline, illumination windows and time-series visualization. | This plugin is archived and GPL-2.0. Its Earth observer calculations are not a lunar surface local-horizon model. Borrow ideas only; do not copy code without a license review. |
| [QGIS Search Layers](https://github.com/NationalSecurityAgency/qgis-searchlayers-plugin) | Fast attribute search, fuzzy matching and map-layer filters. | A simple fuzzy search is not a substitute for source-aware evidence retrieval. |

## 3. Recommended build order

### Priority 1 — Science Library: evidence-first RAG

This is the highest-value near-term AI addition because it strengthens the existing Mission Director without replacing deterministic science.

**What it should do**

A researcher asks: “What evidence supports a dry, exposed-surface rehearsal near Chagai, and what evidence contradicts it?” The system retrieves exact passages and records from approved sources, then gives a concise answer with source links, product identifiers, dates, spatial support and caveats.

**Data to index**

1. Project methodology, limitations, gap register, source registry, field protocols and machine-readable validation reports.
2. Official NASA PDS / instrument documentation for LOLA, Diviner, MOLA and relevant archive products.
3. NAIF SPICE kernel documentation and mission-window assumptions.
4. USGS Astrogeology / STAC / CTX / HiRISE product metadata and technical documentation.
5. Peer-reviewed Earth-process and planetary-analog literature where access and reuse terms permit it.

Every indexed chunk should carry: `source_id`, exact URL or DOI, title, publisher, publication/access date, version, page/section, product ID, target body, spatial and temporal support, processing level, license, SHA-256 and an explicit `what_it_supports / what_it_does_not_support` statement.

**Suggested retrieval architecture**

- Start with PostgreSQL full-text search and structured metadata filters in the existing Neon database. Keep retrieval deterministic and cheap.
- Add optional pgvector embeddings in the same database after a small retrieval benchmark; do not create a separate vector database by default.
The Science Library search tool is now one of the bounded allow-listed tools. The current source branch adds read-only NASA PDS and USGS ARD STAC discovery; any future tool must declare its source, identifier, query limits, output metadata and side-effect class, and must not execute arbitrary URLs or code.
- Require citations for factual claims. When retrieval is weak, sources conflict, or the question exceeds the indexed evidence, the model should abstain and state what is missing.
- Preserve evidence classes: metadata-only, reference-only, processed, independently reproduced, reviewer-validated and field-validated. Do not let a high semantic similarity promote a source to a higher evidence class.

**Evaluation before enabling publicly**

Build a 30–50-question expert-reviewed benchmark. Measure retrieval recall at 5, citation correctness, unsupported-claim rate, abstention on unanswerable questions and whether the answer correctly distinguishes observation from inference. Keep the benchmark and expected source IDs in CI.

A low-cost path is available: Neon documents pgvector support across its plans, while Cloudflare Workers AI documents a limited free daily inference allowance. Any Workers AI embedding route must be capped and fail closed after the free allocation; no paid fallback should be enabled. See [Neon pgvector](https://neon.com/docs/extensions/pgvector) and [Workers AI pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/).

### Priority 2 — Mission Window Planner connected to CrewOps

Turn the existing SPICE illumination calculation into a transparent mission-window analysis module.

- Begin with the existing explicit UTC interval, SPICE kernel hashes and 5 m LOLA local-horizon method.
- Extend the nine-point pilot to a documented spatial grid only after the relevant DEM coverage, nodata and uncertainty are audited.
- Visualize illumination and shadow intervals over time, with sample cadence and unresolved short intervals displayed.
- Add thermal context only where calibrated Diviner products and QA support it; modelled or resampled thermal values must be labelled as such.
- Allow CrewOps to compare rehearsal tasks against a selected lighting window, simulated crew time and instrument availability.
- Add power, communications and traverse constraints only when defensible source data and validated models exist.

This should be a deterministic planning tool with an optional natural-language explainer. It must not be described as flight software, certified astronaut training, landing safety or proof of accessible ice.

### Priority 3 — GeoAI / Analog Vision

A genuine deep-learning capability could be valuable, but it must be tied to a narrow task and trustworthy labels.

A promising public research candidate is the NASA/IBM **Prithvi-EO-2.0** Earth-observation foundation model. It is pretrained for Earth-observation imagery using NASA Harmonized Landsat Sentinel-2 data. It is an Earth model, not a ready-made Moon/Mars classifier. See the [NASA-IMPACT project](https://github.com/NASA-IMPACT/Prithvi-EO-2.0) and [Prithvi-EO-2.0 model card](https://huggingface.co/ibm-nasa-geospatial/Prithvi-EO-2.0-300M-TL).

A defensible first experiment:

1. Select one narrow Earth task: exposed playa / water / vegetation / snow-ice context, or debris-covered glacier surface context.
2. Use licensed Sentinel-2 or HLS data with acquisition dates and QA masks.
3. Use Analog Scouts only as an annotation workflow, not as a truth dataset. Obtain independent expert labels and resolve disagreements before training.
4. Establish a simple spectral-index and classical machine-learning baseline before fine-tuning Prithvi.
5. Split evaluation by geography and time, not random pixels from the same image. Report class precision/recall, F1, IoU, calibration, uncertainty and out-of-distribution failures.
6. Publish model outputs as reviewable screening layers, never as mineral identification, subsurface ice, rover safety or planetary analog truth.

Do not train a model that claims to generalize from Earth Sentinel-2 imagery directly to lunar LOLA or Mars MOLA products. Moon and Mars need separate modality-aware data, targets and validation.

### Priority 4 — Evidence Knowledge Graph

Create a small provenance graph in PostgreSQL before considering a graph database.

Candidate entities: mission task, Earth environment, planetary reference, instrument, source product, observation, processed metric, hypothesis, reviewer decision and field protocol.

Useful relationships include: `derived_from`, `measured_by`, `supports`, `contradicts`, `compared_at_support`, `reviewed_by` and `supersedes`. Every relationship should carry a timestamp, source and method version. This would make evidence lineage and contradictions explorable in the portal.

### Priority 5 — Quantum campaign design, kept scientifically separate

The bounded synthetic scaling study now has complete exact-enumeration/HiGHS MILP checkpoints at 4, 6 and 8 candidates. Local QAOA produced two-seed reports at 4 and 6 (0/2 exact recoveries at both sizes); the 8-candidate QAOA job was cancelled without a report. The next responsible experiment is to profile statevector construction/evaluation and test a deliberately smaller 8-candidate QAOA budget separately. Keep exact/MILP outcomes as the trusted finite-input baseline, and record cancellations, feasibility and gaps separately.

Only later should the portfolio use real field-campaign constraints such as travel, sampling capacity, instrument availability, crew time and permits. Classical MILP remains the practical baseline. No QPU or quantum-advantage claim should be made until a real hardware experiment exists.

## 4. A robust data-to-science pipeline

Use one consistent workflow pattern:

`discover → retrieve → validate metadata/QA → process → calculate → provenance → publish → independent review`

The recent Planetary Computer 502 incident is a good example: STAC catalogue discovery succeeded but the separate SAS-token endpoint failed. The correct response is a bounded retry for transient status codes, preservation of previously validated outputs, and an explicit `upstream_unavailable` status if retries are exhausted. Do not replace a failed source silently or relabel stale quicklooks as current.

## 5. Guardrails for every AI feature

- The deterministic data layer remains the source of scientific measurements.
- Every model answer must point to exact source records and preserve units, dates, scale, QA and processing level.
- Separate Moon and Mars findings; never combine them into one score.
- Keep hypotheses, model predictions and human review decisions separate.
- Never fabricate field observations, expert labels, instrument values, mission times or access approval.
- Keep an offline mode and no-cost operating ceiling. No silent paid API fallback.
- Treat uploaded documents and external source text as untrusted data, not instructions.

**Recommended sequence:** fix the transient-source resilience issue, then build the Science Library RAG against existing Neon/PostgreSQL, then connect the SPICE mission-window analysis to CrewOps. Begin GeoAI only after the annotation/label protocol can support a spatially independent evaluation.


## 6. Space Intelligence orchestration — implementation status 12 December 2026

The bounded orchestration layer is present in repository source. PR #107 consolidates the latest science, agent, reviewer-gate and research additions. This does not mean hosted inference is live: the current release deliberately leaves the optional hosted Worker inactive; offline deterministic portal capabilities remain available.

### Actual agent roles

| Role | Execution | Boundary |
|---|---|---|
| Terrain morphology | Deterministic analysis | Spatial support and coverage; no safety rating |
| Climate/campaign | Deterministic NASA POWER interpretation | Climatology, not a weather forecast |
| Surface/process | Deterministic Sentinel-2 screening | No mineral/ice classification |
| Evidence integrity | Deterministic QA/provenance checks | Does not create independent review |
| Science librarian | BM25 retrieval | Relevance is not evidence strength |
| Model capability adviser | Registry lookup | No weights or inference; Earth-only Prithvi |
| Field operations planner | Method/equipment lookup | Requirements only, not a field observation |
| Roman engineering librarian | Ranked lookup over 22 pinned sources | Roman engineering context only |
| Citation challenger | Exact evidence-URL membership check | Does not prove semantic citation support |
| Deep terrain challenger | Same hosted LLM under constrained role prompt | Advisory, not independent model/human |
| Deep campaign planner | Same hosted LLM under constrained role prompt | Advisory, not fieldwork |
| Deep adversarial reviewer | Same hosted LLM under constrained role prompt | Adversarial pass, not ground truth |
| Human expert reviewer | Qualified person | Awaiting completed owner notice and actual reviewers |

### Standard and Deep modes

Standard mode uses at most two hosted model calls, one tool round and three tool calls. Deep mode runs three same-model advisory role prompts concurrently, then invokes Mission Director synthesis. Its maximum is five model calls (three role prompts + initial Director + optional final synthesis). Deep mode is more expensive in account quota and is opt-in. Failed/empty role results and disagreements must be preserved.

Each run returns a manifest with mode, model-call count, phase status, candidate count, tool trace and explicit non-actuation flags. The citation audit tests exact URL membership only; source relevance and semantic support still require human review.

### Foundation models

data/ai/foundation_model_registry.json catalogs Prithvi-EO 2.0 and Prithvi-WxC 1.0. Prithvi-EO requires four chronological six-band HLS V2 frames on the published 30 m/224×224 input contract. The existing Pakistan scene-level Sentinel-2 L2A index percentile summaries are not compatible tensors. No checkpoint has been downloaded and no inference/training result is claimed. WxC uses MERRA-2 Earth weather/climate data and is not a lunar/Martian weather model. Model weights should run only in a separate, optional pinned Python/GPU research environment.

### Roman technical references

The Mission Director can search the 22-source Roman reference-only catalogue pinned to upstream commit 14a9b0c98b0da723d0f2e4c6277956183c1fdd06. It can inform spacecraft/instrument engineering research (orbit/pointing, WFI detector/PSF/filter/calibration concepts, Coronagraph modes). These values are not transplanted into Moon/Mars or field-instrument operations.

### Hosted endpoint activation

The Worker source is not equivalent to a live service. A real deployment requires owner-managed Cloudflare Actions secrets and a successful deploy step, followed by a health check with ai_enabled: true. The last checked workflow skipped the real deploy because the Cloudflare credentials were empty. No secret should be placed in the browser. Deep mode may exhaust the account's limited free Neuron allocation; there is no paid fallback.

### AGI / superintelligence terminology

The project should use **bounded, source-grounded Space Science Intelligence**. Agentic orchestration, a foundation-model registry, RAG, quantum experiments and parallel LLM roles are significant engineering capabilities but do not demonstrate AGI or artificial superintelligence. The system must continue to separate measurement, inference, hypothesis, model output and human judgement.

## NASA / ESA-informed operational playbooks — 11 December 2026

The [Space Intelligence Playbooks portal](../space-intelligence.html) and [machine-readable playbook register](../data/ai/nasa_space_intelligence_playbooks.json) translate public NASA and ESA research patterns into seven ANALOG-X workflows: evidence-first science retrieval, autonomous science target triage, Earth-only Prithvi research, CrewOps planning, citizen-science annotation, calibrated field evidence acquisition and controlled quantum/classical portfolio optimisation.

The playbooks also map NASA's six responsible-AI principles into project review gates: fairness; explainability and transparency; accountability; security and safety; human-centric benefit; and scientific/technical robustness. All six are currently partial gates, not a blanket compliance pass. The page links NASA's 2024 AI use-case inventory, SI-for-Science focus areas, Intelligent Systems Division, NTRS, NASA code catalog, ESA ESSR and NASA-IMPACT model resources.

Implementation boundaries are explicit: no NASA/ESA endorsement, no AGI or superintelligence achievement claim, no mission actuation, no unreviewed field claims, no Prithvi lunar/Martian classifier, and no QPU/quantum-advantage claim. Software reuse must be license-reviewed at the repository/version level.

## Prithvi foundation-model readiness — 11 December 2026

The IBM/NASA Hugging Face organisation provides two Earth-domain model families relevant to ANALOG-X:

- **Prithvi-EO-2.0**: HLS V2 Earth-observation foundation models at 30 m, pretrained on four temporal frames and six bands. The 5M tiny-TL model (129 MB checkpoint, Apache-2.0) is suitable for a pipeline smoke test; the 100M-TL model is the first substantive research-backbone candidate after independent task labels and HLS inputs exist.
- **Prithvi-WxC-1.0**: a 2.3B model trained on 160 MERRA-2 variables. The base card declares CDLA-Permissive-2.0; the rollout card declares Apache-2.0. Its listed checkpoint is approximately 28.4 GB and it is an optional Earth-only GPU/HPC experiment.

The new [model registry](../data/ai/foundation_model_registry.json), [readiness report](../data/ai/foundation_model_readiness.json) and [Prithvi implementation guide](PRITHVI_FOUNDATION_MODELS.md) record the current inputs, model licensing, runtime boundaries and next gates. Current ANALOG-X Pakistan profiles are single-scene Sentinel-2 L2A percentile summaries on 20 m grids; no four-frame HLS tensors or model-specific task labels exist. The MERRA-2 source is metadata-only, not processed tensor data. No checkpoint download, inference, fine-tuning or accuracy evaluation has run.

The first meaningful EO task should be narrow and Earth-only (exposed-surface / vegetation / water / snow context). Establish a transparent spectral-index and classical baseline before a Prithvi head, use independent expert labels and geographic/temporal holdouts, and report per-class metrics and out-of-distribution errors. Do not describe Prithvi as a Moon/Mars classifier, mineralogical model or planetary validation engine. Model outputs can contribute Earth-side context, never planetary ground truth.

## NASA NTRS literature discovery — implementation note (11 December 2026)

The current Worker source includes `search_nasa_ntrs`, a bounded read-only search of the NASA STI/NTRS citations API. It normalizes canonical citation URLs, report identifiers, title/abstract, report type, dates, NASA center, subject categories, authors and report numbers. It returns at most ten records and does not fetch PDFs or infer claim support.

This is a useful addition to the Science Library because NASA technical reports can supply engineering precedent, mission architecture context and instrument/operations methods that are not necessarily journal-indexed. It must remain a literature-discovery step: check report revision, methods, assumptions, references, applicability and reuse terms. NASA authorship and NTRS search rank are not endorsements or validation of ANALOG-X results.

The NTRS endpoint and parameters are documented in the [official OpenAPI page](https://ntrs.nasa.gov/api/openapi/) and [NASA STI API guide](https://www.sti.nasa.gov/docs/20221122_OpenAPI_Documentation.pdf). The helper, tool and tests are in the current branch; deployment and live API verification remain pending.


## 7. Frontier research intelligence and the superintelligence question — 12 December 2026

### Honest maturity assessment

ANALOG-X currently demonstrates **bounded, source-grounded Space Science Intelligence**, not AGI or artificial superintelligence. The portal's active value is its deterministic science layer, curated BM25 retrieval, structured source/metadata discovery, reproducible QA, specialist method lookups and human approval gates. The optional Mission Director/Deep-mode Worker source exists but is not activated in this release. The 15-case evaluation is a specification only: status is specification_only_not_run and evaluation_results is null, so there are no measured model scores to quote.

Current inventory: **14 registered agent roles**, **12 allow-listed Worker tool definitions in source**, **19 catalogue documents / 356 BM25 passages** in the published Pages bundle, **nine operational playbooks**, and **15 evaluation cases** awaiting answer scoring. The catalogue is the 8-document / 167-passage primary index plus the 11-document / 189-passage supplement. All **17 / 17 expected Markdown source refs** are present. Raw BM25 now retrieves **15 / 17 (88.2%)** in the top five and **17 / 17 (100%)** in the offline top ten; **13 / 15** cases have all expected sources in the top five, and all 15 do in the top ten. REVIEW-001 now finds its three expected reviewer docs at ranks 1, 2 and 5; Diviner and global README are the remaining raw top-five misses at ranks 6 and 7. The one-passage-per-source candidate returns **17 / 17 (100%)** at five on the same 15 cases, but remains unvalidated on a held-out set and not deployed. All these figures are source-document retrieval only, not citation entailment or model-answer accuracy. The Worker source supports an optional supplement merge; production Worker deployment is still skipped until Cloudflare credentials are configured.

### Independent-review evidence status — 12 December 2026

The public review protocol now explicitly distinguishes packet preparation from external evidence: 96 blinded terrain-morphology cases and 41 ATFA site-track cases are prepared packets only. No external reviewer decisions, independent binary labels or adjudicated outcomes have been received. The reviewer data-handling notice remains incomplete, so identifiable reviewer invitations and intake remain blocked until the owner-controlled custodian, contact, access and retention fields are completed. This searchable status does not convert packet preparation into external review.

### Science Library expansion — 12 December 2026

The primary index remains an 8-document / 167-passage build. The supplemental builder now adds 11 project documents / 189 passages, giving a 19-document / 356-passage static corpus in the published Pages bundle. A fail-closed validator confirms all 17 expected Markdown source references across the 15 evaluation cases are represented. The latest raw BM25 audit retrieves 15/17 expected Markdown sources in the top five (88.2%) and all 17/17 in the offline top ten (100%). The three expected reviewer documents now rank 1, 2 and 5 for REVIEW-001 after a dated packet-vs-decision status passage was added to the reviewer sources. Diviner and global README remain the two raw top-five misses (ranks 6 and 7). The experimental one-passage-per-source selector reaches 17/17 in the top five on the same cases; it is not held-out validated or deployed. These are document retrieval measurements only, not answer quality, citation entailment or independent scientific review.

The Worker source now performs an optional merge of the supplemental index to preserve compatibility with older Pages releases. However, GitHub Actions skips the Cloudflare deploy step until both `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` are configured. Consequently, the 356-passage static index is published but live production Worker use is not yet verified. Hosted LLM inference remains inactive.

See the [12 December Science Library coverage note](SCIENCE_LIBRARY_COVERAGE_EXPANSION_2026-12-12.md), [retrieval audit and failure cases](SCIENCE_LIBRARY_RETRIEVAL_AUDIT_2026-12-12.md), [BM25 audit script](../scripts/evaluate_science_library_retrieval.py), [supplemental builder](../scripts/build_science_library_supplement.py) and Pages workflow for reproducible details.

### Research programme — ordered by evidence maturity

1. **Measure the current baseline.** Execute the 15-case evaluation in deterministic-only mode first. Add 30–50 expert-authored questions with expected source IDs. Record tool-selection and argument correctness, evidence coverage, retrieval recall@5, exact URL membership, semantic citation support, unsupported-claim rate, abstention precision/recall, latency and usage. Have domain reviewers score scientific reasoning blind to mode. Do not turn a test specification into a model-accuracy claim.
2. **Validate retrieval improvements on independently authored held-out questions before adding more retrieval technology.** The latest raw BM25 source micro-recall is 41.2% / 76.5% / 88.2% / 100% at 1/3/5/10; all expected reviewer docs now appear in the top five, while Diviner and global README remain at ranks 6 and 7. The one-passage-per-source candidate reaches 100% @5 on this same 15-case specification but may overfit it and is not deployed. Obtain a reviewer-authored held-out set; measure source recall, evidence precision, semantic citation support, no-hit and abstention behaviour before deciding whether to deploy diversification or query expansion. Keep JSON/API data on structured retrieval paths. Add pgvector or reranking only if held-out evaluation shows a material improvement over the lexical baseline.
3. **Create genuinely independent scientific challenge.** Separate hypothesis generation, source retrieval, contradiction search, code/method review and uncertainty audit. Same-model role prompts remain correlated advisory views. Independence requires distinct models or qualified humans, blinding, predeclared criteria, conflict disclosure and traceable reviewer decisions. No majority vote substitutes for evidence.
4. **Add task-specific GeoAI on Earth first.** Start with one narrow exposed-surface / vegetation / water / snow-context task. Acquire compatible multi-temporal HLS data, test pinned Prithvi weights only in an isolated optional Python environment, and compare with spectral and classical baselines. Require expert labels, geographic and temporal holdouts, per-class metrics, calibration and out-of-distribution analysis. Do not transfer an Earth EO model directly to Moon or Mars.
5. **Connect research reasoning to deterministic mission planning.** Integrate declared UTC windows, SPICE/local-horizon outputs, CrewOps timelines, equipment/method readiness and explicit contingencies. The model may explain and propose alternatives; a human operator retains decision authority. No instrument, rover or spacecraft commands are permitted.
6. **Build reproducible research execution, not uncontrolled self-modification.** Run proposed analyses in a sandbox with pinned inputs, code, dependencies and compute budgets. Require tests, source citations, reproducible artifacts and human approval before merging code or publishing science outputs. No online self-training on unverified reviewer feedback.
7. **Evaluate generality before making stronger intelligence claims.** A credible future AGI/superintelligence research claim would require broad independent assessments across unfamiliar domains, long-horizon tasks, causal/scientific reasoning, reliable tool use, uncertainty calibration, contradiction handling, robust abstention, adversarial security, reproducibility and measurable performance against strong human/expert baselines. These conditions are not met today.

### Release gates

- Every generated claim is traceable to source records and their evidence maturity; retrieval relevance never upgrades evidence strength.
- Scientific predictions require held-out data and human-reviewed labels; field-validation statements require independent, instrument-linked project observations.
- Deep-mode model agreement is not independence; human review remains separate.
- Moon, Mars and Earth model domains remain separate unless a defined transfer experiment supports a specific cross-domain claim.
- No self-modifying production code, physical actuation, reviewer invitation, evidence-ledger mutation or public scientific conclusion without explicit human approval.
- Offline operation and a no-paid-fallback budget remain first-class requirements.

**Positioning:** “frontier Space Science Intelligence research” is a defensible ambition. “Superintelligence achieved”, “AGI” or “autonomous scientist” is not a present-tense product claim.