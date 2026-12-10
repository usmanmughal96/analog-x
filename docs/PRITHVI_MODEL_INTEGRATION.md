# IBM / NASA Prithvi integration plan

**Status:** 15 public model entries and 8 dataset entries catalogued; no model checkpoint downloaded, no inference or training run.

## What is in the organisation

The public [ibm-nasa-geospatial Hugging Face organisation](https://huggingface.co/ibm-nasa-geospatial) exposes a family of Prithvi Earth-observation models and Prithvi-WxC weather/climate models. The portal catalogues the 15 model entries and 8 dataset entries visible in the organisation listing at the time of review. The machine-readable record is [`huggingface_model_catalog.json`](../data/geoai/huggingface_model_catalog.json).

### Best fits for ANALOG-X

| Model family / checkpoint | Possible ANALOG-X use | Current decision |
|---|---|---|
| Prithvi-EO-2.0 tiny-TL | Low-resource embedding/input-pipeline smoke test | First experiment candidate after HLS chips exist |
| Prithvi-EO-2.0 100M-TL | Earth-observation representation for a narrow Earth task | Baseline-sized research checkpoint |
| Prithvi-EO-2.0 300M-TL | Temporal/geolocation-aware Earth-observation representation | Main research candidate after input and label gates |
| Prithvi-EO-2.0 300M-TL Sen1Floods11 | Flood/water segmentation | Only for a distinct Earth flood/water task |
| Prithvi-EO-2.0 300M BurnScars | Burn-scar mapping | Only for a distinct fire/burn-scar task |
| Prithvi-WxC 2.3B family | Earth atmosphere / weather-climate research | Separate branch; defer until MERRA-2 tensor and compute contract is defined |

The large 600M/2.3B checkpoints should not be installed into the production FastAPI service, the Cloudflare Worker or GitHub Pages pipeline. The 2.3B WxC family is not a local lunar/Mars thermal predictor. Fine-tuned flood and burn-scar checkpoints should not be treated as generic land-cover or playa classifiers.

## Why the existing Pakistan profiles cannot be fed directly to Prithvi

The current four Pakistan spectral-profile files contain scene-level percentile summaries for six derived indices (NDVI, NDSI, BSI, SWIR1/SWIR2, Red/Blue and NDMI) on 20 m analysis grids. Those summaries do not contain the model's expected image tensor.

For the selected EO-2.0 temporal model path, the declared HLS input contract is:
- four chronological temporal frames;
- six bands per frame, in order: B02, B03, B04, B05, B06, B07;
- 224 × 224 spatial chips;
- nominal 30 m HLS support;
- explicit reflectance scaling, cloud/shadow/snow QA, nodata treatment and temporal/spatial alignment.

The empty [HLS stack manifest template](../data/geoai/prithvi_hls_stack_manifest.template.json) and its [validator](../scripts/validate_prithvi_hls_manifest.py) enforce this contract. They do not download data or model weights.

## Recommended first science task

Choose one narrowly defined Earth-observation task only after independent labels and data rights are available. Plausible choices:
1. exposed playa / bare-ground versus vegetation, water and snow context;
2. debris-covered glacier surface context;
3. a flood/water task using the purpose-built Sen1Floods11 checkpoint.

Do not combine these into a generic “analog probability” score. A model result must be tied to the task label definition, exact imagery, scene dates and spatial footprint.

## Required pipeline

1. Obtain approved NASA HLS source chips with all six bands, four time steps, product IDs, acquisition timestamps, QA masks, CRS, exact grid, and scale/offset.
2. Run rights and reuse review for the source data and model checkpoint revision.
3. Pin the model revision and model configuration. Record model card, weights hash, preprocessing code revision and environment.
4. Preserve raw HLS assets and checksums. Do not store large checkpoint weights in the Git repository.
5. Establish spectral-index thresholds and a classical baseline before deep learning.
6. Obtain independent expert-reviewed labels. Analog Scouts annotations remain provisional until adjudicated and rights-cleared.
7. Split by spatial/geologic block and time. Never allow adjacent chips or same scene pixels to leak between training and held-out evaluation.
8. Report class-specific precision, recall, F1 and IoU where appropriate, calibration, uncertainty, OOD errors and per-region failure cases.

## What a successful preflight means

A valid manifest means the declared input metadata matches the configured tensor contract. It does not mean the imagery was correctly interpreted, the model is accurate, the task labels are valid or the model can identify mineralogy, subsurface ice, brine or planetary equivalence.

The pipeline must remain optional/offline. No paid hosted endpoint, automatic model download in CI or silent paid fallback is enabled in this workstream. Actual inference requires a suitable local/offline runtime and sufficient memory/compute. The production portal should show the model catalogue and readiness state; heavy model execution belongs in a separately pinned research environment.
