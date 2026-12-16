# ANALOG-X JEPA Space-Observation Lab

**Research status:** architecture and QUBO interface designed; no JEPA weights, paired SAR/optical training chips, model embeddings, predictions or model-performance results are currently present in ANALOG-X.

## Executive recommendation

Use JEPA first for **uncertainty-aware, cross-modal Earth-observation retrieval and next-observation planning**. Start with paired Sentinel-1 SAR and Sentinel-2 optical observations for the four existing Pakistan study windows; add terrain/DEM context only after its spatial support and registration are explicit. Train or adapt a JEPA encoder to predict masked or future *latent representations*, then estimate which additional observation is expected to reduce uncertainty most. Pass only independently evaluated expected-information-gain (EIG) values into the existing campaign QUBO. Compare exact enumeration and hard-constrained MILP first, then local QAOA on the identical finite objective.

This gives the project a coherent data → predictive AI → quantum optimisation chain:

1. **Space data:** registered SAR, multispectral optical, terrain and acquisition metadata.
2. **JEPA:** learn useful latent representations and predict masked or future latent states.
3. **Uncertainty / value of information:** quantify where the model is uncertain and which new acquisition could resolve it.
4. **Quantum mission design:** select a constrained portfolio of observations with QUBO, exact and MILP baselines, and optional QAOA.
5. **Human review:** approve the proposed acquisition or field experiment; the model never authorises travel, access or mission operations.

JEPA does not replace the geospatial pipeline, a calibrated physical model, expert decisions or mission safety review.

## Why this is the best fit

The present ANALOG-X GeoAI inventory contains four provenance-preserving *single-scene* Sentinel-2 L2A feature profiles. Each profile contains 30 distribution summaries and QA fields; it does not contain raw multi-band image chips or a multi-date sequence. The four profiles are from four different environments and acquisition dates. They must not be treated as four time steps for one site.

The project currently has no registered Sentinel-1/Sentinel-2 paired image set, no HLS four-date chip manifest, no JEPA checkpoint, no trained model, and no calibrated model prediction. The correct next step is therefore a data and evaluation contract—not synthetic embeddings or an unsupported "AI analogue score".

**Initial task:** given an optical scene, retrieve the same or semantically related Earth scene in SAR, and predict the latent representation of a missing/next observation. Use the predicted uncertainty and EIG to propose the *next data acquisition* (for example, a SAR revisit when optical coverage is cloud-obscured, or an optical follow-up to inspect a SAR-identified surface change).

This task is Earth-observation context for mission rehearsal. It is not a Moon/Mars classifier, mineral detector, brine detector, ice-resource estimator or candidate-site truth label.

## Research audit: what is relevant

The supplied [awesome-JEPA collection](https://github.com/AI-in-Transportation-Lab/awesome-jepa) is a useful discovery index. Its 15 December 2026 README snapshot lists 446 papers and includes remote-sensing, hybrid quantum, astronomical time-series and aerial-robotics work. It is a living bibliography, not a peer-review venue or an independent validation source. The following primary papers should anchor ANALOG-X's design.

| Work | Published status / focus | How ANALOG-X should use it |
|---|---|---|
| [X-JEPA](https://doi.org/10.1109/WACV61042.2026.00424) | WACV 2026; cross-modal remote-sensing retrieval across SAR/optical and RGB/Sentinel benchmarks. | Primary retrieval design reference for S1↔S2 scene correspondence. |
| [CR-JEPA](https://www.bmva.org/bmvc/2026/proceedings/papers/paper_00040.html) | BMVC 2026 proceedings; cross-modal prediction with separate same-modal and cross-modal retrieval heads. | Compare one-head vs separate cross-modal retrieval; keep same-sensor and cross-sensor evaluation distinct. |
| [UA-JEPA](https://doi.org/10.1016/j.patrec.2026.08.007) | Pattern Recognition Letters, October 2026; probabilistic latent prediction and uncertainty-aware remote-sensing retrieval. | Best design cue for per-patch uncertainty and conservative abstention when clouds, shadows or mixed pixels make the target hard to predict. |
| [RS-JEPA](https://arxiv.org/abs/2611.14496) | November 2026 arXiv preprint; compact scan-path views for cross-sensor retrieval. | Candidate lightweight baseline. Its paper still trains with co-registered pairs and reports limited sensor/region evaluation; do not assume transfer to Pakistan or planetary imagery. |
| [HQ-JEPA](https://arxiv.org/abs/2605.31068) | May 2026 arXiv preprint; pairs Sentinel-1/2 with JEPA prediction, cross-modal alignment, SIGReg and a SWAP-test/Fidelity Quantum Similarity loss. | Direct future ablation for quantum similarity during *representation learning*. Treat as a research proposal until independently reproduced on the project data. |
| [Quantum-JEPA](https://arxiv.org/abs/2610.27921) | October 2026 arXiv preprint; conditional quantum circuit Born prior samples latent actions for alternative future representations; reports QPU inference on non-geospatial benchmarks. | Long-term test for probabilistic latent futures. Its D3IL / MovingMNIST / HEP18 results do not establish remote-sensing performance. |
| [Domain-Informed Multi-View JEPA for Astronomical Light Curves](https://arxiv.org/abs/2606.28446) | June 2026 arXiv preprint; handles irregularly sampled light curves, measurement error and multi-view representations. | Relevant to astronomy/mission time-series research and irregular observation cadence, not a model for surface imagery. |
| [SkyJEPA](https://arxiv.org/abs/2606.23444) | June 2026 arXiv preprint; latent world model for quadrotor dynamics and sim-to-real control. | Future inspiration for aerial/UGV dynamics and CrewOps research, not Earth/Moon/Mars surface classification. |

### Important distinctions

- **JEPA:** predicts target representations in latent space instead of reconstructing every input pixel.
- **X-JEPA / CR-JEPA / RS-JEPA / UA-JEPA:** relevant remote-sensing architectures; they have different objectives, datasets and evaluation contracts.
- **HQ-JEPA:** proposes a quantum fidelity term inside a cross-modal JEPA representation objective.
- **Quantum-JEPA:** uses a quantum circuit Born prior to sample latent actions and possible futures.
- **ANALOG-X QAOA:** is a separate discrete optimisation component that can select observations once valid EIG estimates are available.

Do not call the existing QAOA portfolio optimiser "Quantum-JEPA". Do not claim HQ-JEPA or Quantum-JEPA has been reproduced by ANALOG-X. Do not interpret the papers' benchmark metrics as expected ANALOG-X accuracy.

## Proposed architecture

### A. Input and pairing contract

The first dataset should be paired Sentinel-1 SAR and Sentinel-2 L2A for the *same* AOI, with an explicit temporal pairing window and a common spatial reference. Preserve, at minimum:

- source product IDs, acquisition UTC, processing level, platform, orbit and incidence geometry;
- S1 VV/VH (or the exact available polarization set), calibration and terrain-correction metadata;
- S2 reflectance bands, scale factors, cloud/shadow/snow masks and QA;
- CRS, grid transform, pixel size, valid-pixel mask, co-registration error and overlap fraction;
- license/reuse statement, raw-object SHA-256, preprocessing version and source-to-chip lineage.

Never pair merely because two image bounding boxes intersect. Require AOI intersection, valid-pixel overlap, time separation and co-registration checks. Preserve modality-specific masks; do not fill invalid pixels with plausible-looking values.

A temporal extension should contain at least four chronologically ordered acquisitions per AOI (or another sequence length justified by the selected model). Do not manufacture missing dates by duplicating images or interpolating unobserved pixels. Record irregular time gaps explicitly.

### B. JEPA learning objective

Use modality-specific encoders for SAR and optical patches, a shared latent prediction space, a context encoder, an EMA/teacher target encoder, and a predictor that estimates masked or future target latents from visible context. Train without pixel reconstruction as the primary objective. Compare:

1. same-modality temporal JEPA;
2. cross-modal S1↔S2 JEPA (X-JEPA / CR-JEPA-style);
3. uncertainty-aware predictive heads (UA-JEPA-style);
4. a transparent non-JEPA baseline such as CROMA / SatMAE / a classical image-retrieval baseline.

The first deliverable is a retrieval/representation model. A downstream classification or segmentation claim requires its own labels, heads, baselines and held-out evaluation.

### C. Predictive uncertainty and expected information gain

A deterministic JEPA embedding distance is not automatically a calibrated probability or uncertainty estimate. Use an explicitly tested probabilistic head, independently trained ensemble, or another justified uncertainty estimator. Calibrate it on spatially and temporally held-out data. Track out-of-distribution inputs separately.

For a proposed next acquisition a, define expected information gain as the expected reduction in posterior uncertainty about a *declared research target*, for example:

**EIG(a) = H(Z | D) − E[y_a][H(Z | D, y_a)]**

where Z is the declared latent research quantity and D is the evidence available before acquisition. State the target, entropy units, estimator, sampling approximation and uncertainty interval. This is an acquisition utility, not an analogue-suitability score.

Do not generate EIG from the current four Sentinel-2 percentile summaries. They are not pixel chips or time-series inputs.

### D. Quantum planning integration

The QUBO objective now has an optional, zero-default information-gain reward. A separate quantum/jepa_observation_bridge.py validates an inference bundle before attaching expected_information_gain_nats to candidate records.

The bridge fails closed unless the bundle includes:
- a completed, pinned model run and SHA-256 model/input-manifest provenance;
- exact candidate IDs and one finite EIG / uncertainty interval per candidate;
- passed spatial and temporal holdout checks;
- passed uncertainty calibration and out-of-distribution checks;
- independent model review approval; and
- an in-domain result for each candidate.

The QUBO then optimises the same site-count, budget and mission-objective constraints, with a human-selected EIG weight. Exact enumeration and hard-constrained MILP must use the identical enriched input before QAOA is compared. The bridge is implemented, but **no current JEPA prediction bundle passes these gates**, so no EIG values are being inserted into the live Pakistan campaign example.

### E. Separate quantum research directions

Two future experiments should remain separate:

1. **HQ-JEPA-style fidelity loss:** test whether a small quantum fidelity term contributes useful cross-modal alignment beyond a fully matched classical loss. Begin with simulator-only ablations, then matched QPU runs only if a suitable account and device budget are available.
2. **Quantum-JEPA-style Born prior:** test whether a conditional circuit improves the calibrated diversity of possible latent futures over matched classical priors. Begin on a non-mission benchmark, then only consider remote-sensing transfer if the classical JEPA model and dataset gates pass.

Neither replaces the existing QAOA planner. They answer different research questions. No speedup or quantum advantage should be claimed without a controlled, fair benchmark.

## Evaluation plan

Freeze geographic holdouts by site/region, not random adjacent patches. Freeze temporal holdouts by acquisition period. Prevent leakage of a paired image across training and test through different tile IDs, overlapping chips or scene-derived metadata.

| Evaluation | Required measures |
|---|---|
| Cross-modal retrieval | S1→S2 and S2→S1 Recall@K, mAP / F1@K, same-sensor controls, co-registered-pair-excluded results |
| Temporal prediction | latent prediction error by lead time, uncertainty interval coverage, performance vs observation gap |
| Calibration | NLL / proper scoring rule, reliability diagram, interval coverage and sharpness |
| OOD / robustness | cloud, shadow, snow/ice, incidence angle, season, region, sensor/platform and missing-modality slices |
| Downstream tasks | per-class precision/recall, F1 and IoU only where independent labels exist |
| Acquisition planning | EIG calibration, realised uncertainty reduction, cost-normalised gain and exact/MILP/QAOA matched objective gaps |

The held-out benchmark must be declared before tuning. Report all failed runs, missing observations, excluded pairs and calibration failures. A strong retrieval score is not proof of mineral recognition, resource detection, transferability or field safety.

## Current ANALOG-X readiness

The machine-readable audit is data/ai/jepa_readiness.json and is rebuilt by scripts/build_jepa_readiness.py.

| Gate | Current state |
|---|---|
| Four Pakistan Sentinel-2 profile summaries | Present |
| Raw, model-ready paired Sentinel-1/Sentinel-2 chips | Missing |
| Four-date per-site HLS/SAR-optical sequence manifest | Missing |
| Co-registration and common-grid QA manifest | Missing |
| JEPA checkpoint / pinned revision / weights checksum | Missing |
| JEPA inference runner / embeddings | Missing |
| Calibrated predictive uncertainty / EIG bundle | Missing |
| Geographic + temporal holdout report | Missing |
| Independent model review | Missing |
| Fail-closed EIG→QUBO bridge | Implemented; no eligible prediction bundle |
| QPU JEPA experiment | Not run |

**Release state:** architecture, research references, readiness audit, QUBO information-gain field and fail-closed bridge are implemented. Model training, inference, prediction, independent evaluation and QPU experiments are not.

## Reproduction

From the repository root:

~~~bash
python scripts/build_jepa_readiness.py
python scripts/build_jepa_readiness.py --check
python -m unittest tests.test_jepa_observation_bridge -v
python -m unittest tests.test_field_campaign_qubo -v
~~~

Only after a real prediction bundle has passed the full evaluation and review contract:

~~~bash
python quantum/jepa_observation_bridge.py \
  --input quantum/examples/pakistan_field_campaign.json \
  --predictions /path/to/validated_jepa_prediction_bundle.json \
  --information-gain-weight 1.0 \
  --output /tmp/pakistan_campaign_with_jepa_voi.json

python quantum/field_campaign_qubo.py \
  --input /tmp/pakistan_campaign_with_jepa_voi.json \
  --output /tmp/pakistan_campaign_with_jepa_voi_qubo.json
~~~

The example command is intentionally gated; no prediction file is shipped or fabricated.

## Primary references

- Choudhury et al., [X-JEPA (WACV 2026)](https://doi.org/10.1109/WACV61042.2026.00424).
- Hossain et al., [CR-JEPA (BMVC 2026)](https://www.bmva.org/bmvc/2026/proceedings/papers/paper_00040.html).
- Junghare & Banerjee, [UA-JEPA (Pattern Recognition Letters, October 2026)](https://doi.org/10.1016/j.patrec.2026.08.007).
- Rachamalla et al., [RS-JEPA (arXiv:2611.14496)](https://arxiv.org/abs/2611.14496).
- Hossain et al., [HQ-JEPA (arXiv:2605.31068)](https://arxiv.org/abs/2605.31068).
- Liu et al., [Quantum-JEPA (arXiv:2610.27921)](https://arxiv.org/abs/2610.27921).
- Rui, [Domain-Informed Multi-View JEPA for Astronomical Light Curves (arXiv:2606.28446)](https://arxiv.org/abs/2606.28446).
- Rao et al., [SkyJEPA (arXiv:2606.23444)](https://arxiv.org/abs/2606.23444).
- [Awesome JEPA bibliography](https://github.com/AI-in-Transportation-Lab/awesome-jepa) (discovery index; not a peer-review venue).
