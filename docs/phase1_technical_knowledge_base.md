# Phase 1 — Technical Knowledge Base

---

## How to read this document

Each technique is tagged by **when it applies**:

| Tag | Meaning |
|---|---|
| **P1** | Use in Phase 1 (discovery & acquisition) |
| **P2** | Primarily Phase 2 (integration / database) |
| **P3+** | Phase 3 and later (EDA, inference, communication) |
| **Optional** | Useful but not required for capstone completion |

If a section is marked **P2+**, skim for awareness — do not implement it in Phase 1 unless profiling forces a early prototype.

---

## 1. Phase 1 technical boundary

### What Phase 1 is

Phase 1 is **data reconnaissance**: acquire samples, profile schemas, validate coverage, document gotchas, revise scope. You are building **evidence that the pipeline is feasible**, not estimating treatment effects or publishing findings.

### What Phase 1 is not

| Activity | Phase | Why deferred |
|---|---|---|
| Hypothesis tests, p-values, causal inference | P5+ | No stable integrated dataset yet |
| Weather normalization regressions | P4+ | Needs joined hourly + weather |
| DuckDB analytical queries | P2 | No Parquet lake yet |
| Bootstrap confidence intervals | P5 | Needs finalized metrics |
| Production OOD package refactor | Optional | Capstone already has `scripts/`; extend only if pain is real |
| Full U.S. multi-year download | P2–P3 | Prove one BA/state/year first |

### Phase 1 success criteria (technical)

1. Raw files exist locally with known provenance.  
2. Grain, timezone, units, and identifiers are documented per source.  
3. Calendar completeness is quantified (~8,760 hours/year).  
4. Scope revision (Decision Point 3) is tied to profiling numbers.  
5. `docs/02_data_sources.md` contains *discovered* gotchas, not boilerplate.

---

## 2. Project structure — notebooks vs modular code

### What this repo already provides

```
grid-decarb-capstone/
├── student/           # Phase notebooks (primary student workspace)
├── scripts/           # Reusable CLI: download, build lake, prereq check
├── data/raw/          # Immutable downloads (gitignored)
├── data/processed/    # Parquet + DuckDB (Phase 2+, gitignored)
├── docs/              # Data dictionary, workflow, templates
├── styles/            # Matplotlib style
└── pyproject.toml     # Dependencies (pandas, duckdb, pyarrow, …)
```

**Design choice already made:** notebook-first learning with **script-backed heavy lifting**. This is appropriate for a 3-week capstone.

### When notebooks are enough (P1 — default)

- API exploration and one-off profiling  
- Writing scope revision and reflection  
- Plotting sanity histograms (not publication charts)  
- Documenting findings inline  

### When to extract to `scripts/` or a package (Optional)

| Signal | Action |
|---|---|
| Same 30-line download loop in 3 notebook cells | Move to script or function in `scripts/capstone_helpers.py` |
| Profiling logic reused across BAs/years | Small module: `scripts/profile_eia930.py` |
| Student wants OOD for portfolio | **After** Phase 2 works — refactor proven code only |

### OOD / modular design — recommendation for Phase 1

**Do not** restructure the repo in Phase 1. The capstone's modular boundary is:

| Layer | Location | Responsibility |
|---|---|---|
| **Orchestration** | `scripts/download_data.py` | Acquire raw data |
| **Transform** | `scripts/build_parquet_lake.py` (P2) | Clean, type, join |
| **Exploration** | `student/phaseN_*.ipynb` | Human-driven analysis |
| **Shared utils** | `scripts/capstone_helpers.py` | Small shared helpers |

If you later want cleaner architecture (P3+ optional):

```
src/grid_decarb/
├── io/           # downloaders, manifest clients
├── transform/    # timezone, pivot, aggregate
├── validate/     # data contracts, coverage reports
└── metrics/      # intensity, share (Phase 3+)
```

**Senior rule:** Modularity follows pain, not anticipation. Phase 1 pain is usually API + schema, not class design.

### Configuration management (P1)

| Item | Pattern |
|---|---|
| API keys | `.env` + `python-dotenv`; never commit |
| Scope constants | Notebook cells: `BA`, `STATE`, `YEAR` — or a `config.yaml` (optional) |
| Paths | Resolve `PROJECT_ROOT` via `pyproject.toml` walk (pattern in notebooks) |
| Random seed | Not critical in P1 (no stochastic inference) |

---

## 3. Data gathering techniques

### 3.1 REST API acquisition (EIA Open Data v2) — **P1**

**Pattern:** authenticated GET → paginated JSON → flatten to CSV.

| Technique | Implementation in project |
|---|---|
| API key in query param | `api_key` in params |
| Pagination | `offset` + `length` (5000 rows/page) — see `download_eia930_ba_year` |
| Retry on transient failure | `tenacity` decorator — exponential backoff |
| Idempotent download | Skip if `out.exists()` |
| Timeout | `timeout=60` on requests |

**Profiling before scale (P1 — mandatory):**

```python
# Structural sample: 1 BA × 1 week before 1 BA × 1 year
params = {"start": "2023-06-01T00", "end": "2023-06-08T00", "length": 100, ...}
```

**Checks:** `response.total` vs rows retrieved; keys in first row; `fueltype` cardinality.

### 3.2 Manifest-based bulk API (EPA CAMPD) — **P1**

**Pattern:** manifest → filter metadata → download binary → concatenate parts.

| Step | Detail |
|---|---|
| Manifest | `GET .../camd-services/bulk-files` — list all files with `s3Path`, `metadata` |
| Cache manifest | `_bulk_manifest.json` on disk — reduces API politeness issues |
| Filter | `dataType=Emissions`, `dataSubType=Hourly`, `stateCode`, `year`, `quarter` |
| Quarterly concat | Four files per state-year — script concatenates |
| Stream download | `stream=True`, 1 MB chunks — large files |

**P1 validation:** All four quarters present; row count stable across quarters; schema consistent within year.

### 3.3 Bulk file / static URL download — **P1 / P2**

| Source | Method |
|---|---|
| EIA-930 six-month files | Direct CSV/Parquet from EIA grid monitor bulk page — faster than API for full US48 |
| EIA-860 annual zip | Manual or scripted unzip — Excel sheets |
| NREL NSRDB | API or bundled extract — **P2+** for weather normalization |

**Tradeoff:**

| Approach | Pros | Cons |
|---|---|---|
| API | Programmatic, filterable | Rate limits, slow for history |
| Bulk static | Fast full history | Less flexible; manual versioning |
| Project script | Reproducible, cached | Must maintain when vendor changes schema |

### 3.4 Data gathering anti-patterns — **P1**

- Downloading full U.S. before one-BA profile succeeds  
- Committing `data/raw/` to git  
- Hardcoding API keys in notebooks  
- Assuming manifest filenames are stable without caching manifest JSON  
- Ignoring `skip-if-exists` and overwriting raw without versioning  

### 3.5 Provenance metadata (P1 — recommended)

For each raw file, record (in notebook or `data/raw/MANIFEST.md`):

```
source: EIA Open Data v2 / electricity/rto/fuel-type-data
entity: CISO_2023
downloaded: 2026-06-07T14:30Z
tool: scripts/download_data.py
row_count: 421,392
notes: full year, paginated
```

---

## 4. Database and storage — what to set up when

### Phase 1: file-based raw store only — **P1**

| Store | Format | Role |
|---|---|---|
| `data/raw/eia930/*.csv` | CSV | Immutable EIA pulls |
| `data/raw/cems/*` | Parquet or CSV | Immutable EPA pulls |
| `data/raw/cems/_bulk_manifest.json` | JSON | Manifest cache |

**No database server in Phase 1.** Files on disk are the source of truth.

### Phase 2: columnar lake + embedded OLAP — **P2 (preview)**

| Component | Technology | Role |
|---|---|---|
| Processed tables | **Parquet** | Typed, compressed, columnar |
| Query engine | **DuckDB** | SQL over Parquet without a server |
| Registry | `lake.duckdb` | Views pointing at Parquet paths |

```sql
-- Phase 2 pattern (do not require in Phase 1)
CREATE VIEW eia930 AS SELECT * FROM read_parquet('data/processed/eia930/*.parquet');
```

**Why DuckDB later:** Join millions of hourly rows in SQL faster than repeated pandas merges; reproducible queries in integration log.

### Polars vs Pandas — **P1 Optional / P2**

| Tool | Phase 1 use |
|---|---|
| **Pandas** | Default for profiling in notebook — `read_csv`, `pivot`, `groupby` |
| **Polars** | Optional for large CEMS profiling — lazy scan, faster aggregations |
| **PyArrow** | Parquet dtype control — more relevant in P2 build script |

**P1 recommendation:** Stay on pandas unless CEMS profiling is slow; then try `pl.scan_parquet(...).collect()`.

---

## 5. Data profiling techniques (core Phase 1 “analysis”)

Profiling is **descriptive statistics + schema audit**, not inference.

### 5.1 Structural profiling — **P1**

| Check | Code pattern | Pass heuristic |
|---|---|---|
| Shape | `df.shape` | Order of magnitude expected |
| Columns & dtypes | `df.dtypes`, `df.columns` | No `object` where numeric expected |
| Head / sample | `df.head()`, `df.sample(5)` | Values plausible |
| Cardinality | `df[col].nunique()` | IDs vs categories |
| Duplicates | `df.duplicated(subset=keys).sum()` | 0 on primary key |

### 5.2 Temporal profiling — **P1**

```python
ts = pd.to_datetime(df["period"], utc=True)
hours = ts.dt.floor("h").nunique()
expected = 8760  # non-leap year
coverage = hours / expected
gaps = expected_hours - observed_hours  # build gap index in P2
```

| Metric | Formula / method |
|---|---|
| Hour coverage | `nunique(hour_floor) / 8760` |
| Start / end | `min(ts)`, `max(ts)` |
| Duplicate hours | `duplicated` on hour index |
| UTC vs local | Document; do not “fix” in P1 |

### 5.3 Missingness profiling — **P1**

| Type | Detection | Interpretation |
|---|---|---|
| `NaN` / null | `df.isna().mean()` | Sensor missing vs not reported |
| Zero | `(df == 0).mean()` | Legitimate offline (CEMS) vs true zero generation |
| Structural missing | Fuel type absent from columns | Category not deployed in region |

**Missingness matrix (optional P1):**

```python
import seaborn as sns
sns.heatmap(df.isna(), cbar=False)  # P1 sanity only — not a deliverable chart
```

### 5.4 Distribution profiling — **P1**

For numeric columns (`value`, `co2_mass_short_tons`, `gross_load_mw`):

| Statistic | Purpose |
|---|---|
| `describe()` | Min, max, mean — catch unit errors |
| Percentiles (1%, 99%) | Outliers — don't delete in P1, note |
| `value_counts` for categoricals | Schema discovery |

**Unit sanity (P1):**

- CO₂ in **short tons** — typical plant-hour: 0–thousands, not billions  
- Generation in **MWh** per hour — compare to nameplate capacity × 1 hour  
- Negative generation — flag; may be reporting artifact  

### 5.5 Cross-tab / grain validation — **P1**

```python
# EIA-930: one row per (period, fueltype)
assert df.duplicated(["period", "fueltype"]).sum() == 0

# CEMS: aggregate to facility-hour
plant_hr = df.groupby(["facility_id", "date", "hour"], as_index=False).agg(
    co2=("co2_mass_short_tons", "sum"),
    load=("gross_load_mw", "sum"),
)
```

**Grain diagram to document:**

```
EIA-930:  (BA, hour, fuel_type) → MWh
CEMS:     (facility, unit, hour) → short tons CO2, MW load
Target P2: (plant, hour_utc) + (BA, hour_utc) → joined features
```

---

## 6. Data cleaning — Phase 1 scope

### Philosophy: **document first, mutate rarely in P1**

Raw layer is immutable. Cleaning belongs in Phase 2 ETL. In Phase 1, cleaning means **labeling issues**, not fixing them for analysis.

### P1-appropriate cleaning / prep

| Operation | When | Example |
|---|---|---|
| Parse dtypes | P1 | `pd.to_datetime(..., utc=True)` |
| Rename for clarity | P1 | Local column names in profiling copy only |
| Dedupe diagnostic | P1 | Count duplicates; don't drop without documenting |
| Subset for profiling | P1 | `df.head(1000)` — never save over raw |
| Unit conversion note | P1 | short tons → metric tonnes `× 0.9072` — document, apply in P2 |

### Defer to Phase 2

| Operation | Why |
|---|---|
| Timezone harmonization LST → UTC | Easy to get wrong; centralize in `build_parquet_lake.py` |
| Hour-ending → hour-beginning | Schema-dependent; one transformation path |
| Plant ↔ BA assignment | Needs EIA-860 + crosswalk |
| Imputation of missing hours | Policy decision — affects intensity |
| Outlier removal | Risks deleting real events (outages, curtailment) |

### Common cleaning techniques (reference — mostly P2+)

| Technique | Use case | Phase |
|---|---|---|
| **Winsorization** | Extreme load spikes | P3+ |
| **Interpolation** | Missing weather hours | P2+ |
| **Forward-fill** | Rare; beware causality | Avoid for emissions |
| **Resampling** | Align hourly grids | P2 |
| **Pivot / melt** | Long ↔ wide EIA | P1–P2 |
| **Assert-based contracts** | `assert hours == 8760` | P1–P2 |

---

## 7. Validation framework

### 7.1 Data contract pattern — **P1 / P2**

Define expected properties as assertions or a small validator:

```python
def validate_eia930_year(df: pd.DataFrame, year: int) -> dict:
    report = {}
    wide = pivot_eia(df)
    report["n_hours"] = len(wide)
    report["expected_hours"] = 8760 + (1 if is_leap(year) else 0)
    report["coverage"] = report["n_hours"] / report["expected_hours"]
    report["fuels"] = wide.columns.tolist()
    report["dup_hours"] = wide.index.duplicated().sum()
    return report
```

Store reports in notebook or `data/raw/validation_reports/` (optional).

### 7.2 Validation categories

| Category | P1 examples |
|---|---|
| **Schema** | Required columns present; dtypes parseable |
| **Completeness** | Hour count; quarterly files all present |
| **Uniqueness** | Primary key duplicates |
| **Referential** | Defer crosswalk to P2 |
| **Temporal** | Monotonic hour index after sort |
| **Semantic** | Units, value ranges plausible |
| **Provenance** | Download date, script version |

### 7.3 Reconciliation (preview P2, awareness P1) — **P2**

Annual sanity check against EIA-923:

```
sum(CEMS plant generation proxy) ≈ fossil portion of EIA generation
```

Not required in P1 — but note in scope revision if gaps are expected.

### 7.4 Automated testing — **Optional P1 / P2**

| Level | Tool | Phase 1 applicability |
|---|---|---|
| Assertions in notebook | `assert` | Light P1 profiling |
| `pytest` on scripts | `tests/test_download.py` | Optional — test manifest parse mock |
| Great Expectations / Pandera | Schema contracts | Overkill for P1; consider P2 |

**Capstone-appropriate:** assertions + documented manual checks in Phase 1.

---

## 8. Statistical methods — what applies when

### Phase 1: descriptive only — **P1**

| Method | Application |
|---|---|
| Counts, sums, means | Row counts, hour coverage, mean load |
| Rates | Missingness %, zero % |
| Percentiles | Outlier screening |
| Cross-tabulations | Fuel type × month counts |
| Simple ratios | Preview intensity — **label as exploratory** |

### Phase 3+: exploratory analysis — **P3**

| Method | Application |
|---|---|
| Rolling means | Smooth hourly noise for charts |
| YoY deltas | 2019 → 2024 intensity change |
| Decomposition (visual) | Trend / seasonality in intensity |

### Phase 4+: normalization — **P4**

| Method | Application |
|---|---|
| **Degree-day regression** | Weather-normalize demand |
| **HDD/CDD** | Heating/cooling demand proxy |
| **Ratio normalization** | Hydro vs normal-year hydro |
| **Index decomposition (LMDI)** | Attribute CO₂ change to fuel mix, demand — P4/P5 |

### Phase 5: uncertainty & significance — **P5 (not Phase 1)**

| Method | Application |
|---|---|
| **Block bootstrap** | CI on annual intensity (autocorrelation-aware) |
| **Sensitivity analysis** | Vary spec, accounting boundary |
| **DAG** | Causal *diagram* — not causal claim without design |

### Significance testing — **P5+ / often not needed for memo**

| Test | When appropriate | Caveat for this project |
|---|---|---|
| Two-sample t-test | Compare means across states | Ignores autocorrelation in hourly data |
| Mann-Whitney | Non-normal comparisons | Still ignores time structure |
| Permutation test | Shuffled labels | Better but needs careful blocking |
| **Block bootstrap CI** | **Preferred** for grid time series | Project's Phase 5 approach |

**P1 rule:** Do not compute p-values on raw hourly data. Coverage percentages and hour counts are not "significance" — they are QA.

### Correlation in Phase 1 — **P1 optional, interpret carefully**

Preview relationships (e.g., gas price vs coal generation) — **exploratory only**:

```python
# P1: OK as a profiling curiosity — NOT a finding
df[["gas_price", "coal_mwh"]].corr()
```

Spurious correlation risk with trending time series — defer inference to Phase 5.

---

## 9. Simulations and synthetic data

### 9.1 Project synthetic sample — **P1 fallback**

```bash
python scripts/make_sample_data.py
```

Use when API keys fail or rate limits block class — **not** a substitute for documenting real API behavior if keys work.

### 9.2 Monte Carlo / simulations — **P5**

| Simulation | Phase | Purpose |
|---|---|---|
| Bootstrap resample of blocks | P5 | Uncertainty bands |
| Scenario "what if gas +20%" | P5+ | Sensitivity narrative |
| Synthetic grid data generation | Optional | Unit testing transforms |

**P1:** No simulation required unless building custom tests for download parsers.

### 9.3 Power analysis — **Not needed**

Not applicable to descriptive Phase 1 profiling.

---

## 10. Time, timezone, and calendar techniques

### Concepts — **P1 document / P2 implement**

| Source | Time basis | P1 action |
|---|---|---|
| EIA-930 | UTC (`period`) | Confirm `utc=True` on parse |
| CEMS | Local **Standard** Time (no DST) | Document; use fixed offset in P2 |
| NOAA ASOS | LST | Document station choice |

### Fixed offset vs IANA timezone

| Approach | Use |
|---|---|
| `timezone(timedelta(hours=-8))` fixed | **CEMS California — correct** |
| `America/Los_Angeles` with DST | **Wrong for CEMS** — will break joins |

### Hour conventions

| Schema | Convention | Normalization |
|---|---|---|
| CEMS pre-2023 CSV | 1–24 hour-ending | → hour-beginning in P2 |
| CEMS 2023+ Parquet | 0–23 hour-beginning | Keep |

### Leap years, DST boundaries

- Leap year: 8,784 hours — adjust coverage denominator  
- DST: affects **display** only if you wrongly use DST-aware tz for CEMS  

---

## 11. Identifier management and crosswalks (preview)

### P1: document identifiers exist — do not complete join

| ID | System | Level |
|---|---|---|
| `respondent` / BA code | EIA-930 | BA |
| `facility_id`, `unit_id` | CEMS | Plant / unit |
| `plant_id_eia` | EIA-860 | Plant |

### P2: EPA–EIA crosswalk

- One-to-many: unit → boiler → generator  
- Year-specific — freeze one vintage per build  

**P1 profiling task:** Confirm CEMS `facility_id` cardinality and whether state field exists in file.

---

## 12. Visualization for Phase 1 (sanity only)

**Not deliverable charts.** Quick plots to validate profiling:

| Plot | Purpose |
|---|---|
| Hourly count by month | Coverage gaps |
| Histogram of `value` / CO₂ | Unit sanity |
| `fueltype` bar chart | Schema discovery |
| Line plot one week generation | UTC alignment eyeball |

Use `styles/capstone.mplstyle` for consistency practice — but Phase 1 plots are disposable.

---

## 13. Security, compliance, and ops

| Topic | P1 practice |
|---|---|
| Secrets | `.env`, `.gitignore` |
| Rate limits | Retry + backoff; cache manifest |
| License | U.S. federal data — public domain |
| PII | None expected in grid data |
| Reproducibility | Pin script + record download date |
| `.gitignore` | `data/raw/`, `data/processed/`, `.env` |

---

## 14. Performance and scale notes

| Data slice | Approx size | P1 strategy |
|---|---|---|
| 1 BA-year EIA-930 | ~400K rows long | pandas in memory OK |
| 1 state-year CEMS | tens of millions unit-hours | `columns=[...]`; consider `polars.scan_parquet` |
| Full US multi-year | GB scale | Defer; use DuckDB in P2 |

**Chunked read pattern (P1 CEMS profiling):**

```python
import pyarrow.parquet as pq
pf = pq.ParquetFile(path)
print(pf.schema)
print(pf.metadata.num_rows)
# Read first row group only for schema probe
table = pf.read_row_group(0)
```

---

## 15. Error handling and retry patterns

From `download_data.py` — applicable patterns:

```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(stop=stop_after_attempt(5), wait=wait_exponential(min=2, max=30))
def _eia_get(...):
    r = requests.get(...)
    r.raise_for_status()
    return r.json()
```

| HTTP code | Meaning | Action |
|---|---|---|
| 403 | Auth / key | Fix `.env` |
| 429 | Rate limit | Backoff, smaller requests |
| 500 | Server | Retry |
| Timeout | Network | Increase timeout or retry |

**Logging:** `print` with prefix `[eia930]`, `[cems]` — sufficient for capstone; structured logging optional.

---

## 16. Documentation artifacts (Phase 1 outputs)

| Artifact | Location | Content |
|---|---|---|
| Data dictionary updates | `docs/02_data_sources.md` | Gotchas, units, tz |
| Scope revision | Phase 1 notebook | Decision Point 3 |
| Profiling summary tables | Notebook | Shapes, coverage, fuels |
| Optional provenance log | `data/raw/MANIFEST.md` | Download metadata |
| Risk register | Notebook reflection | Phase 2 handoff |

### Data dictionary entry template

```markdown
### EIA-930 — {BA} {year} (profiled Phase 1)

| Field | Value |
|-------|-------|
| Pulled | 2026-06-07 via download_data.py |
| Rows (long) | 421,392 |
| Hours (wide) | 8,760 |
| Timezone | UTC |
| Primary key | period × fueltype |
| Fuels observed | COL, NG, NUC, SUN, WND, ... |
| Gotchas found | ... |
```

---

## 17. Technique selection matrix (quick reference)

| Problem | Phase 1 technique | Later technique |
|---|---|---|
| Get EIA data | API sample → script full year | Bulk files for US48 |
| Get CEMS data | Manifest filter → quarterly concat | Same |
| Understand schema | `head`, `dtypes`, `nunique` | Pandera contract |
| Check completeness | Hour count / 8760 | Gap heatmap |
| Align timestamps | Document only | LST→UTC in build script |
| Join plant to BA | Document IDs | Crosswalk + 860 in P2 |
| Compute intensity | Preview ratio only | SQL in DuckDB P2+ |
| Weather adjust | Defer | HDD/CDD regression P4 |
| Uncertainty | Defer | Block bootstrap P5 |
| Policy context | Defer | DSIRE/LBNL merge P4–P5 |

---

## 18. Anti-patterns glossary

| Anti-pattern | Why it hurts |
|---|---|
| **Analysis before integration** | Wrong joins baked into "findings" |
| **Committing raw data** | Bloated repo; secrets risk adjacent |
| **DST-aware CEMS join** | Systematic hour shift |
| **Plant-level join without crosswalk** | Silent mismatches |
| **Dropping zero emissions** | Confuses offline with clean |
| **National average first** | Ecological fallacy for state story |
| **p-hacking hourly data** | False precision |
| **Premature OOD refactor** | Weeks lost; no data insight |

---

## 19. Optional deep-research prompts

Use only if implementing something beyond current `docs/02_data_sources.md`:

**Pandera / Great Expectations for energy data**
> Survey schema-validation libraries for hourly electricity Parquet pipelines. Provide 3 example contracts for EIA-930 wide schema and CEMS plant-hour schema, with Python snippets.

**EIA-930 bulk vs API**
> Compare EIA Grid Monitor bulk download file schemas vs Open Data API v2 for BA hourly fuel data: field equivalence, timezone, revision policy, and recommended approach for 2015–2024 single-BA pulls.

**Block bootstrap for grid intensity**
> Summarize block bootstrap methods for autocorrelated hourly grid emissions data: recommended block sizes, citations, and minimal Python pseudocode. For Phase 5 prep only.

---

## 20. Phase 1 technical checklist (printable)

### Acquisition
- [ ] EIA API week sample profiled  
- [ ] EIA full BA-year downloaded via script  
- [ ] EPA manifest cached; four quarters downloaded  
- [ ] Raw files gitignored; provenance noted  

### Profiling
- [ ] Grain documented per source  
- [ ] Timezone documented per source  
- [ ] Units documented (MWh, short tons)  
- [ ] Hour coverage ≥ 95% or scope revised  
- [ ] Duplicates counted on primary keys  

### Validation
- [ ] Value ranges plausible (no unit confusion)  
- [ ] Fuel types listed; unexpected codes noted  
- [ ] Zero vs null distinction understood for CEMS  

### Process
- [ ] `docs/02_data_sources.md` updated  
- [ ] Decision Point 3 written  
- [ ] Phase 2 risks identified (tz, crosswalk)  
- [ ] Notebook cleared & PR merged  

---

## 21. Decision points for the instructor (when to ask the student)

| Question | If student says… | Guide toward… |
|---|---|---|
| "Should I set up DuckDB now?" | Yes | **No** — Phase 2; files first |
| "Should I normalize weather in Phase 1?" | Yes | **No** — document station plan only |
| "Should I refactor download into a package?" | Yes | **Only** if repeating code 3+ times |
| "Can I run a t-test on two years?" | Yes | **Defer** — coverage check first; inference in P5 |
| "Should I download all states?" | Yes | **One state first**, then scale in P2–P3 |
| "Intensity dropped — can I write the memo?" | Yes | **Phase 3 minimum** — and provisional until P4 |

---

*This knowledge base is intentionally broader than Phase 1 execution. Use it as a lookup: if a technique is tagged P2+, bookmark it and move on. The navigator guide tells you **when**; this document tells you **how** and **whether**.*
