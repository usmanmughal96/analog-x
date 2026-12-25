# ERA5 independent climate-source cross-check

**Purpose:** test whether the existing NASA POWER precipitation / humidity shortlist decisions are sensitive to a second, independently produced reanalysis source.

**Published status (25 December 2026):** the main-branch workflow processed **13/13** predeclared candidate centres, with zero unresolved rows, at least 99.5% daily coverage for every metric, and a verified SHA-256 for the compressed raw response. The 13 sampled decisions contain **8 agreements and 5 disagreements**; all 13 centres use distinct native ERA5 grid cells. This remains an exploratory stratified source-sensitivity diagnostic, not accuracy or ground-truth validation.

**Repository freshness:** the approved Science Library, supplemental index, Prithvi readiness report and source-to-artifact provenance graph were regenerated from the current PR sources during CI. Their stored outputs are versioned in this branch; this update does not change any scientific result or validation status.

**Release gate:** the workflow must process all 13 predeclared candidate centres, achieve at least 99.5% daily coverage for each metric, preserve and SHA-256 verify the compressed raw API response, and retain the no-ground-truth interpretation. An incomplete response remains a CI artifact and must not be described as a completed comparison.\n\n
**Published report:** [Machine-readable summary](../data/validation/era5_climate_crosscheck.json) · [Compressed raw API response](../data/validation/era5_climate_crosscheck_raw.json.gz). The report explicitly states that the two model-based reanalysis products are not ground truth.

## Why this comparison

The current global environmental screen uses NASA POWER climatology for the original top-100 terrain candidates plus every candidate that passes the land-cover screen. NASA POWER's meteorological source grid is 0.5° latitude × 0.625° longitude, so several 5.55-km terrain windows can share the same cell. NASA POWER documents MERRA-2 / GEOS as the meteorological source family.

The comparison uses the **Copernicus ERA5** reanalysis through the Open-Meteo Historical Weather API. ERA5 is a different reanalysis family at 0.25° (~25 km), with daily precipitation, mean 2-m relative humidity and mean 2-m air temperature. The period is fixed at **1 January 2001 to 31 December 2025**, matching the 25-year period reported by the committed NASA POWER climatology response.

ERA5 is chosen rather than ERA5-Land because the cross-check needs precipitation, relative humidity and temperature from the same product; Open-Meteo's documented ERA5-Land variable table does not list precipitation. ERA5-Land is also driven by ERA5 as its atmospheric forcing, so it would not be as independent a source family for this purpose.

Official technical references:

- [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) — ERA5 resolution, daily variables, multiple-coordinate requests, coordinate selection and API response metadata.
- [Open-Meteo data sources and API documentation](https://open-meteo.com/en/docs/historical-weather-api#data-sources) — ERA5 is global at 0.25° (~25 km) and available from 1940.
- [Open-Meteo API pricing and fair-use limits](https://open-meteo.com/en/pricing) — free/open-access rate limits and metered API-call guidance.
- [NASA POWER methodology](https://power.larc.nasa.gov/docs/methodology/) — meteorological data-source methodology.
- [NASA POWER data services](https://power.larc.nasa.gov/docs/services/) — nominal meteorological grid resolution and warning against requesting the same cell repeatedly.

## Sample design

The cross-check does not request ERA5 for all 2,400 retained terrain candidates. It uses a bounded, decision-focused sample of **13 candidate-window centres**:

| Sample stratum | Moon | Mars | Total |
|---|---:|---:|---:|
| Every candidate that fails the current NASA POWER climate proxy | 4 | 1 | 5 |
| Systematically spaced controls among the NASA POWER climate-proxy passes | 4 | 4 | 8 |
| **Total** | **8** | **5** | **13** |

Passing controls are sorted by their published climate-screen rank and chosen at four midpoint-spaced indices. All current failures are included. The sample is deliberately stratified to examine source sensitivity around the existing decision boundary; it is not a random or representative sample of all 57 POWER-pass candidates.

The workflow sends **one request per candidate centre**, rather than a single multi-location URL. It stops after the first provider or transport error to avoid spending the rest of the daily free-tier allowance on repeated failures. The exact provider response body, HTTP status, request URL and explicit not-attempted rows are retained in the compressed diagnostic artifact. Each request uses:

- \`models=era5\` (not the changing \`best_match\` model selection);
- \`daily=precipitation_sum,relative_humidity_2m_mean,temperature_2m_mean\`;
- \`timezone=GMT\`, so daily aggregation boundaries are UTC;
- \`cell_selection=nearest\` and \`elevation=nan\`, so the comparison uses the nearest native ERA5 grid cell without statistical downscaling to the 90-m DEM;
- the same 2001–2025 period for every candidate.

The 13 one-location requests together are estimated at approximately **8,500 metered API-call units** using the provider's 14-day-per-location guidance, below its published 10,000-call/day free-tier limit. The script enforces a local 9,000-unit ceiling before making the request. This estimate is an API-use safeguard, not a bill or a claim about returned data volume.

## Analysis and output

For each selected centre, the workflow preserves the returned ERA5 grid-cell coordinate and its distance from the approximate DEM-window centre. It calculates the 25-year mean of daily precipitation totals (mm/day), daily mean relative humidity at 2 m (%), and daily mean air temperature at 2 m (°C). It also records each calendar year's mean values and the across-year p10 / median / p90, minimum and maximum.

The report then applies the **same heuristic** thresholds used in the NASA POWER screen to the ERA5 2001–2025 means: precipitation ≤ 1.0 mm/day and relative humidity ≤ 65%. It reports source-to-source value differences and pass/fail agreement or disagreement. It does not change the published NASA POWER screen, rerank candidates, create positive/negative analogue labels, or calculate accuracy / AUC.

Outputs:

- \`data/validation/era5_climate_crosscheck.json\` — summary, selection design, per-candidate metrics, annual summaries, grid-cell centres, missing-data accounting, same-threshold source decisions and interpretation limits.
- \`data/validation/era5_climate_crosscheck_raw.json.gz\` — compressed original multi-location API response, including the daily time series. The summary records its SHA-256.
- \`data/source_registry.json\` — explicit source state and artifact links.
- \`data/provenance/reproducibility_manifest.json\` — byte-level hashes for script, tests, documentation, source registry and generated data.
- \`data/validation/quantitative_validation.json\` — concise independent-climate-cross-check state and summary.

The GitHub Actions publication gate accepts a full result only when all 13 candidate records pass the 99.5% minimum daily coverage gate. If retrieval is incomplete, the workflow preserves the summary and compressed raw request/error payloads as a CI artifact for inspection and does **not** publish a partial result as a completed comparison.

## Interpretation limits

1. **Neither reanalysis is ground truth.** NASA POWER and ERA5 assimilate observations into model systems; source disagreement does not reveal which source is correct.
2. **Spatial support is much coarser than the terrain window.** ERA5's ~25-km cell is several times wider than a 5.55-km candidate window. Multiple candidate centres may share one cell; the report counts unique cells.
3. **The sample is stratified.** All five POWER failures are included, with only eight passing controls. Agreement/disagreement fractions must not be extrapolated to the full shortlist.
4. **The screen thresholds are heuristic.** They have not been calibrated against field observations, planetary meteorology or independent expert labels. A candidate passing two gridded climate proxies is not an analogue verdict.
5. **Climate is not surface state.** Air humidity and precipitation do not measure regolith moisture, salt crust, brines, subsurface ice, dust emission, soil bearing strength or trafficability.
6. **No candidate ranking is recalculated.** The original terrain rankings, climate screen and NASA POWER data are preserved. This is a source-sensitivity diagnostic only.
7. **No project field validation is created.** Public reanalysis data cannot fill the project's physical field-observation ledger or replace external reviewer decisions.

An independent source comparison can reduce dependence on one gridded climate product. It cannot close the outstanding independent-review, spatially blocked label, field-measurement, calibration or mission-suitability gates.
