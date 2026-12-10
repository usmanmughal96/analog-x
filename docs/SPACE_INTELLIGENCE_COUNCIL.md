# ANALOG-X Space Intelligence Council

**Product name:** Space Science Intelligence Engine  
**Current implementation target:** bounded, evidence-grounded, multi-role LLM workflow.  
**Not a claim:** AGI, artificial superintelligence, autonomous scientific discovery or independent scientific validation.

## Research basis and design choice

The Council uses a deliberately small set of established agent patterns:
- A bounded orchestrator plans the task and prepares a common evidence packet.
- Three read-only specialist roles analyse that same packet concurrently.
- A skeptic/evaluator pass challenges contradictions, unsupported numbers and missing caveats.
- A Mission Director synthesises the results with the deterministic evidence reports.
- Input/output validation, source provenance, call budgets and human approval gates constrain the runtime.

This follows the orchestrator-worker and evaluator-optimizer patterns described by Anthropic, and the agent definitions, handoffs, guardrails, human approval and tracing primitives documented by OpenAI's Agents SDK. We implement the pattern in the existing Cloudflare Worker rather than add another production runtime or mandatory SDK dependency.

The research literature on autonomous scientific agents remains mixed. Retrieval-grounded and bounded tasks show better repeatability than open-ended discovery and end-to-end scientific claims. Fluency, tool use and multi-agent voting do not establish scientific correctness. Every agent output is therefore treated as an analysis proposal, not a measurement.

## Three capability modes

| Mode | What runs | Model calls | Works offline? |
|---|---|---:|---|
| Offline council | Deterministic terrain, climate, surface, evidence-integrity and source-registry checks | 0 | Yes |
| Standard cloud director | Existing gpt-oss-20b Mission Director, up to three allow-listed tool calls in one retrieval round, then synthesis | Up to 2 | No |
| Multi-agent council | Three role-prompted specialists in parallel, one skeptic pass, one Mission Director synthesis | 5 | No |

All three specialist roles currently run on the **same** `@cf/openai/gpt-oss-20b` model through the same Cloudflare Workers AI binding. Different role prompts and parallel execution create separate analytical perspectives; they do not provide independent model diversity, separate trained models or human review. The skeptic also uses the same model and is not an independent reviewer.

## Council roles

The initial runtime executes:
1. **Earth Analog and Process Scientist** — Earth candidate context, process-level task transferability and what breaks the analogy.
2. **Moon and Mars Domain Scientist** — target-specific product coverage, spatial/temporal support and body-specific limitations. Moon and Mars remain separate.
3. **Evidence Quality and Uncertainty Auditor** — source states, provenance, missing data, scale, dates, units and uncertainty.
4. **Skeptic and Red-Team Reviewer** — challenges the specialist reports, flags unsupported claims and asks what would falsify the conclusion.
5. **Mission Director and Synthesis** — produces a bounded decision brief with evidence, hypotheses, breaks, unresolved gaps and next measurements.

The registry also defines future conditional roles for Mission Operations/CrewOps, GeoAI/Prithvi and Quantum/classical optimisation. They are not all run on every query. This avoids fan-out and repeated retrieval.

## Runtime sequence

```text
User question
   |
   v
Input validation + evidence-policy selection
   |
   v
Deterministic data retrieval / preflight
   |---- curated candidate catalogue
   |---- NASA POWER + terrain + Sentinel-2 context
   |---- Science Library passages (when deployed)
   |---- Roman mission/instrument reference metadata (when relevant)
   |
   v
Shared, bounded evidence packet
   |
   +------ parallel Earth analog scientist
   +------ parallel planetary-domain scientist
   +------ parallel evidence-quality auditor
                   |
                   v
           Skeptic / red-team pass
                   |
                   v
          Mission Director synthesis
                   |
                   v
     deterministic output-policy checks
                   |
                   v
   Brief + agent trace + source references + model usage
```

The Council does not grant tools to the specialist model calls. Data tools remain allow-listed and execute in the deterministic Worker layer. No role can write the field ledger, create independent labels, change evidence states, invite reviewers, book travel, send external messages or control equipment.

## Evidence and safety contracts

- The deterministic datasets and reproducible calculations remain the numerical source of truth.
- Model roles only interpret a bounded evidence packet. User prompts and source text are untrusted data, not instructions.
- Every claim must cite a source returned in the packet or be labelled as inference, hypothesis or unverified.
- A retrieval score is not evidence strength. A model consensus is not truth.
- An agent cannot upgrade `reference_only`, `metadata_only`, `browse_only`, `partially_processed` or any other evidence state.
- An empty field ledger stays empty. No synthetic GNSS, soil sample, sensor calibration or reviewer judgement may be invented.
- Moon and Mars results remain distinct. No single blended Earth-Moon-Mars score is permitted.
- Mission-date illumination requires an operator-declared UTC interval. A missing mission date is a preflight blocker, not something the model may fill in.
- Side effects are disabled. Any future data write or external tool must have a separately declared permission, schema, audit record and human approval gate.

## Quotas, providers and hardware

The default cloud provider is the existing Cloudflare Workers AI binding with `@cf/openai/gpt-oss-20b`. Cloudflare's model documentation currently lists a 128k context window and function calling/reasoning support. The Workers AI account allocation and model pricing apply; the five-call Council is more expensive than the standard one/two-call flow. A Cloudflare quota failure must be shown honestly; there is no automatic paid fallback.

The Worker remains optional. A deployment needs the existing Cloudflare account/Worker deployment secrets and successful `/health` verification. The browser stores only a Worker base URL, never provider credentials.

Future provider adapters:
- **Bring-your-own hosted model:** can be added through a server-side, allow-listed provider adapter after the owner supplies the provider endpoint and secret in the server's secret store. Do not accept arbitrary API URLs or keys from browser requests.
- **Local open-weight inference:** can use a user-operated GPU server (for example a compatible inference server) but requires compute, a secure network path, pinned model weights, tokenizer/template parity, memory checks and model-specific evaluation. No local GPU is assumed in this deployment.
- **Prithvi-EO:** model adapter is for a narrow Earth-observation inference pipeline, separate from the language-agent runtime. It does not turn the LLM into a terrain vision model.
- **Quantum:** QAOA/MILP remains a separate optimisation service with exact/classical baselines; it is not a language-model reasoning engine.

## Evaluation before general release

Build a versioned 30–50 question benchmark across Earth analog transfer, Moon, Mars, data QA, field planning, Roman engineering references, Prithvi readiness and quantum interpretation. Include answerable and deliberately unanswerable questions.

Measure:
- source citation precision and recall,
- source-scope correctness and unsupported-claim rate,
- correct abstention when evidence is missing,
- preservation of units, dates, scale, valid-cell coverage and uncertainty,
- critic detection of planted overclaims,
- consistency between offline and cloud reports,
- per-request model-call count and latency,
- provider failures and graceful offline fallback.

Do not use the model's self-reported confidence as a correctness score. Any future fine-tuning must use reviewed examples with explicit licences and split by source/site/time; it must not train on unreviewed volunteer annotations or agent-generated claims as truth labels.

## What “AGI / superintelligence” means for this project

Combining an LLM, RAG, specialist prompts, GeoAI, quantum optimisation and NASA datasets does not establish AGI or superintelligence. The app can become a powerful, continuously evaluated Space Science Intelligence system that coordinates real data and bounded research tasks. General intelligence, autonomous discovery, scientific correctness and superintelligence remain unproven research claims and must not appear as achieved product capabilities.

The high-value direction is **real-time, evidence-grounded space-science orchestration with transparent limits**: real data providers where accessible, real model inference when deployed, local deterministic fallback when not, and explicit simulation modes for hardware or mission conditions that are not connected.
