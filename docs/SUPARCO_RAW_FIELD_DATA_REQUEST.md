# SUPARCO raw field-data request register

**Purpose:** request the underlying, machine-readable records needed to independently validate ANALOG-X's Pakistan candidate sites and to distinguish genuine in-situ measurements from satellite-derived maps or portal summaries.

**Status:** prepared for formal submission; no raw measurement files or permissions have been received through this request document. This is not evidence that SUPARCO has approved data reuse or site visits.

## Requested datasets

| SUPARCO portal / programme | Requested raw records | Minimum metadata needed | Why ANALOG-X needs them |
|---|---|---|---|
| Glacier / GGP | Ice-core sample register and measured profiles; Biafo GPR raw traces and interpreted horizons; debris-thickness transects at Barpu/Hoper; GNSS survey points; repeat glacier surface measurements | Sample/transect ID, WGS84 coordinates and accuracy, UTC date/time, instrument make/model/serial, acquisition settings, calibration, processing version, units, uncertainty, field notes, QA and data licence | Independent checks of ice/debris properties and repeatable field protocols; no field values are assumed from the photo captions |
| Forestry / Forest Carbon Stock project | Plot-level tree, shrub, herb and litter measurements; DBH/species/height/biomass tables; field/lab outputs used in the carbon model | Plot/sample ID, coordinates and datum, sample date, species nomenclature, plot dimensions, measurement method, instrument and calibration, allometric equations, lab protocol, QA, uncertainty, training/validation split, error matrix and licence | Understand how SUPARCO's documented 2019–2021 field campaign was measured and validated. The public APSCO/SUPARCO summaries confirm field sampling occurred but do not expose the underlying numeric plot table |
| EMIS / Environmental mobile laboratory | Raw mobile-lab and fixed-station pollutant observations; hourly PM2.5 reference data used in the SMOG bulletin; any station-level EMIS readings behind the 2,363-feature WFS product | Station ID, instrument and serial, pollutant, units, averaging interval, timestamp with timezone, coordinates, method, calibration/maintenance, QA flag, detection limit, uncertainty, source-owner attribution and licence | Establish whether portal points originate from direct instruments or are modelled/aggregated products. Do not infer this from capability descriptions or the point geometry alone |
| Geo-Waterways | Hydrometric stage/flow series, flood-depth observations, repeat DGPS bank/shoreline transects, cross-sections, erosion/deposition measurements, asset-condition inspection records and source metadata for flood/exposed-settlement/embankment layers | Gauge/station or transect ID, coordinates/accuracy, UTC timestamp, water level/discharge units, cross-section datum, instrument, method, calibration, survey date, flood-event identifier, uncertainty, asset condition and licence | Test river/flood exposure maps against independent observations and establish the date/accuracy/current status of mapped bunds. Downloaded PBF tiles are map features, not field gauge readings |
| Coastal Dynamics | Tide-gauge and water-level series, beach/shoreline DGPS transects, sediment samples, salinity/SST/chlorophyll field samples, subsidence benchmarks and validation points for shoreline products | Station/sample ID, coordinates, UTC date/time, tide datum, instrument/method, units, calibration, uncertainty, repeat interval, lab protocol, imagery/processing version and licence | Ground-check shoreline change and coastal products rather than treating satellite summaries as field observations |
| GeoForestry | Full feature/raster service metadata and any forest inventory/reference plots underlying 2019/2025 cover, species, biomass and disturbance maps | Layer ID and schema, source imagery/acquisition dates, classification algorithm/version, plot/sample table, training/validation split, confusion matrix, positional accuracy, uncertainty and licence | Explain mapped forest statistics and validate classification. The current public stats API does not contain raw inventory plots or classifier QA |

## Requested access format

Please provide, where available:

1. Original CSV/XLSX/GeoPackage/GeoJSON/NetCDF/GeoTIFF or instrument-native files, not only JPEG/PDF screenshots or web-map tiles.
2. A data dictionary and CRS/datum definition.
3. Field and laboratory protocols, instrument calibration/maintenance records and QA flags.
4. Sampling design, inclusion/exclusion rules, no-data codes and uncertainty/error calculations.
5. Survey/acquisition dates and any version or processing history.
6. Written terms for scientific reuse, attribution, redistribution, derived products and publication.
7. A contact point for technical questions and, if a site campaign is possible, the applicable research permission, land access, safety and security requirements.

A redacted or aggregated extract is still useful if exact station locations or sensitive information cannot be released. Please state what has been redacted and whether the original can be inspected by an authorised reviewer.

## Proposed response template

> **Subject:** Request for machine-readable field observations and metadata for research validation
>
> Dear SUPARCO / Space Applications Center for Climate Sciences team,
>
> We are developing ANALOG-X, an evidence-first Earth–Moon–Mars analog research and field-operations platform. We have reviewed the publicly available EMIS, GeoForestry, Glacier, Geo-Waterways and Coastal portals and have archived selected public summaries and map-tile samples with their limitations.
>
> We would like to request access to the underlying machine-readable field observations and metadata listed in this register, particularly the glacier ice-core/GPR/debris surveys, forest-carbon plot measurements, mobile-laboratory/reference-station observations, hydrometric and riverbank survey records, and coastal field-validation datasets.
>
> We are seeking original data files, data dictionaries, coordinates/CRS, UTC observation dates, instrument and method metadata, calibration/QA, uncertainty, processing history and permitted-use terms. We are not assuming that every listed dataset is publicly releasable; redacted samples or a supervised review would also help.
>
> Please advise the appropriate data custodian, formal application route, citation requirements, permitted scientific uses and any research/site-access approvals required.
>
> Regards,
>
> ANALOG-X research team

## Intake acceptance rule for ANALOG-X

A returned file is not automatically a field observation. Before importing a row into `data/field_validation/observations.json`, confirm:

- It is an actual observation, not a satellite-derived map class, interpolated/model estimate, chart digitisation or capability description.
- It has a stable station/sample/transect identifier, coordinates and CRS, UTC timestamp, method/instrument, units, and quality/calibration metadata.
- Its uncertainty or an explicit reason for unavailable uncertainty is recorded.
- The source, custodian, licence/permission, original-file checksum and processing steps are traceable.
- Its location and domain are relevant to the claim being tested. Air-quality rows do not validate geology, and glacier field measurements do not validate rover traction.

Until those conditions are met, register the material as `reference_only`, `metadata_only` or `partially_processed`, as appropriate. Never manufacture coordinates, dates, sample values or expert approvals to fill a gap.
