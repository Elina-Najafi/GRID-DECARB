# Session June 27 — Phase 1 & 2 Teaching Pack

Executed **2026-06-27** on real API data (CISO / California, 2023–2024).

## Start here

1. [00_team_kickoff_and_roadmap.md](00_team_kickoff_and_roadmap.md) — what we built, commands, provisional numbers  
2. [06_reference_notebook_walkthrough.md](06_reference_notebook_walkthrough.md) — instructor demo script  
3. [07_git_checkpoints.md](07_git_checkpoints.md) — when to commit  

## Teaching sequence

| Order | Doc | Topic |
|---|---|---|
| 1 | [01_teaching_api_acquisition.md](01_teaching_api_acquisition.md) | EIA + EPA APIs |
| 2 | [02_teaching_data_profiling_and_validation.md](02_teaching_data_profiling_and_validation.md) | Profiling & contracts |
| 3 | [03_teaching_parquet_duckdb_integration.md](03_teaching_parquet_duckdb_integration.md) | Parquet + DuckDB |
| 4 | [04_teaching_timezones_and_joins.md](04_teaching_timezones_and_joins.md) | LST→UTC + joins |
| 5 | [05_integration_log.md](05_integration_log.md) | Completed log (real data) |

## Scripts added/used

| Script | Purpose |
|---|---|
| `scripts/download_data.py` | Phase 1 download (manifest fix) |
| `scripts/profile_phase1.py` | Phase 1 JSON profiling report |
| `scripts/build_parquet_lake.py` | Phase 2 ETL |
| `scripts/build_joined_hourly.py` | Phase 2 join + CI |
| `scripts/timezone_sanity_check.py` | Phase 2 validation chart |

## Artifacts

- `artifacts/phase1_profile_CISO_CA_2023.json`  
- `artifacts/phase1_profile_CISO_CA_2024.json`  
- `artifacts/timezone_sanity_check.png`  

## Prior session docs

- `docs/Session June 7/` — Phase 0 planning, navigator guide, technical KB  

## Student notebooks

- `student/phase1_discovery_and_acquisition.ipynb`  
- `student/phase2_integration_and_sql.ipynb`  

## Next phase

Phase 3 EDA — load via `capstone_helpers.load_joined_hourly()`.
