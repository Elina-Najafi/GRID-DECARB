# Reference Walkthrough — Phases 1 & 2 (Instructor Demo)

> Step-by-step demo using **real scripts and real data**. Run in JupyterLab or terminal alongside student notebooks.

---

## Setup (5 min)

```powershell
cd grid-decarb-capstone
uv sync
uv run python scripts/check_prerequisites.py
```

Confirm: Python 3.11+, keys OK, EIA round-trip OK.

**Git:**

```powershell
git checkout main
git pull origin main
git checkout -b phase-1-discovery   # or phase-2-integration
```

---

## Phase 1 demo (45 min)

### A. API micro-sample (notebook Part 2)

Open `student/phase1_discovery_and_acquisition.ipynb` — run EIA week sample cell.

**Teach:** JSON structure, `response.total`, pagination implication.

### B. Full download

```powershell
uv run python scripts/download_data.py --year 2023 --year 2024 --ba CISO --state CA
```

**Teach:** Idempotent skip, manifest cache, file sizes (~6 MB EIA, ~440 MB CEMS each).

### C. Profiling report

```powershell
uv run python scripts/profile_phase1.py --year 2023
```

Open `docs/Session June 27/artifacts/phase1_profile_CISO_CA_2023.json`.

**Teach:** coverage %, fuel list, hour convention, grain.

### D. Scope revision (notebook Part 6)

Student writes Decision Point 3 — show example in [05_integration_log.md](05_integration_log.md) scope section.

### E. Update data dictionary

Edit `docs/02_data_sources.md` — add bullets from profiling.

**Git commit:**

```powershell
jupyter nbconvert --clear-output --inplace student/phase1_discovery_and_acquisition.ipynb
git add student/phase1_discovery_and_acquisition.ipynb docs/02_data_sources.md scripts/download_data.py
git commit -m "feat(phase1): real CISO/CA downloads and profiling"
git push origin phase-1-discovery
```

---

## Phase 2 demo (60 min)

### A. Read the build script (10 min)

Open `scripts/build_parquet_lake.py` — highlight:

- Lines 59–75: LST comment block  
- Lines 185–199: hour normalization + tz_localize  
- Lines 213–227: DuckDB views  

### B. Build lake

```powershell
uv run python scripts/build_parquet_lake.py --years 2023 2024 --bas CISO --states CA
```

**Teach:** Parquet output paths, plant-hour counts.

### C. SQL exploration (notebook Part 1)

```python
import duckdb
con = duckdb.connect("data/processed/lake.duckdb", read_only=True)
con.sql("SELECT COUNT(*) FROM eia930_hourly").df()
con.sql("""
    SELECT YEAR(timestamp_utc) y, AVG(NG) avg_ng
    FROM eia930_hourly WHERE ba_code='CISO'
    GROUP BY 1 ORDER BY 1
""").df()
```

### D. Timezone sanity check

```powershell
uv run python scripts/timezone_sanity_check.py
```

Display `artifacts/timezone_sanity_check.png` — **do not skip**.

### E. Build joined table

```powershell
uv run python scripts/build_joined_hourly.py
```

```python
from capstone_helpers import load_joined_hourly, print_data_banner
df, src = load_joined_hourly()
print_data_banner(src)
df.groupby("timestamp_utc").size().describe()  # should be ~1 row/hour
```

### F. Integration log

Student copies template from [05_integration_log.md](05_integration_log.md) into notebook.

**Git commit:**

```powershell
git add scripts/build_joined_hourly.py scripts/profile_phase1.py scripts/timezone_sanity_check.py
git add docs/Session\ June\ 27/
git commit -m "feat(phase2): Parquet lake, joined hourly, teaching materials"
git push origin phase-2-integration
```

---

## Bridge to Phase 3

```python
import matplotlib.pyplot as plt
from capstone_helpers import load_joined_hourly, FUEL_ORDER, FUEL_COLORS

df, _ = load_joined_hourly()
annual = df.assign(year=df["timestamp_utc"].dt.year).groupby("year")["carbon_intensity_kg_per_mwh"].mean()
annual.plot(kind="bar", title="Provisional mean CI — do not publish yet")
plt.ylabel("kg CO₂/MWh")
plt.show()
```

**Instructor line:** "This chart is allowed in Phase 3 as a *hypothesis*. Phase 4 decides if it survives."

---

## Files students should know

| File | Phase |
|---|---|
| `student/phase1_discovery_and_acquisition.ipynb` | 1 |
| `student/phase2_integration_and_sql.ipynb` | 2 |
| `scripts/download_data.py` | 1 |
| `scripts/profile_phase1.py` | 1 |
| `scripts/build_parquet_lake.py` | 2 |
| `scripts/build_joined_hourly.py` | 2 |
| `scripts/timezone_sanity_check.py` | 2 |
| `scripts/capstone_helpers.py` | 3+ |
