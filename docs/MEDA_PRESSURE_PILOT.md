# NASA MEDA derived-pressure ingestion pilot

**Current evidence state: partially processed.** This pilot decodes actual NASA PDS derived-pressure records, not merely collection metadata.

## Scope and method

The first bounded sample uses three widely spaced, preselected sols: **661, 1322 and 1979**. For each, ANALOG-X downloads only the derived pressure CSV and its matching PDS4 XML label, checks the label-declared file name and byte size, verifies the label MD5 when present, and records SHA-256 checksums for both files. Original CSVs and labels are retained as a 30-day GitHub Actions artifact; only summary metadata is committed to the repository.

The derived product is chosen because the PDS MEDA page says derived products are the recommended level when available, including pressure where multiple detectors are combined into a unique magnitude. Sources: [NASA PDS MEDA](https://pds-atmospheres.nmsu.edu/data_and_services/atmospheres_data/PERSEVERANCE/meda.html), [MEDA bundle README](https://atmos.nmsu.edu/PDS/data/PDS4/Mars2020/mars2020_meda/readme.txt), and Rodriguez-Manfredi et al. (2021), [DOI 10.17189/1522849](https://doi.org/10.17189/1522849).

## First decoded sample

The first live run decoded **166,248 rows** across the three pressure products, from approximately **9.0 MB** of CSV and XML data:

| SOL | UTC interval from PDS label | Solar longitude (start–stop) | Rows | Median pressure | P05–P95 |
|---:|---|---:|---:|---:|
| 661 | 29–30 Dec 2022 | 1.458°–1.968° | 68,175 | 728.13 Pa | 706.17–743.22 Pa |
| 1322 | 7–8 Nov 2024 | 357.553°–358.059° | 48,152 | 696.31 Pa | 681.20–708.53 Pa |
| 1979 | 13–14 Sep 2026 | 351.514°–352.040° | 49,921 | 685.53 Pa | 673.07–700.87 Pa |

These are descriptive summaries of three individual sols, not a Mars seasonal/climatological result. A direct cross-SOL comparison is not interpreted as a trend: local time, season/solar longitude, sampling schedules and instrument context have not been normalized.

## Quality findings retained in the record

- The PDS README documents **9999999999** as an invalid sentinel and says empty columns can mean unavailable measurements. The parser preserves blanks and counts this exact sentinel separately.
- SOL 1322 contains **two pressure values of 999999999 Pa**. These do not equal the documented 9999999999 sentinel. They are flagged as unexplained extreme values, retained in the source data and reported for PDS specialist review; they are not silently converted to missing or removed.
- The `PRESSURE_UNCERTAINTY` field is empty in all three products (166,248 missing values). The PDS4 label calls the field `PRESSURE UNCERTAINTY` and declares `kelvin`; the parser now normalizes only the label-field name to match the CSV header `PRESSURE_UNCERTAINTY`, while preserving the declared unit verbatim. This unit is unexpected for pressure uncertainty and requires PDS specialist clarification. ANALOG-X does not substitute calibrated values because the PDS README explicitly warns against fallback where a derived column is present but empty/unreliable.
- These derived pressure CSVs have no quality-flag field. No flag is inferred from the absence of one. The SCLK column is a spacecraft-clock counter, so large SCLK values are not classified as pressure extremes.
- SCLK, LMST and LTST are preserved. They are not converted into UTC or joined to SPICE/rover geometry in this phase.

## Reproduction

```bash
python -m py_compile scripts/ingest_meda_pressure_pilot.py
python -m unittest tests.test_meda_pressure_pilot -v
python scripts/ingest_meda_pressure_pilot.py \
  --output data/planetary/meda_pressure_pilot.json \
  --raw-dir /tmp/meda-pressure-pilot-raw
```

The [machine-readable report](../data/planetary/meda_pressure_pilot.json) records product LIDs, label versions, exact source URLs, SHA-256/MD5, label-declared file sizes, time bounds, source units, missing values and flagged extremes. The workflow preserves original source files as a short-lived artifact so the repository does not grow by 9 MB on every scheduled run.

## What this does not establish

- The sample is not random or statistically representative of Mars meteorology.
- Ancillary SPICE geometry, local solar time alignment, rover pose/location and wind/temperature/radiation records are not joined.
- Pressure does not measure regolith moisture, sediment flux, soil bearing capacity, trafficability or resource availability.
- No Earth–Mars transfer rule, candidate ranking, independent review label, Pakistan field observation, rover safety or mission-readiness claim is created.

The next MEDA phase should add only one further sensor family at a time, first inspecting its PDS label/SIS semantics and quality rules, and then joining ancillary geometry using explicit time keys rather than SOL alone.
