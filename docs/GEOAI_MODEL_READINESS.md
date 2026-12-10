# ANALOG-X GeoAI / Analog Vision readiness

**Status:** reproducible Sentinel-2 feature pack prepared; no deep-learning model has been loaded, trained or evaluated.

## 1. What is implemented in this workstream

`data/geoai/feature_pack.json` is built from the four existing Pakistan Sentinel-2 L2A spectral-profile records:

- Chagai small playas
- Hamun-i-Mashkel
- Koh-i-Sultan
- Hispar Glacier

It preserves 30 percentile features per site: p02, p25, median, p75 and p98 for NDVI, NDSI, BSI, SWIR1/SWIR2 ratio, Red/Blue ratio and NDMI. It also records the scene identifier and acquisition time, provider, MGRS tile, processing baseline, 20 m analysis grid, CRS, valid pixels, masks, SCL snow/ice fraction, attribution and the Git blob SHA-1 of each source profile.

The builder is deterministic:

```bash
python scripts/build_geoai_feature_pack.py
python scripts/build_geoai_feature_pack.py --check
```

The pack is feature provenance and QA context only. It does not identify mineralogy, brine, subsurface ice, geological units, glacier boundaries, or planetary equivalence. The four sites are different environments with different acquisition times, footprints and QA context; their rows are not a controlled common-time series.

## 2. Candidate foundation model: Prithvi-EO-2.0-300M-TL

The IBM/NASA/Jülich Prithvi-EO-2.0 family is a credible Earth-observation foundation-model candidate. The selected 300M-TL model card reports Apache-2.0 and exposes a TerraTorch loading path. The published configuration specifies four temporal frames, six input channels per frame, 224×224 input size and bands B02, B03, B04, B05, B06 and B07. The model file is approximately 1.34 GB.

Sources:
- [NASA-IMPACT Prithvi-EO-2.0 repository](https://github.com/NASA-IMPACT/Prithvi-EO-2.0)
- [Prithvi-EO-2.0-300M-TL model card](https://huggingface.co/ibm-nasa-geospatial/Prithvi-EO-2.0-300M-TL)
- [Published model configuration](https://huggingface.co/ibm-nasa-geospatial/Prithvi-EO-2.0-300M-TL/blob/main/config.json)
- [Prithvi-EO-2.0 paper](https://arxiv.org/abs/2412.02732)

This model is trained for Earth observation; it is not a Moon or Mars classifier. Its published HLS-based inputs are not interchangeable with the current feature pack's scene-level Sentinel-2 index percentiles.

## 3. Why the current images are not ready for direct Prithvi inference

The existing profile files contain derived statistics on a 20 m common grid, not six-band image chips. They currently do not provide the four-frame, 30 m HLS time-series tensor and complete per-pixel QA/metadata expected by the published Prithvi configuration.

The model card's large checkpoint and PyTorch/TerraTorch dependency stack should not be installed into the production FastAPI service or GitHub Pages pipeline. A later model experiment should be isolated in an optional offline research environment, with a pinned model revision and checksum, a fixed preprocessing pipeline, and no automatic paid inference path.

## 4. Proposed research experiment

Start with one narrow Earth-only question, not a generic “AI analog score”. Suitable candidates are exposed playa / vegetation / water context or debris-covered glacier surface segmentation.

1. Establish the source imagery contract first: approved HLS or compatible Sentinel-2 chips, exact bands, reflectance scaling, grid, CRS, acquisition dates, cloud/shadow QA and license.
2. Define a human-reviewed annotation protocol. Analog Scouts exports are provisional annotations; they are not yet expert labels or an ML training dataset.
3. Prepare a small manifest of approved raster chips and labels only after independent review. Keep the labels, image checksums and reviewer provenance separately versioned.
4. Run a simple baseline first: fixed spectral-index thresholds and a classical method such as Random Forest or logistic regression. Report it before any foundation-model fine-tuning.
5. Evaluate with geographic and temporal holdouts; no random pixel split from the same AOI across train and test. Report per-class precision/recall, F1, IoU where appropriate, calibration/uncertainty and out-of-distribution failures.
6. Compare Prithvi embeddings or fine-tuning only when the input contract and label volume are sufficient. Keep the Earth task distinct from any Moon/Mars processing.

## 5. Current readiness gates

| Gate | Current state |
|---|---|
| Four source profiles with checksums | Present |
| Reproducible normalized feature pack | Implemented |
| Six-band HLS raster-chip manifest | Missing |
| Four-frame temporal tensor per approved sample | Missing |
| Training imagery rights review | Not completed for a model dataset |
| Independent expert labels | None |
| Spatially blocked train/validation/test split | Not prepared |
| Classical baseline evaluation | Not run |
| Prithvi weights downloaded | No |
| Prithvi inference / fine-tuning | Not run |

**Interpretation:** this workstream has moved from scattered spectral JSON files to a stable, provenance-preserving GeoAI input inventory. It is a readiness milestone, not a trained model or accuracy result.
