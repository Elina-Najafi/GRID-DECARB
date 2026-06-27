# Teaching: API Data Acquisition (Phase 1)

> **Concept:** Before analysis, prove you can **authenticate**, **profile**, and **download** without corrupting scope.  
> **Reference code:** `scripts/download_data.py`, `student/phase1_discovery_and_acquisition.ipynb` Parts 1–4  
> **Navigator guide:** `docs/Session June 7/phase1_navigator_guide.md`

---

## 1. Why two different APIs?

| Source | API style | Auth | Gotcha |
|---|---|---|---|
| **EIA Open Data v2** | REST JSON, paginated | `EIA_API_KEY` query param | 5,000 rows/page; UTC timestamps |
| **EPA CAMPD bulk** | Manifest → S3 file list | `EPA_CAMD_API_KEY` | Must fetch manifest first; quarterly or annual files |

They are not interchangeable. Students who treat “an API key” as one key for everything will fail silently on the wrong endpoint.

---

## 2. EIA-930: structural sample before scale

**Technique:** *structural sampling* — pull one week to learn schema, not to estimate population parameters.

```python
# student/phase1 notebook — one week, one BA
params = {
    "frequency": "hourly",
    "data[0]": "value",
    "facets[respondent][]": "CISO",
    "start": "2023-06-01T00",
    "end": "2023-06-08T00",
    "offset": 0,
    "length": 100,
}
```

**Four questions every analyst asks before looping:**

1. How many rows returned vs `response.total`? → pagination needed  
2. What columns exist? → join keys later  
3. What is `fueltype` cardinality? → schema drift  
4. What are units? → intensity math  

**Our real result (2023):** 70,042 long rows → 8,761 wide hours; fuels: COL, NG, NUC, OIL, OTH, SUN, WAT, WND; **0 duplicates** on `(period, fueltype)`.

---

## 3. Full-year download: pagination pattern

From `scripts/download_data.py`:

```python
offset = 0
page_size = 5000
while True:
    chunk = _eia_get(..., {"offset": offset, "length": page_size, ...})
    if not chunk:
        break
    rows.extend(chunk)
    if len(chunk) < page_size:
        break
    offset += page_size
```

**Engineering patterns used:**

| Pattern | Library | Why |
|---|---|---|
| Retry with backoff | `tenacity` | Rate limits, transient 5xx |
| Skip if exists | `out.exists()` | Idempotent re-runs |
| Secrets from env | `python-dotenv` | Never commit keys |

---

## 4. EPA CAMPD: manifest workflow

```
GET /camd-services/bulk-files?api_key=...
  → {"items": [{filename, s3Path, metadata: {dataType, stateCode, year, ...}}, ...]}
Filter items where dataType=Emissions, dataSubType=Hourly, state=CA, year=2023
GET /bulk-files/{s3Path}?api_key=...
  → emissions-hourly-2023-ca.csv (~440 MB)
```

**Cache the manifest** at `data/raw/cems/_bulk_manifest.json` (~90 MB). Delete it if EPA changes API shape.

**Our download:** One annual CSV per state-year (not four quarterly Parquet files) — both layouts are valid; `build_parquet_lake.py` glob patterns handle both.

---

## 5. What not to download in Phase 1

Defer until Phase 2+ unless profiling blocks you:

- NOAA weather (Phase 2/4)  
- EIA-860 full inventory (Phase 2 crosswalk)  
- Gas prices, DSIRE (Phase 4–5)  

Phase 1 success = **EIA + CEMS spine confirmed**.

---

## 6. Instructor demo script (15 min)

1. Show `.env.example` vs `.env` — keys never in git  
2. Run one EIA API cell — inspect JSON keys live  
3. Run `download_data.py` for one year — watch pagination  
4. Open raw CSV head — point at `period`, `fueltype`, `value`  
5. Show CEMS file size — explain why we profile before `read_csv` entire file  

---

## 7. Validation gate (student must pass)

- [ ] `check_prerequisites.py` green  
- [ ] EIA week sample profiled (4 questions answered)  
- [ ] Full BA-year CSV on disk  
- [ ] CEMS state-year file(s) on disk  
- [ ] Can state grain + timezone for each source without notes  

---

## 8. References

- EIA Open Data: <https://www.eia.gov/opendata/>  
- EPA CAMPD: <https://campd.epa.gov/>  
- EPA bulk API demo: <https://github.com/USEPA/cam-api-examples>  
- Project data dict: `docs/02_data_sources.md`
