# Teaching: Parquet, DuckDB & the Data Lake (Phase 2)

> **Concept:** Promote immutable raw files to **typed, columnar, queryable** processed tables.  
> **Reference code:** `scripts/build_parquet_lake.py`, `student/phase2_integration_and_sql.ipynb`  
> **Solution reasoning:** `solution/phase2_integration_and_sql_solution.ipynb`

---

## 1. Why leave CSV behind?

| CSV | Parquet |
|---|---|
| Text, untyped | Binary, typed schema |
| Read entire file to filter columns | Column projection — 10–100× faster |
| Git-unfriendly diffs | Not for git — lives in `data/processed/` |
| Repeated parse cost | Parse once in ETL |

**Industry pattern:** Raw landing zone (CSV) → processed lake (Parquet) → query engine (DuckDB/SQL).

---

## 2. Layer architecture

```
data/raw/          immutable, exactly what vendor sent
data/processed/    cleaned, typed, harmonized
  eia930/*.parquet
  cems/plant_hourly_*.parquet
  lake.duckdb      views over globs
  joined_hourly.parquet   denormalized headline table
```

---

## 3. EIA-930 transform (long → wide)

From `build_parquet_lake.py`:

```python
df["period"] = pd.to_datetime(df["period"], utc=True)
wide = df.pivot_table(index="period", columns="fueltype", values="value", aggfunc="sum")
wide = wide.reset_index().rename(columns={"period": "timestamp_utc"})
wide["ba_code"] = ba
wide.to_parquet(dst, index=False)
```

**Our output:** `CISO_2023.parquet` — 8,761 rows × 8 fuel columns + timestamp + ba_code.

**Decision:** Wide format for 2019+ stable fuel window. Pre-2019 battery-in-OTH requires schema-aware ETL if scope expands.

---

## 4. CEMS transform (unit → plant → UTC)

Steps:

1. Read CSV/Parquet with normalized column names  
2. `groupby(["facility_id", "date", "hour"]).sum()` — unit → plant  
3. Normalize hour convention (1–24 → 0–23 if needed)  
4. Build local naive datetime + **fixed LST offset**  
5. `tz_localize(fixed_offset)` → `tz_convert("UTC")`  
6. Convert short tons → metric tonnes (`× 0.9072`)  

**Our output:** ~955k plant-hours per year for CA.

---

## 5. DuckDB: SQL without a server

```python
import duckdb
con = duckdb.connect("data/processed/lake.duckdb")
con.sql("SELECT COUNT(*) FROM eia930_hourly").df()
```

Views created:

```sql
CREATE VIEW eia930_hourly AS
  SELECT * FROM read_parquet('data/processed/eia930/*.parquet');

CREATE VIEW cems_plant_hourly AS
  SELECT * FROM read_parquet('data/processed/cems/plant_hourly_*.parquet');
```

**Why DuckDB for students:** Zero infra; SQL skills transfer to Snowflake/BigQuery; reads Parquet directly.

---

## 6. SQL idioms for grid data

### COALESCE for missing fuels

```sql
COALESCE(NG, 0) + COALESCE(SUN, 0) + ... AS total_mwh
```

Null fuel = not reported that hour; treat as zero for totals **with documentation**.

### NULLS LAST

```sql
ORDER BY SUN DESC NULLS LAST
```

### Aggregation to BA-hour from plants

```sql
SELECT timestamp_utc, SUM(co2_tonnes) AS co2_tonnes
FROM cems_plant_hourly
WHERE state = 'CA'
GROUP BY timestamp_utc
```

This is a **state proxy for CISO** — document in integration log.

---

## 7. Building `joined_hourly.parquet`

`scripts/build_joined_hourly.py` runs the Phase 2 headline SQL:

- LEFT JOIN EIA hours to aggregated CEMS  
- Compute `carbon_intensity_kg_per_mwh` at integration time (denormalization on purpose)  
- Write single Parquet for Phases 3–6  

```bash
uv run python scripts/build_joined_hourly.py
```

**Our file:** ~0.8 MB, 17,517 rows (2023–2024 CISO hours + partial 2025 boundary).

---

## 8. Common failures

| Symptom | Cause | Fix |
|---|---|---|
| "No magic bytes" Parquet error | Corrupt/partial parquet | Delete file, rebuild |
| DtypeWarning on CEMS CSV | Mixed types in text columns | `low_memory=False` |
| DuckDB empty view | No parquet in glob path | Run build step first |
| Join nulls all CO₂ | Timezone offset wrong | See doc 04 |

---

## 9. Instructor demo (20 min)

1. `ls data/processed/eia930` — show size vs raw CSV  
2. DuckDB: `SELECT ba_code, COUNT(*) FROM eia930_hourly GROUP BY 1`  
3. Compare read time: `pd.read_csv` vs `pd.read_parquet` on same year  
4. Run `build_joined_hourly.py` — show row count  
5. `load_joined_hourly()` from `capstone_helpers.py` in a notebook cell  

---

## 10. When to modularize further

Stay with scripts until:

- Same transform copied 3+ times  
- Unit tests needed for timezone logic  
- Multiple BAs automated in CI  

Optional future layout: `src/grid_decarb/transform/` — not required for capstone v1.

---

## References

- DuckDB docs: <https://duckdb.org/docs/>  
- Wes McKinney on columnar analytics: <https://wesmckinney.com/blog/looking-back-15-years/>  
- Catalyst PUDL (production-grade same sources): <https://github.com/catalyst-cooperative/pudl>
