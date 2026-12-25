# NASA Perseverance MEDA evidence pipeline

**Current status: calibrated-environment catalogue audited; a separate three-SOL derived-pressure pilot is partially processed (166,248 rows). Other sensor families and ancillary geometry remain un-ingested.**

## Why MEDA belongs in ANALOG-X

The Mars Environmental Dynamics Analyzer (MEDA) is a certified NASA Planetary Data System dataset from the Perseverance rover. The PDS Atmospheres Node describes coverage beginning 19 February 2021 and continuing, with calibrated environmental products for air temperature, pressure, relative humidity, wind, thermal infrared, and radiation/dust observations. The PDS page also describes per-detector output and quality flags where available.

The PDS collection page showed **version 17.0** on 25 December 2026, with collection product coverage from **19 February 2021 to 14 September 2026**. The MEDA instrument page describes the mission data stream as ongoing; the dates above are the observed versioned-collection snapshot, not a claim that the instrument stopped operating. The read-only PDS inventory audit completed on 25 December 2026. It retrieved a 1,142,900-byte CSV (SHA-256 `8bca4b1f984c38ff16cc7f75ef5d6be822cebbd9e90e45b2eb66a11cb3adc68f`) containing **11,429 unique product LIDs across 1,862 distinct SOLs** (SOL 1–1979). The PDS version 17.0 catalogue snapshot covers 19 February 2021 through 14 September 2026; the instrument page separately describes the mission data stream as ongoing.

Primary source: [NASA PDS Atmospheres Node — MEDA](https://pds-atmospheres.nmsu.edu/data_and_services/atmospheres_data/PERSEVERANCE/meda.html). Dataset citation: Rodriguez-Manfredi et al. (2021), *The Mars Environmental Dynamics Analyzer*, NASA Planetary Data System, DOI [10.17189/1522849](https://doi.org/10.17189/1522849).

## What the current pipeline does

The workflow retrieves the PDS4 calibrated-environment collection inventory CSV and records:

- response byte count, HTTP Last-Modified and SHA-256;
- unique product LIDs and inventory row accounting;
- product-ID counts by calibrated sensor family, including the separate engineering stream;
- the SOL coverage range and distinct-SOL count;
- deterministic, widely spaced SOL examples for a later bounded data request.

It runs offline parser tests and a read-only pull-request audit, then publishes the full metadata report at **data/planetary/meda_catalog_inventory.json** on the main-branch workflow. The verified 25 December summary is preserved at [data/planetary/meda_catalog_inventory_snapshot_2026-12-25.json](../data/planetary/meda_catalog_inventory_snapshot_2026-12-25.json).

The full calibrated collection is listed by PDS at approximately 10 GB. The inventory is much smaller, but it contains product identifiers rather than the actual measurement rows.

## Verified PDS inventory snapshot — 25 December 2026

| Catalogue family | Unique product LIDs |
|---|---:|
| Air temperature (ATS) | 1,861 |
| Pressure (PS) | 1,861 |
| Relative humidity (RHS) | 1,861 |
| Wind (WS) | 265 |
| Engineering (ENG) | 1,862 |
| Thermal infrared (TIRS) | 1,859 |
| Radiation and dust (RDS) | 1,860 |
| **Total unique LIDs** | **11,429** |

The inventory contains **1,862 distinct SOL identifiers** spanning SOL 1–1979. These counts describe product identifiers, not decoded measurements, number of valid samples, or full sensor availability on every SOL. In particular, the 265 wind product LIDs must not be interpreted as 265 continuous or independently valid wind sols; individual PDS labels, detector flags and release documentation define valid intervals.

The PDS bundle README states that wind data before SOL 36 and humidity data before SOL 63 are not reliable for science use. It also says each sensor CSV spans one Martian sol, files may have empty columns or the 9999999999 invalid sentinel, product versions are revised, and derived data should be preferred where available and valid. ANALOG-X has recorded these rules but has not yet applied them to decoded measurement rows.

The exact machine-readable snapshot preserves the PDS collection version/time window, inventory SHA-256, product-family counts, quality rules and an explicit zero for downloaded sensor files / decoded rows. See [the snapshot JSON](../data/planetary/meda_catalog_inventory_snapshot_2026-12-25.json).
## Separate derived-pressure pilot — partially processed

ANALOG-X now retrieves the derived pressure CSV and matching PDS4 XML label for SOL 661, 1322 and 1979. The bounded run decoded **166,248 rows** from three products (9,004,860 CSV/XML bytes). Label-declared filenames, file sizes and MD5 checksums were checked where provided; SHA-256 hashes, file versions, UTC intervals, local-time fields, solar-longitude bounds and source field units are recorded.

This is **separate** from the calibrated-environment catalogue inventory above: its 11,429 product LIDs remain metadata, not decoded calibrated measurements. See [MEDA pressure pilot methods and results](MEDA_PRESSURE_PILOT.md) and the [machine-readable report](../data/planetary/meda_pressure_pilot.json).

The decoded pilot revealed a quality issue worth preserving for expert review: the `PRESSURE_UNCERTAINTY` field is empty in all 166,248 rows; its PDS label field name contains a space while the CSV header uses an underscore, and its label unit is stated as `kelvin`. Two SOL 1322 pressure values equal 999,999,999 Pa, which is not the documented 9,999,999,999 missing sentinel. The values remain in the source and are flagged; the mean on that sol is consequently not a reliable central summary. The median and percentiles are reported alongside the flagged extrema. No quality flag columns or ancillary SPICE geometry are present in these derived pressure files.

## What it does not do yet

The calibrated-environment catalogue audit does **not** download or decode its per-SOL calibrated sensor files. The separate derived-pressure pilot above is partially processed, but does not decode other sensor families, join ancillary SPICE geometry, or validate Earth–Mars transfer. Product IDs and SOL counts remain metadata, not measurements.

Do not describe MEDA as global Mars weather coverage. It is a local environmental instrument suite on one rover at the Perseverance exploration site.

## Mandatory PDS sensor-quality rules

The PDS bundle README sets sensor-specific restrictions that must be enforced before any science summary:

- Exclude **relative-humidity products before Sol 63** from scientific analysis.
- Exclude **wind products before Sol 36** from scientific analysis.
- Preserve empty values as missing and retain the documented `9999999999` invalid sentinel; never coerce either to zero.
- Use derived products where the archive recommends them and their columns are valid; otherwise use calibrated products. If a derived product has empty/unreliable columns for a time range, do not silently fall back without documenting the PDS guidance.
- Preserve sensor/detector flags and product version; use the highest available version for each PDS product.
- Keep UTC, local solar time, solar longitude and ancillary geometry distinct; do not join by SOL alone where a finer time key exists.

The catalogue-audit script publishes the dated v17.0 snapshot and these rules. The separate derived-pressure pilot preserves the same missing-value policy, but its three files have no quality-flag field and do not exercise the humidity/wind exclusions. Those exclusions must be enforced when those calibrated sensor families are decoded.

## Next MEDA stage: expand sensor coverage and time/geometry context

The pressure pilot is a parser/integrity demonstration, not climatology. Before adding sensor families, predeclare the SOL/time sampling and record why each product is selected. The next phase should:

1. Preserve the current pressure sample and choose new time blocks across solar longitude, with explicit holdout sols for any future transfer hypothesis.
2. Add calibrated air-temperature and pressure products, then wind and humidity only after applying the PDS pre-SOL 36 / pre-SOL 63 exclusions; add TIRS and RDS only after their product/flag semantics are understood.
3. Verify file sizes and provider checksums; preserve exact source filenames, LIDs, software versions, calibration and detector flags.
4. Keep each detector separate until the PDS product documentation authorizes a derived aggregate. Do not silently average detectors or discard flagged readings.
5. Join ancillary geometry using documented time/geometry keys, not SOL alone. Preserve UTC, local solar time, solar longitude and rover geometry where supplied.
6. Report per-sensor coverage, missingness, flag fractions, measurement cadence and uncertainty before producing descriptive statistics.
7. Keep a held-out SOL block for any model or transfer experiment. Never tune and report on the same time windows as if they were independent.

## How it should connect to Earth evidence

The most useful future comparison is process-specific rather than a single Earth–Mars similarity score:

- MEDA wind and atmospheric context can be compared with Earth station winds and process-study forcing, with sensor heights, averaging intervals and units made explicit.
- Earth aeolian flux and surface-change studies can be used to design a measurement protocol and formulate hypotheses; they do not validate Martian sediment transport by themselves.
- Antarctic soil moisture, electrical conductivity, reflectance and chemistry can inform cold-desert field sampling design after the raw USAP files are legitimately obtained and processed.
- ERA5/POWER are broad Earth climate context. They are not substitutes for site-level station observations or MEDA rover measurements.

A cross-body analysis must declare which quantities are comparable, which are only contextual, and which cannot be transferred. It must preserve the very different spatial and temporal supports.

## Evidence-state transition

The calibrated-environment catalogue should remain metadata-only until a bounded set of calibrated science files is actually downloaded, checksummed, decoded and preserved with coverage accounting. The separate derived-pressure source may remain partially processed at its current sensor/time scope. Neither state transition creates independent Earth–Mars validation, reviewer labels, Pakistan field observations or mission-safety evidence.
