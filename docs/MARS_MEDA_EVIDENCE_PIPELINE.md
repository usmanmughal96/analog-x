# NASA Perseverance MEDA evidence pipeline

**Current status: catalogue inventory pipeline implemented; calibrated measurements not yet ingested.**

## Why MEDA belongs in ANALOG-X

The Mars Environmental Dynamics Analyzer (MEDA) is a certified NASA Planetary Data System dataset from the Perseverance rover. The PDS Atmospheres Node describes coverage beginning 19 February 2021 and continuing, with calibrated environmental products for air temperature, pressure, relative humidity, wind, thermal infrared, and radiation/dust observations. The PDS page also describes per-detector output and quality flags where available.

The PDS collection page showed **version 17.0** on 25 December 2026, with collection product coverage from **19 February 2021 to 14 September 2026**. The MEDA instrument page describes the mission data stream as ongoing; the dates above are the observed versioned-collection snapshot, not a claim that the instrument stopped operating. The current committed ANALOG-X catalogue report still records **0 product LIDs, 0 SOLs and 0 decoded measurement rows** because the inventory download has not yet succeeded.

Primary source: [NASA PDS Atmospheres Node — MEDA](https://pds-atmospheres.nmsu.edu/data_and_services/atmospheres_data/PERSEVERANCE/meda.html). Dataset citation: Rodriguez-Manfredi et al. (2021), *The Mars Environmental Dynamics Analyzer*, NASA Planetary Data System, DOI [10.17189/1522849](https://doi.org/10.17189/1522849).

## What the current pipeline does

The workflow retrieves the PDS4 calibrated-environment collection inventory CSV and records:

- response byte count, HTTP Last-Modified and SHA-256;
- unique product LIDs and inventory row accounting;
- product counts by calibrated sensor family (ATS, PS, RHS, WIND, TIRS, RDS);
- the SOL coverage range and distinct-SOL count;
- deterministic, widely spaced SOL examples for a later bounded data request.

It runs offline parser tests and a fail-closed metadata-only contract in GitHub Actions. The report is stored at **data/planetary/meda_catalog_inventory.json**.

The full calibrated collection is listed by PDS at approximately 10 GB. The inventory is much smaller, but it contains product identifiers rather than the actual measurement rows.

## What it does not do yet

The current pipeline does **not** download the calibrated per-SOL measurement CSVs, parse their values, verify individual PDS labels/checksums, decode sensor quality flags, or join ancillary SPICE geometry. The source therefore remains metadata-only. Product IDs and SOL counts are not measurements.

Do not describe MEDA as global Mars weather coverage. It is a local environmental instrument suite on one rover at the Perseverance exploration site.

## Mandatory PDS sensor-quality rules

The PDS bundle README sets sensor-specific restrictions that must be enforced before any science summary:

- Exclude **relative-humidity products before Sol 63** from scientific analysis.
- Exclude **wind products before Sol 36** from scientific analysis.
- Preserve empty values as missing and retain the documented `9999999999` invalid sentinel; never coerce either to zero.
- Use derived products where the archive recommends them and their columns are valid; otherwise use calibrated products. If a derived product has empty/unreliable columns for a time range, do not silently fall back without documenting the PDS guidance.
- Preserve sensor/detector flags and product version; use the highest available version for each PDS product.
- Keep UTC, local solar time, solar longitude and ancillary geometry distinct; do not join by SOL alone where a finer time key exists.

The catalogue-audit script now publishes the dated version 17.0 snapshot and these rules in its generated report, and the offline regression test asserts the Sol exclusions and missing-value policy. This does **not** mean the sensor measurements have been downloaded.

## Next scientific step: bounded measurement pilot

Before retrieving any sensor rows, freeze a sampling plan and record why those sols were selected. A defensible first pilot should:

1. Select a manageable number of sols spread across the available archive and, where possible, across different solar longitudes (Ls); store the selection rule before examining values.
2. Retrieve calibrated product labels and data for a small, fixed sensor set (at minimum wind, pressure, air temperature and relative humidity; add TIRS and RDS when their product/flag semantics are understood).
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

The source may advance from metadata-only to partially processed only after a bounded set of calibrated science files is actually downloaded, checksummed, decoded and preserved with coverage accounting. A claim of processed measurements requires a reproducible analyzer and tests. Neither state transition creates independent Earth–Mars validation, reviewer labels, Pakistan field observations or mission-safety evidence.
