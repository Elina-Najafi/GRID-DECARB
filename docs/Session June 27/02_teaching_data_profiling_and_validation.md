# Teaching: Data Profiling & Validation (Phase 1)

> **Concept:** Profiling is **descriptive QA**, not inference. You are writing a data contract before ETL.  
> **Reference code:** `scripts/profile_phase1.py`  
> **Artifacts:** `artifacts/phase1_profile_CISO_CA_2023.json`, `..._2024.json`

---

## 1. Profiling vs analysis

| Profiling (Phase 1) | Analysis (Phase 3+) |
|---|---|
| Shape, dtypes, nulls | Trends, comparisons |
| Hour coverage % | Weather-normalized intensity |
| Unit sanity checks | Policy attribution |
| Document gotchas | Confidence intervals |

**Rule:** If you cannot fill a row in the data dictionary from profiling, you are not done with Phase 1.

---

## 2. The five profiling dimensions

### 2.1 Structural

```python
df.shape
df.dtypes
df.columns.tolist()
df["fueltype"].nunique()
```

### 2.2 Temporal

```python
df["period"] = pd.to_datetime(df["period"], utc=True)
wide = df.pivot_table(index="period", columns="fueltype", values="value", aggfunc="sum")
n_hours = len(wide)
expected = 8760  # or 8784 leap year
coverage = n_hours / expected
```

**Our CISO 2023:** 8,761 hours (100.01% — one extra hour at year boundary from UTC indexing; document, do not panic).

### 2.3 Uniqueness

```python
df.duplicated(["period", "fueltype"]).sum()  # EIA: 0
```

### 2.4 Missingness semantics

| Value | Meaning in CEMS |
|---|---|
| `NaN` | Not reported / missing |
| `0` CO₂ | Plant offline (valid) |
| `0` generation | Possible curtailment or null fuel |

Do not drop zeros without documenting policy.

### 2.5 Semantic / units

| Field | Expected unit | Red flag |
|---|---|---|
| EIA `value` | MWh | Values > 50,000 for one BA-hour |
| CEMS CO₂ | short tons | Confused with metric tonnes |
| CEMS load | MW (not MWh) | Treating MW as energy |

---

## 3. Long → wide pivot (EIA-930)

EIA arrives long: one row per `(timestamp, fueltype)`.

```python
wide = df.pivot_table(
    index="period", columns="fueltype", values="value", aggfunc="sum"
).sort_index()
```

**Why wide for analysis:** Phase 3 charts need one row per hour with fuel columns. **Why long for storage:** fuel categories change over time (battery split from OTH in 2019).

---

## 4. CEMS: probe before full read

440 MB CSV — use chunked probe:

```python
df = pd.read_csv(path, nrows=50_000, low_memory=False)
```

Full read happens in `build_parquet_lake.py` with `low_memory=False`.

**Our probe findings:**

- Title Case columns pre-normalization  
- `Hour` is **0–23 hour-beginning** (not 1–24) for 2023 CSV  
- Unit of observation: **unit-hour** → aggregate to plant-hour in Phase 2  

---

## 5. Data contract template

Run:

```bash
uv run python scripts/profile_phase1.py --year 2023
```

Output JSON is the machine-readable contract. Human-readable version goes in `docs/02_data_sources.md`.

Example row:

| Field | EIA-930 CISO 2023 |
|---|---|
| Grain | (BA, hour, fuel) long; (BA, hour) wide |
| Primary key | period × fueltype |
| Timezone | UTC |
| Coverage | 8761/8760 hours |
| Gotchas | Year boundary hour; no BAT column in this window |

---

## 6. Decision Point 3 (scope revision)

After profiling, one paragraph:

1. What stayed from Phase 0  
2. What changed (with numbers)  
3. What Phase 2 might still break  

**Our scope held:** CISO/CA/2023–2024 viable; CEMS annual CSV layout confirmed; hourly convention 0–23.

---

## 7. Statistical concepts (Phase 1 only)

| Concept | Application |
|---|---|
| **Unit of observation** | Document; do not merge grains |
| **Coverage** | Hours / expected hours |
| **Structural sample** | One week for schema |
| **Population** | Full BA-year for completeness |

No p-values. No bootstrap. No regression.

---

## 8. Instructor exercise (20 min)

Give students a broken CSV snippet (duplicate hours, wrong timezone label). Ask them to:

1. Write what fails each validation dimension  
2. Decide: fix in raw (no), fix in ETL (yes), or narrow scope (maybe)  

---

## 9. Checklist

- [ ] `profile_phase1.py` run for each year  
- [ ] JSON artifacts saved  
- [ ] `docs/02_data_sources.md` updated with *personal* gotchas  
- [ ] Scope revision in notebook  
- [ ] Phase 2 risk named (timezone #1)
