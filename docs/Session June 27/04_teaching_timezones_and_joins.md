# Teaching: Timezones, Joins & the Sanity Check (Phase 2)

> **Concept:** Time is not a column — it is a **contract**. Wrong timezone = right-looking wrong answer.  
> **Reference code:** `scripts/build_parquet_lake.py` (STATE_LST_OFFSET_HOURS), `scripts/timezone_sanity_check.py`  
> **Artifact:** `artifacts/timezone_sanity_check.png`

---

## 1. Three clocks in this project

| Source | Clock | Storage target |
|---|---|---|
| EIA-930 | UTC | UTC |
| CEMS | Plant **Local Standard Time** (no DST) | Convert to UTC |
| NOAA (later) | LST | Align in Phase 2+ |

---

## 2. The CEMS timezone bug (most common failure)

EPA documents: CEMS hourly timestamps are **Local Standard Time year-round** — they do **not** shift for daylight saving.

**Wrong:**

```python
ts.dt.tz_localize("America/Los_Angeles")  # DST-aware — WRONG for CEMS
```

**Right:**

```python
from datetime import timezone, timedelta
lst = timezone(timedelta(hours=-8))  # PST fixed for California
local_aware = local_naive.dt.tz_localize(lst)
utc = local_aware.dt.tz_convert("UTC")
```

During Pacific **Daylight** Time, local civil time is UTC-7, but CEMS still uses UTC-8 wall clock. Using DST-aware tz shifts summer emissions by **one hour**.

---

## 3. Hour convention: 1–24 vs 0–23

| Format | Meaning | Normalization |
|---|---|---|
| 1–24 | Hour-ending | Subtract 1 → hour-beginning |
| 0–23 | Hour-beginning | Keep |

Our 2023 CA CSV uses **0–23**. The build script auto-detects via `if h.max() == 24`.

---

## 4. The timezone sanity check

**Purpose:** Visual unit test that CEMS and EIA align in UTC.

```bash
uv run python scripts/timezone_sanity_check.py
```

**Method:**

1. Pick highest-output CA gas plant in 2023  
2. Plot plant `gross_load_mw` vs CISO total `NG` for one summer day  
3. Peaks should align on UTC axis (both driven by afternoon/evening load)  

**Interpretation:**

- Peaks align → LST→UTC likely correct  
- ~8 hour shift → missing conversion or wrong offset  
- ~1 hour shift in summer only → used DST-aware tz  

See generated chart: `artifacts/timezone_sanity_check.png`

---

## 5. Join design for `joined_hourly`

```sql
FROM eia930_hourly e
LEFT JOIN (
    SELECT timestamp_utc, SUM(co2_tonnes) ...
    FROM cems_plant_hourly WHERE state = 'CA'
    GROUP BY timestamp_utc
) c USING (timestamp_utc, ba_code)
```

**Why LEFT JOIN:** Keep every EIA hour even if CEMS sum is null (rare at BA level).

**Why aggregate CEMS first:** EIA is BA-hour; CEMS is plant-hour — must collapse to one timestamp key.

**Assumption:** All CA CEMS plants in CISO footprint for headline (Option C in solution notebook). Rare non-CISO CA plants are a documented limitation.

---

## 6. Carbon intensity at join time

```sql
co2_tonnes * 1000.0 / total_generation_mwh AS carbon_intensity_kg_per_mwh
```

- Numerator: measured fossil CO₂ (CEMS)  
- Denominator: all fuels from EIA-930 (includes zero-carbon)  

Non-fossil generation dilutes intensity — correct for **average** intensity.

---

## 7. Real provisional numbers (before normalization)

| Year | Mean CI (kg/MWh) | Total CO₂ (Mt) |
|---|---|---|
| 2023 | 191.2 | 33.2 |
| 2024 | 157.5 | 29.9 |

↓ ~18% CI year-over-year. Phase 3 EDA will celebrate this; Phase 4 may partially unwind it after hydro/weather context. **That tension is pedagogical.**

---

## 8. Instructor talking points

1. Draw timeline: same physical hour in UTC vs PST vs CEMS-LST  
2. Show `timezone_sanity_check.png` before any trend chart  
3. Ask: "If join is off by 1 hour, would annual CI change much?" (Maybe not much — which is why this bug hides)  
4. Ask: "Why is the sanity check a *plot* not a correlation?" (Human eye catches shape; correlation can lie with shifts)  

---

## 9. Integration log entry (required)

| Join | Keys | Assumption | If wrong |
|---|---|---|---|
| CEMS → BA-hour | `timestamp_utc` | CA plants ≈ CISO | Misassigned emissions |
| EIA ↔ CEMS | `timestamp_utc` | LST offset -8 fixed | Systematic hour shift |
| Intensity | CO₂ / total gen | EIA gen = denominator | BTM solar invisible |

Full log: [05_integration_log.md](05_integration_log.md)

---

## References

- EPA data quirks: <https://www.epa.gov/airmarkets/data-quirks-tips>  
- Pandas time zones: <https://pandas.pydata.org/docs/user_guide/timeseries.html#time-zone-handling>
