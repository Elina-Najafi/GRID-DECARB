# Integration Log — CISO / CA / 2023–2024 (Real Data)

> Completed after Phase 2 build on 2026-06-27. This is the template students fill in `student/phase2_integration_and_sql.ipynb`.

---

## Scope

| Parameter | Value |
|---|---|
| BA | CISO |
| State | CA |
| Years | 2023, 2024 |
| Data vintage | Downloaded 2026-06-27 via `scripts/download_data.py` |

---

## Source → processed mapping

| Raw | Processed | Transform | Rows (approx) |
|---|---|---|---|
| `eia930/CISO_2023.csv` | `eia930/CISO_2023.parquet` | long→wide, UTC | 8,761 hours |
| `eia930/CISO_2024.csv` | `eia930/CISO_2024.parquet` | long→wide, UTC | 8,761 hours |
| `cems/emissions-hourly-2023-ca.csv` | `cems/plant_hourly_ca_2023.parquet` | unit→plant, LST→UTC | 954,840 plant-hours |
| `cems/emissions-hourly-2024-ca.csv` | `cems/plant_hourly_ca_2024.parquet` | unit→plant, LST→UTC | 948,672 plant-hours |

---

## Key assumptions

| # | Assumption | Rationale | Failure mode |
|---|---|---|---|
| 1 | Fuel categories stable 2023–2024 | No battery split issue in window | Trend break if OTH semantics change |
| 2 | CEMS hour = 0–23 hour-beginning | Profiled in Phase 1 | Off-by-one if wrong |
| 3 | CA LST = UTC-8 fixed | EPA CEMS convention | 1-hour summer bias if DST tz used |
| 4 | State-aggregated CEMS ≈ CISO emissions | CISO covers most of CA | Rare plant misassignment |
| 5 | EIA total gen = intensity denominator | Standard average intensity | BTM solar not in EIA-930 |
| 6 | Zero CO₂ = offline, not missing | CEMS semantics | Biased load factors if dropped |

---

## Join specification

**Output:** `data/processed/joined_hourly.parquet`  
**Built by:** `scripts/build_joined_hourly.py`

```sql
-- Conceptual join
eia930_hourly (timestamp_utc, ba_code, fuels...)
  LEFT JOIN
aggregated_cems (timestamp_utc, ba_code='CISO', co2_tonnes, fossil_load_mw)
  ON timestamp_utc AND ba_code
```

**Intensity formula:**

```
carbon_intensity_kg_per_mwh = co2_tonnes * 1000 / sum(all fuel MWh)
```

---

## Validation results

| Check | Result |
|---|---|
| EIA hour coverage 2023 | 8761/8760 (100.01%) — boundary hour documented |
| EIA hour coverage 2024 | 8761/8784 (99.74%) — leap year; acceptable |
| EIA duplicates | 0 on (period, fueltype) |
| CEMS plant-hours | ~955k / year |
| Timezone sanity chart | `artifacts/timezone_sanity_check.png` — peaks align |
| Joined rows | 17,517 |
| Null CI rows | Investigate in Phase 3 (hours with zero total gen) |

---

## Provisional annual metrics (not final findings)

| Year | Mean CI (kg/MWh) | CO₂ (Mt) | Hours in join |
|---|---|---|---|
| 2023 | 191.23 | 33.22 | 8,755 |
| 2024 | 157.53 | 29.88 | 8,761 |

---

## Known limitations (document for director)

1. **Production-based, state-proxy** — not flow-traced consumption accounting  
2. **No weather normalization yet** — year-over-year CI includes hydro/weather luck  
3. **No gas-price decomposition yet** — dispatch effects not separated  
4. **Marginal emissions deferred** — average intensity only  
5. **Facility crosswalk not used** — EIA plant IDs not yet linked (Phase 2+ extension)  

---

## Rejected for v1

| Item | Reason |
|---|---|
| Full US download | Prove one BA first |
| Private marginal API | Public-data constraint |
| ISO nodal prices | Engineering cost vs timeline |

---

## Repro commands

```powershell
uv run python scripts/build_parquet_lake.py --years 2023 2024 --bas CISO --states CA
uv run python scripts/build_joined_hourly.py
uv run python scripts/timezone_sanity_check.py
```
