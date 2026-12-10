# IBM/NASA Prithvi Foundation Models — ANALOG-X readiness

**State: model catalogue available; inference is not yet enabled.** The repository does not currently contain compatible HLS four-frame image tensors, task-specific expert labels, a spatial/temporal holdout manifest or a verified local model runner. No Prithvi checkpoint has been downloaded and no prediction has been produced.

## Model families and sensible ANALOG-X use

| Family | Domain and data | Potential role | Not a valid use |
|---|---|---|---|
| Prithvi-EO-2.0 | Earth observation; NASA HLS V2, 30 m | Earth-side exposed-surface, vegetation, water/snow context and segmentation research | Moon/Mars classification, mineralogy, brine or resource confirmation |
| Prithvi-WxC-1.0 | Earth weather/climate; 160-variable MERRA-2 fields | Later Earth climate-regime reconstruction and campaign-context research | Lunar/Martian weather forecasting, local station data replacement or NASA POWER substitution |

Official model cards:
- [IBM/NASA geospatial model collection](https://huggingface.co/ibm-nasa-geospatial)
- [Prithvi-EO-2.0 tiny-TL](https://huggingface.co/ibm-nasa-geospatial/Prithvi-EO-2.0-tiny-TL)
- [Prithvi-EO-2.0 100M-TL](https://huggingface.co/ibm-nasa-geospatial/Prithvi-EO-2.0-100M-TL)
- [Prithvi-EO-2.0 300M-TL](https://huggingface.co/ibm-nasa-geospatial/Prithvi-EO-2.0-300M-TL)
- [Prithvi-WxC base](https://huggingface.co/ibm-nasa-geospatial/Prithvi-WxC-1.0-2300M)
- [Prithvi-WxC rollout](https://huggingface.co/ibm-nasa-geospatial/Prithvi-WxC-1.0-2300M-rollout)

Prithvi-EO-2.0 was pretrained at Jülich with HLS V2 at 30 m granularity, 4.2 million samples and six bands (Blue, Green, Red, Narrow NIR, SWIR 1, SWIR 2). The temporal/location configuration uses four chronological observations from the same location, six channels per frame, and 224×224 pixel inputs. The tiny model has 5 million parameters; its Hugging Face model card declares Apache-2.0, and the listed checkpoint is 129 MB (144 MB repository total at the current review). This is a reasonable first pipeline smoke-test option. The 100M-TL model card also declares Apache-2.0 and is the recommended first substantive backbone comparison after data and label gates are met. The 300M/600M variants are later benchmark choices.

Important: the EO models are masked-autoencoder pretrained backbones. A segmentation/classification task still needs a compatible downstream head, task-specific labels, preprocessing and held-out evaluation. Loading an encoder does not produce an exposed-playa, mineral or ice classifier automatically.

Prithvi-WxC is a 2.3-billion-parameter, 160-variable MERRA-2 model. The base model card declares CDLA-Permissive-2.0 and takes two atmospheric-state timestamps to generate one timestamp; the rollout model card declares Apache-2.0 and is tuned for six-hour autoregressive rollout. The listed WxC checkpoint is approximately 28.4 GB. That is a separate optional GPU/HPC experiment, not a Cloudflare Worker or browser deployment. ANALOG-X currently has NASA POWER climatology and CMR catalogue records, not model-ready 160-variable MERRA-2 tensors.

## Recommended staged experiment

1. Ingest four chronological HLS V2 observations for each selected Earth AOI on a consistent 30 m grid. Keep B02–B07 reflectance, scaling, cloud/shadow/snow masks, CRS, geolocation, acquisition UTC, HLS product IDs and SHA-256 provenance.
2. Use the tiny-TL model only to test input shape, normalization, checkpoint loading and one held-out Earth chip. Do not publish task metrics from this smoke test.
3. Define one narrow Earth-only task (for example exposed playa / vegetation / water / snow context) and obtain independent expert-reviewed task labels. The current reviewer analog packet is not an automatic land-cover segmentation dataset.
4. Establish spectral-index and classical ML baselines before training a downstream Prithvi head.
5. Use spatial/geographic and temporal holdouts, reporting per-class precision/recall, F1, IoU for segmentation, calibration and out-of-distribution errors. Keep nearby or genetically related image windows within the same partition.
6. Only then compare the 100M-TL backbone. Add larger models only if the measured baseline and compute budget justify them.

## Runtime boundaries

- Keep the Cloudflare Worker for LLM orchestration and compact model-metadata lookup, not PyTorch/TerraTorch or multi-gigabyte weights.
- Keep model inference in an optional isolated Python research runner on a local/hosted GPU. Pin software versions, model revision and checkpoint SHA-256.
- If the model, HLS inputs or GPU are missing, report `not_run` or `model_unavailable`. Never replace a missing prediction with a simulated one.
- Synthetic tensors may test UI contracts only and must be visibly marked simulated.
- Do not pass the current Sentinel-2 20 m percentile JSON or RGB browse images into Prithvi as if they were model input.
- Never claim Prithvi validates Moon/Mars analogs. Any Earth-derived model features remain Earth-side context, not planetary truth.

## Machine-readable readiness

Run:

```bash
python scripts/build_foundation_model_readiness.py
python scripts/build_foundation_model_readiness.py --check
```

The output is `data/ai/foundation_model_readiness.json` and is checked against the actual model registry, source registry, Sentinel-2 site inventory, label inventory and committed repository paths. At present, HLS four-frame chips, MERRA-2 science tensors, task-specific labels, model weights, inference and performance results are all absent.