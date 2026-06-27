# Session June 27 — Team Kickoff & Execution Roadmap

> **What this session is:** We executed Phases 1 and 2 on **real data** (CISO / California, 2023–2024) using your `.env` API keys. This folder is the instructor teaching pack: process docs, technique explainers, artifacts, and script references.

---

## Team roles (how we ran this)

| Role | Responsibility in Phases 1–2 |
|---|---|
| **Data engineer** | Downloads, Parquet lake, DuckDB, join pipeline |
| **Domain expert (grid)** | BA vs state, fuel categories, intensity definition |
| **Statistician** | Profiling metrics, coverage, what *not* to infer yet |
| **Instructor** | Teaching docs, validation gates, git discipline |

---

## Scope locked for this execution

| Parameter | Value |
|---|---|
| Balancing Authority | **CISO** (California ISO) |
| State (CEMS) | **CA** |
| Years | **2023, 2024** |
| Headline metric | Average carbon intensity (kg CO₂/MWh) |
| Accounting | Production-based; state aggregates CEMS → proxy for CISO |

---

## What we built (artifact map)

```
data/raw/
  eia930/CISO_2023.csv, CISO_2024.csv          ← Phase 1 download
  cems/emissions-hourly-2023-ca.csv             ← ~440 MB each
  cems/emissions-hourly-2024-ca.csv
  cems/facility-2023.csv, facility-2024.csv

data/processed/
  eia930/CISO_2023.parquet, CISO_2024.parquet   ← Phase 2 wide UTC
  cems/plant_hourly_ca_2023.parquet             ← LST→UTC, plant-hour
  cems/plant_hourly_ca_2024.parquet
  lake.duckdb                                   ← SQL views
  joined_hourly.parquet                         ← Phase 2 headline table

docs/Session June 27/
  artifacts/phase1_profile_*.json             ← profiling reports
  artifacts/timezone_sanity_check.png           ← Phase 2 validation chart
  01–04 teaching docs                           ← read in order

scripts/
  download_data.py          ← Phase 1 acquisition (manifest fix applied)
  profile_phase1.py         ← Phase 1 profiling report
  build_parquet_lake.py     ← Phase 2 ETL
  build_joined_hourly.py    ← Phase 2 join + intensity
  timezone_sanity_check.py  ← Phase 2 validation chart
```

---

## Command sequence (reproduce end-to-end)

```powershell
# From repo root, with .venv via uv
uv run python scripts/check_prerequisites.py

uv run python scripts/download_data.py --year 2023 --year 2024 --ba CISO --state CA

uv run python scripts/profile_phase1.py --year 2023
uv run python scripts/profile_phase1.py --year 2024

uv run python scripts/build_parquet_lake.py --years 2023 2024 --bas CISO --states CA
uv run python scripts/build_joined_hourly.py
uv run python scripts/timezone_sanity_check.py
```

**Git at each phase:** see [07_git_checkpoints.md](07_git_checkpoints.md).

---

## Real-data headline (provisional — Phase 3+ will stress-test)

| Year | Mean CI (kg/MWh) | Total CO₂ (Mt) | Hours |
|---|---|---|---|
| 2023 | 191.2 | 33.2 | 8,755 |
| 2024 | 157.5 | 29.9 | 8,761 |

Intensity fell ~18% year-over-year on this join. **Do not treat this as a final finding** until weather, hydro, and fuel-price confounders are applied in later phases.

---

## Teaching doc index

| # | Document | When to teach |
|---|---|---|
| 01 | [API acquisition](01_teaching_api_acquisition.md) | Phase 1, Steps 1–4 |
| 02 | [Profiling & validation](02_teaching_data_profiling_and_validation.md) | Phase 1, after first download |
| 03 | [Parquet & DuckDB](03_teaching_parquet_duckdb_integration.md) | Phase 2 start |
| 04 | [Timezones & joins](04_teaching_timezones_and_joins.md) | Phase 2 core |
| 05 | [Integration log](05_integration_log.md) | Phase 2 close |
| 06 | [Reference notebook walkthrough](06_reference_notebook_walkthrough.md) | Demo session |
| 07 | [Git checkpoints](07_git_checkpoints.md) | Every step |

---

## Bug we hit and fixed (teachable moment)

**EPA CAMPD manifest** returns `{"items": [...]}`, not a bare list. `scripts/download_data.py` was updated to unwrap `items` and handle cached manifests. If CEMS download fails with `'str' object has no attribute 'get'`, delete `data/raw/cems/_bulk_manifest.json` and rerun.

---

## Next: Phase 3

With `joined_hourly.parquet` in place, open `student/phase3_first_pass_eda.ipynb`. Early EDA will show renewables growing and intensity falling — treat as **provisional** until Phase 4 stress-testing.
