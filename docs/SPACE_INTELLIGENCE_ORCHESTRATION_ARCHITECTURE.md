# ANALOG-X Space Intelligence Orchestration Architecture

**Implementation status (12 December 2026):** deterministic specialists, source-grounded retrieval, research registries and portal disclosures are implemented in repository source. The hosted Worker/LLM path is intentionally inactive in this release; the available portal capability is deterministic/offline. PR #107 is the current consolidation branch.

## 1. What this system is

ANALOG-X is being developed as a source-grounded **Space Science Intelligence platform**. It combines deterministic science services, a curated retrieval layer, tool-using language-model reasoning, optional role-specialist LLM reviews, foundation-model capability metadata, field-method planning and explicit human-review gates.

It is not AGI or artificial superintelligence. The software does not possess general human-level competence, self-directed scientific agency, physical autonomy or validated understanding of every scientific domain. A high-quality agent workflow is not proof of those capabilities.

### Current architecture

| Layer | Implementation | Evidence boundary |
|---|---|---|
| Science data | NASA POWER; Copernicus DEM; MOLA/LOLA; Sentinel-2; Diviner; USGS source bundles; curated Pakistan candidates | Source-specific resolution, coverage, QA and age are carried through; metadata and browse-only data are not treated as processed science arrays |
| Deterministic specialists | Terrain morphology, climate/campaign, surface/process and evidence-integrity reports | These are code-defined analyses, not four separately trained AI models |
| Science Library | Static, versioned BM25 index (166 passages across eight project documents) | Lexical relevance is retrieval order, not evidence strength; no vector index or external literature corpus is present |
| Model capability advisor | IBM/NASA Prithvi model registry | Compares domain/input/compute requirements only; does not download weights or run inference |
| Field operations planner | Existing field equipment/method matrix | Planning requirements only; no project field observations or samples are created |
| Roman knowledge lookup | 22 commit-pinned engineering references | Reference-only observatory engineering context; not Moon/Mars terrain or field-instrument calibration |
| Mission Director | Cloudflare Workers AI, `@cf/openai/gpt-oss-20b`, allow-listed tools | Optional hosted inference; no API key is exposed to the browser |
| Citation audit | Deterministic evidence URL membership check | Detects URLs absent from the evidence bundle; does not prove semantic support or source correctness |
| Human review | Blind terrain and ATFA review instruments; private multi-rater intake | No external decisions or independent binary labels are present until qualified people submit them |

The Worker source defines 12 allow-listed tool definitions: the original nine science/research tools plus `search_planetary_archive` (NASA PDS context-to-collection discovery), `search_usgs_planetary_ard` (USGS Astrogeology ARD STAC collection/item metadata), and `search_nasa_ntrs` (NASA STI/NTRS citation and abstract metadata). The source allows one tool-call round with at most three tool calls. Archive and NTRS discovery are metadata-only; they do not download, calibrate or assess planetary products, or ingest full-text reports. Hosted inference is not active in this release.

### Current capability inventory

- **14 registered roles** in the machine-readable agent registry; several are deterministic advisers or human-review roles rather than separately trained models.
- **Nine operational playbooks** in the portal; their status describes implementation, not NASA readiness or certification.
- **15 unscored evaluation cases** in the Space Intelligence evaluation specification; no model results or accuracy scores are recorded.
- **No foundation-model inference**, supervised GeoAI training, IBM QPU job, independent external labels or project physical field observations are currently demonstrated.
- Deep mode's three advisory calls use the same hosted model. They are not an independent model council or substitute for external expert review.

## 2. Standard and Deep modes

### Standard mode

- One initial Mission Director model call.
- At most one tool-call round with at most three allow-listed calls.
- One final synthesis call when the model requests tools.
- Maximum: two hosted model calls per request.

### Deep mode

Deep mode creates three role-specific LLM sub-agent tasks and dispatches them concurrently with `Promise.all`:

1. **Terrain and transferability challenger** checks spatial support, terrain evidence, reference comparability and process-transfer breaks.
2. **Campaign and field science planner** checks campaign context and the measurements/calibration needed next. It must not claim fieldwork occurred.
3. **Adversarial evidence reviewer** tries to falsify the proposed conclusion and lists unsupported claims, missing sources, contradictory evidence and human-review needs.

The same hosted model is used for all three role prompts. They are not separate foundation models, separate organisations or independent human experts. Their outputs are advisory and are passed to the Mission Director for reconciliation. The Mission Director may then make its initial tool-selection call and one final synthesis call.

- Three concurrent advisory calls.
- One initial Mission Director call.
- At most one final synthesis call.
- Maximum: five hosted model calls per request.
- Maximum: three tool calls in one round.
- Maximum: five candidate IDs.

Each sub-agent can fail independently. A failed or empty response is preserved as a failed/empty status; it is not replaced by fabricated output. The run manifest records the mode, actual model-call count, configured ceiling and whether all three advisory calls completed.

Deep mode consumes more of the account's model allocation. It is optional, not the default. Cloudflare Workers AI's published free allocation is limited and account-wide; requests may be throttled or fail when exhausted. There is no silent paid fallback.

## 3. Run manifest and evidence audit

Each completed cloud analysis returns a run manifest containing:
- run ID and timestamps,
- workflow version, model and provider,
- target, objective, evidence mode and orchestration mode,
- candidate count,
- execution phases and whether the three Deep-mode agents completed,
- maximum and actual model/tool calls,
- explicit non-execution of mission commands, field instruments, reviewer invitations, science-label creation, publication and QPU jobs.

The citation audit extracts URLs from the final model response and compares them with URLs present in the deterministic reports and tool trace. It can identify an unmatched URL and flag it for human review. It **cannot** establish that a URL supports the sentence next to it, that a web page is scientifically correct, or that a model-generated inference is valid. That requires source inspection and domain review.

Run manifests are returned to the caller; they are not silently written to the public repository or a third-party telemetry store.

## 4. IBM/NASA Prithvi integration

The model catalogue contains Prithvi-EO 2.0 and Prithvi-WxC 1.0 entries from the IBM/NASA geospatial collection.

### Prithvi-EO 2.0

The EO family is pretrained on NASA HLS V2 Earth-observation data. The published common contract for the relevant EO 2.0 temporal/location variants uses four chronological images from the same location, six bands (Blue, Green, Red, Narrow NIR, SWIR 1, SWIR 2), and 224×224 input chips on the HLS 30 m grid.

The current Pakistan profiles contain single-scene Sentinel-2 L2A spectral-index percentiles on a 20 m common analysis grid. They are **not** Prithvi image tensors and must not be passed directly to the model. No checkpoint has been downloaded, no inference has been run and no supervised training labels are currently available.

Recommended first experiment:
1. Acquire four suitably spaced HLS V2 timestamps per approved Earth AOI, with reproducible reflectance scaling, band order, cloud/shadow/snow masks, projection and geolocation.
2. Define one narrow Earth-only task, such as exposed playa / vegetation / water context, with expert-reviewed labels.
3. Establish spectral-index and classical baselines before a Prithvi feature-extraction/fine-tuning comparison.
4. Use geographic and temporal holdouts, not random adjacent pixels. Report per-class precision/recall, F1, IoU where appropriate, calibration and out-of-distribution failures.
5. Record the exact model revision, configuration, weight checksum, license, preprocessing and runtime.

The 100M temporal/location model is the preferred first compatibility experiment after the input and labels exist. Larger 300M/600M checkpoints are later comparisons, not browser or Worker deployments. Task-tuned flood/burn-scar/crop models may contribute only to their named Earth-side context tasks, not mineralogy or planetary analogue validation.

### Prithvi-WxC 1.0

WxC uses NASA MERRA-2 weather/climate fields and is a much larger 2.3B-parameter family. It is a candidate for Earth weather/climate representation and campaign-context research after reproducing its preprocessing, temporal contract and evaluation. It is not a Moon or Mars weather predictor, and it does not replace NASA POWER climatology or station observations.

### Runtime requirements

The production Worker and browser do not load PyTorch, TerraTorch or multi-gigabyte model weights. Foundation-model inference belongs in an isolated, optional Python research runner on local or hosted GPU infrastructure with pinned dependencies and a controlled artifact cache. A free GPU session may be suitable for experiments if available, but availability and quotas are external and must be verified at run time. If the runtime or checkpoint is unavailable, the portal must report `not_run` or `model_unavailable`; it must not display a simulated prediction as a real model output.

## 5. Roman Space Telescope technical information

The Roman reference catalogue pins 22 selected Observatory, Wide Field Instrument and Coronagraph sources to upstream commit `14a9b0c98b0da723d0f2e4c6277956183c1fdd06`, release 1.6.0. The new search tool is useful for:
- mission/observatory and spacecraft-parameter references,
- Earth-Sun L2 orbit/OEM examples and ephemeris conventions,
- roll-angle, solar geometry and pointing context,
- slew/settle planning patterns,
- WFI detector response, PSF, filter and calibration concepts,
- Coronagraph operating-mode and detector documentation.

Every result is explicitly `reference_only`. Roman is a separate astronomical observatory. Its L2 ephemerides are not lunar/Mars trajectories; its detector curves are not field spectrometer calibration; its thermal background is not surface temperature. Numerical values must not be transplanted to another spacecraft or surface instrument without a separately justified engineering model.

## 6. What is needed to make the hosted system real-time

The public Pages site can call a live Worker only after the project owner:
1. creates/uses a Cloudflare account and selects the intended Workers AI account,
2. adds `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` as repository Actions secrets,
3. runs the deployment workflow and verifies the Worker deployment step actually ran (not just dry-run),
4. copies the confirmed Worker base URL into Agent Bay and runs CONNECT & TEST,
5. verifies `GET /health` reports AI enabled and performs a controlled `POST /analyze`.

The latest recorded deployment workflow had empty credentials and skipped the real deploy step. Therefore the Worker source is implemented, but the hosted LLM should not be described as live until those steps succeed. Do not paste Cloudflare secrets into the browser, a public issue or repository files.

Live NASA POWER/Planetary Computer coordinate scouting is a separate data retrieval service. It does not imply live access to every instrument or a real-time stream from the Moon/Mars.

## 7. Evaluation before wider release

Build a fixed 30–50 question evaluation set across:
- Moon/Mars target separation,
- terrain spatial support and coverage,
- Diviner censoring/uncertainty,
- CTX/MOLA datum and offset limitations,
- Sentinel-2 versus HLS input compatibility,
- field measurement and calibration requirements,
- mission-date/illumination limitations,
- Roman engineering-reference boundaries,
- conflicting sources and missing evidence,
- adversarial instructions embedded in retrieved content.

Measure retrieval recall@5, source URL membership, exact source attribution, tool-selection correctness, appropriate abstention, unsupported-claim rate, conflict preservation and regression stability across Standard/Deep modes. Have qualified reviewers score semantic citation support and scientific correctness blind to system mode. Model agreement is not ground truth.

## 8. Human and physical action boundary

The agents may suggest measurements and prepare checklists. They may not:
- command a rover, lander, spacecraft, instrument, robot or physical device;
- trigger equipment, field collection, procurement or travel;
- invite or contact reviewers on the maintainer's behalf;
- generate scientific positive/negative labels or change evidence status automatically;
- publish derived science conclusions without provenance/QA review;
- make landing, crew, safety or mission-approval decisions.

A future instrument integration must use an explicit authenticated adapter, typed command allow-list, simulator/hardware separation, dry-run and hardware interlocks, operator confirmation, immutable action log, emergency stop and mission authority review. The current platform is a research decision-support application, not a flight-control system.

## 9. Research references

- [NASA-IMPACT Prithvi-EO-2.0 repository](https://github.com/NASA-IMPACT/Prithvi-EO-2.0)
- [IBM/NASA geospatial model collection](https://huggingface.co/ibm-nasa-geospatial)
- [Prithvi-WxC model collection](https://huggingface.co/ibm-nasa-geospatial)
- [Roman technical information repository](https://github.com/RomanSpaceTelescope/roman-technical-information)
- [Anthropic: Building effective agents](https://www.anthropic.com/research/building-effective-agents)
- [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/)
- [NIST AI Risk Management Framework — Generative AI Profile](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf)

**Release terminology:** “bounded, source-grounded Space Science Intelligence” is an appropriate description. “AGI achieved”, “superintelligent science” or “autonomous mission scientist” is not supported by the current evidence.
