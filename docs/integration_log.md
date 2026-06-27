# Integration Log — CISO / CA / 2023–2024

> Phase 2 build. Reproducible end-to-end from the raw downloads via the three
> scripts listed under **Repro commands**. Numbers below are this build's actual
> outputs, validated against `capstone_helpers.load_joined_hourly()`.

---

## Scope

| Parameter | Value |
|---|---|
| Balancing Authority | CISO |
| State (CEMS) | CA |
| Years | 2023, 2024 |
| Data vintage | Downloaded 2026-06-27 via `scripts/download_data.py` |
| Headline output | `data/processed/joined_hourly.parquet` |

---

## Source → processed mapping

| Raw | Processed | Transform | Rows |
|---|---|---|---|
| `eia930/CISO_2023.csv` | `eia930/CISO_2023.parquet` | long→wide pivot on `fueltype`, UTC index | 8,761 hours |
| `eia930/CISO_2024.csv` | `eia930/CISO_2024.parquet` | long→wide pivot on `fueltype`, UTC index | 8,761 hours |
| `cems/emissions-hourly-2023-ca.csv` | `cems/plant_hourly_ca_2023.parquet` | unit→plant aggregate, LST(UTC-8)→UTC | 954,840 plant-hours |
| `cems/emissions-hourly-2024-ca.csv` | `cems/plant_hourly_ca_2024.parquet` | unit→plant aggregate, LST(UTC-8)→UTC | 948,672 plant-hours |

`lake.duckdb` exposes two views over these globs: `eia930_hourly`,
`cems_plant_hourly`.

---

## Source schemas (as received)

**EIA-930** (long): `period` (UTC), `respondent` (BA code), `fueltype`
(COL, NG, NUC, OIL, OTH, SUN, WAT, WND), `value` (MWh). One row per
BA × fuel × hour.

**EPA CEMS** (unit-hour): `State`, `Facility ID`, `Unit ID`, `Date`, `Hour`
(0–23, hour-beginning), `Gross Load (MW)`, `CO2 Mass (short tons)`,
`Heat Input (mmBtu)`, plus pollutant/measure-indicator columns we drop. One row
per emitting unit × hour, timestamped in **plant Local Standard Time (no DST)**.

---

## Key assumptions

| # | Assumption | Rationale | Failure mode |
|---|---|---|---|
| 1 | CEMS hour = 0–23 hour-beginning | Profiled in Phase 1; 2023/24 CA files use 0–23 | Off-by-one hour if a file used 1–24 (build auto-detects `max==24`) |
| 2 | CA Local Standard Time = UTC-8 fixed, year-round | EPA CEMS convention (no DST shift) | DST-aware tz would shift summer emissions 1 h earlier |
| 3 | All CA CEMS plants ≈ CISO footprint | CISO covers most of CA | CISO emissions slightly overstated (LADWP/BANC plants included) |
| 4 | EIA total generation = intensity denominator | Standard average-intensity definition | Behind-the-meter solar invisible → intensity biased |
| 5 | Fuel categories stable 2023–2024 | No battery-split / OTH redefinition in window | Trend break if OTH semantics change |
| 6 | Null CO₂ at BA-hour = no fossil match, not lost data | LEFT JOIN keeps the EIA hour | Hours with zero total gen yield NULL intensity (10 rows) |

---

## Join specification

**Built by:** `scripts/build_joined_hourly.py` → `data/processed/joined_hourly.parquet`

```sql
-- 1. Aggregate CEMS plant-hours up to a CISO BA-hour
WITH ba_emissions AS (
    SELECT timestamp_utc, 'CISO' AS ba_code,
           SUM(co2_tonnes) AS co2_tonnes,
           SUM(gross_load_mw) AS fossil_load_mw,
           COUNT(DISTINCT facility_id) AS n_plants
    FROM cems_plant_hourly WHERE state = 'CA'
    GROUP BY timestamp_utc
),
-- 2. Dedup the Jan-1 00:00 UTC boundary hour shared by both year files
eia_dedup AS (
    SELECT * FROM eia930_hourly
    QUALIFY ROW_NUMBER() OVER (PARTITION BY timestamp_utc, ba_code ORDER BY timestamp_utc) = 1
)
SELECT e.*, c.co2_tonnes, c.fossil_load_mw, ...
FROM eia_dedup e
LEFT JOIN ba_emissions c USING (timestamp_utc, ba_code)
WHERE e.ba_code = 'CISO';
```

**Intensity formula (computed at integration time):**

```
carbon_intensity_kg_per_mwh = co2_tonnes * 1000 / total_generation_mwh
total_generation_mwh = COALESCE(COL,0)+NG+NUC+OIL+OTH+SUN+WAT+WND
```

Numerator = measured fossil CO₂ (CEMS). Denominator = all EIA-930 generation
(includes zero-carbon). This is **average**, not marginal, intensity.

---

## Validation results

| Check | Result |
|---|---|
| EIA-930 hours 2023 | 8,761 (8,760 expected + 1 boundary hour) |
| EIA-930 hours 2024 | 8,761 (leap year, 8,784 expected — partial-year API window) |
| CEMS plant-hours 2023 / 2024 | 954,840 / 948,672 |
| Boundary-hour dedup | 1 duplicate `(timestamp_utc, ba_code)` removed |
| Joined rows | 17,521 (all unique timestamps, max 1 row/hour) |
| Null carbon-intensity rows | 10 — zero total generation or no CEMS match; investigate in Phase 3 |
| Timezone sanity chart | `docs/Session June 27/artifacts/timezone_sanity_check.png` — CEMS plant load and CISO NG peak in the same UTC window (not 8 h off) |

---

## Provisional annual metrics (NOT final findings)

| Year | Mean CI (kg CO₂/MWh) | CO₂ (Mt) | Hours |
|---|---|---|---|
| 2023 | 191.23 | 33.22 | 8,760 |
| 2024 | 157.53 | 29.88 | 8,761 |

≈ 18 % year-over-year drop in average carbon intensity. **Allowed as a Phase 3
hypothesis only.** Phase 4 tests whether hydro/weather variability explains part
of it before anything is published.

---

## Decision Point 4 — ambiguous state→BA assignment

For CISO + CA the rollup is a clean `WHERE state = 'CA'`: California is
effectively one balancing authority's footprint for headline purposes. The
documented limitation is that a few CA plants belong to other BAs (LADWP, BANC),
so CISO emissions are marginally overstated. A multi-state BA (PJM, MISO, SPP)
would require a real BA↔state footprint map and pro-rata allocation — out of
scope for v1.

---

## Known limitations (for the director)

1. **Production-based, state-proxy** — not flow-traced consumption accounting.
2. **No weather normalization yet** — year-over-year CI still includes hydro luck.
3. **No gas-price decomposition yet** — dispatch effects not separated.
4. **Average, not marginal, emissions** — marginal intensity deferred.
5. **EIA-860 ↔ CEMS crosswalk not used** — plant-level BA assignment is a Phase 2+ extension.

---

## Repro commands

```bash
uv run python scripts/download_data.py --year 2023 --year 2024 --ba CISO --state CA
uv run python scripts/build_parquet_lake.py --years 2023 2024 --bas CISO --states CA
uv run python scripts/timezone_sanity_check.py
uv run python scripts/build_joined_hourly.py
```
