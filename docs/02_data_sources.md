# Data Sources

A reference guide to the four primary public data sources for this project. Each has a personality: stable but rate-limited, bulk-downloadable but quirky, free but documented in unfamiliar ways. Part of being a real analyst is reading other people's documentation.

You will fill in much of this document yourself during Phase 1. The starter content here gives you the breadcrumbs to follow.

---

## 1. EIA-930 Hourly Grid Monitor

**What it is.** The U.S. Energy Information Administration publishes hourly electricity demand, generation by fuel category, and interregional power flows for every Balancing Authority in the contiguous U.S. since July 2015. This is the backbone of any modern U.S. grid analysis.

**Why it matters.** This dataset tells you, at hourly resolution, how much electricity each part of the country generated, from what source, and how much it used. Without this, you cannot say anything quantitative about decarbonization.

**Where to get it.**
- Interactive dashboard: <https://www.eia.gov/electricity/gridmonitor/dashboard/electric_overview/US48/US48>
- Open Data API: <https://www.eia.gov/opendata/>
- Bulk Parquet/CSV downloads: <https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/US48>

**Access notes.**
- API requires a free key from <https://www.eia.gov/opendata/register.php>
- Pagination is mandatory for full pulls (5000 rows per request)
- The bulk download is faster for full-history analysis
- Update cadence: roughly daily for current month; historical revisions happen monthly

**Schema quirks (the kind of thing you will only discover by running it).**
- Times are in UTC. Local-time conversions require knowing the balancing authority's primary timezone, and some BAs cross timezone boundaries.
- "Other" generation category exists and is non-trivial in some regions.
- Battery storage was added as a separate category in 2019; before that it was bundled with "Other."
- "Demand" and "Net Generation" do not exactly match because of imports/exports and rounding.
- BA codes (PJM, MISO, CAISO, ERCO, etc.) are stable but BA boundaries have shifted over time.

**License.** Public domain (U.S. federal data).

**Phase 1 profiling (CISO 2023, pulled via API):**
- Long-format API response: `period`, `respondent`, `fueltype`, `value`, `value-units` (megawatthours).
- Full year: 70,042 rows = 8,761 UTC hours × 8 fuels (`COL`, `NG`, `NUC`, `OIL`, `OTH`, `SUN`, `WAT`, `WND`); zero duplicates on `(period, fueltype)`.
- `period` parses as UTC-aware datetime; year boundary includes `2024-01-01 00:00 UTC`.
- Pagination required: 5,000 rows per request (~15 pages for one BA-year).
- Saved to `data/raw/eia930/CISO_2023.csv` via `scripts/download_data.py`.

---

## 2. EPA CAMPD / Continuous Emissions Monitoring System (CEMS)

**What it is.** The Clean Air Markets Program Data system publishes hourly emissions data (CO2, NOx, SO2, heat input, gross load) for every regulated fossil power plant in the U.S. since the early 1990s. Coverage is mandatory for plants over a certain size threshold.

**Why it matters.** EIA-930 tells you *how much was generated*. CEMS tells you *how much was emitted*. Their ratio gives you carbon intensity, the central metric for decarbonization.

**Where to get it.**
- Web portal: <https://campd.epa.gov/>
- Manual bulk download page: <https://campd.epa.gov/data/bulk-data-files>
- Programmatic bulk file API (manifest + S3 paths): <https://api.epa.gov/easey/camd-services/bulk-files>
- File download base: <https://api.epa.gov/easey/bulk-files/{s3Path}>
- Reference implementation: <https://github.com/USEPA/cam-api-examples/blob/main/Python/bulk_data_api_demo.py>

**Access notes.**
- **An API key IS required** (free from <https://www.epa.gov/airmarkets/cam-api-portal>). Put it in `.env` as `EPA_CAMD_API_KEY`. The same key works for the manifest endpoint and the bulk-file endpoint.
- You cannot guess URLs. You must first GET the manifest, then look up the `s3Path` for the file you want.
- **Hourly emissions are published as *quarterly* files per state**, not annual. To get a full state-year you need to download all four quarterly files and concatenate. `scripts/download_data.py` handles this.
- A separate "Facility" file (annual) gives metadata (lat/lon, primary fuel, capacity, in-service date).
- The CEMS Facility ID is *not* the same as the EIA Plant Code; you need EIA-860 to cross-reference.

**Schema quirks.**
- **Time stamps are in plant Local *Standard* Time year-round** (no DST adjustment). This is the single most common bug in CEMS analyses. Use a fixed UTC offset (e.g., UTC-8 for California, UTC-6 for Texas), *not* a DST-aware IANA timezone like `America/Los_Angeles`.
- The `Hour` column convention varies between schemas: pre-2023 CSV uses 1–24 (hour-ending); the 2023+ Parquet uses 0–23 (hour-beginning). `scripts/build_parquet_lake.py` normalizes both to hour-beginning.
- A unit (boiler) is not the same as a plant. A plant has multiple units. Most analyses aggregate to plant-hour; some unit-level questions need the raw rows.
- Emissions can be zero or null for hours when the plant is offline; treat these differently than missing data.
- Heat input is in **mmBtu**, not MJ. CO2 mass is in **short tons**, not metric tonnes. Convert with `× 0.9072` if you need metric.

**License.** Public domain (U.S. federal data).

**Phase 1 profiling (CA 2023, bulk API download):**
- Manifest JSON wraps file list in `{"items": [...]}` — not a bare array.
- Downloaded file: `emissions-hourly-2023-ca.csv` (~440 MB); Title Case columns (`Facility ID`, `Unit ID`, `Date`, `Hour`, `CO2 Mass (short tons)`, `Gross Load (MW)`).
- 2,137,368 unit-hour rows; 109 facilities; calendar year 2023-01-01 through 2023-12-31.
- Grain: unit-hour; aggregate to plant-hour by summing CO₂ and load within `(Facility ID, Date, Hour)`.
- Time is plant local standard time (not UTC); `Date` and `Hour` are separate columns.

---

## 3. NOAA / NCEI Weather (ASOS)

**What it is.** The National Centers for Environmental Information host hourly weather observations from thousands of stations across the U.S., including the Automated Surface Observing System (ASOS) at major airports.

**Why it matters.** Electricity demand is driven by weather (heating in winter, cooling in summer). Renewable generation is *defined* by weather (wind speed for wind, irradiance for solar). You cannot honestly analyze the grid without including weather.

**Where to get it.**
- ASOS station listings: <https://www.ncei.noaa.gov/access/services/data/v1>
- LCD (Local Climatological Data): <https://www.ncei.noaa.gov/data/local-climatological-data/>
- Climate Data Online: <https://www.ncdc.noaa.gov/cdo-web/>

**Access notes.**
- Station-by-station downloads are simplest; the API supports CSV pulls
- Most U.S. cities have an ASOS station at the primary airport (e.g., LGA for New York, LAX for Los Angeles)
- For solar irradiance, NREL NSRDB is a better source: <https://nsrdb.nrel.gov/>

**Schema quirks.**
- Time stamps are in *local standard time*, not UTC, not local clock time. (LST never changes for DST.)
- Hourly observations are not exactly at the top of the hour; you may need to round or interpolate.
- Missing values are common in older records (pre-2000).

**License.** Public domain (U.S. federal data).

---

## 4. EIA-860 Plant Inventory

**What it is.** A yearly snapshot of every electric generator in the U.S. — plant ID, location (lat/lon), capacity, primary fuel, in-service date, retirement date, ownership.

**Why it matters.** This is the crosswalk between CEMS facility IDs, EIA-930 generation, and geographic information. You cannot map a plant or assign it to a state without EIA-860.

**Where to get it.**
- Annual zip archives: <https://www.eia.gov/electricity/data/eia860/>

**Access notes.**
- Files are Excel workbooks (yes, in 2026). Each workbook has 10+ sheets; you want `3_1_Generator_Y...` (existing) and `3_2_Generator_Y...` (proposed/retired)
- Plant Code is the key that joins to CEMS and EIA-930

**Schema quirks.**
- The schema changes slightly year over year; column names move around
- A plant can change ownership or be renamed; the Plant Code stays stable
- "Cogen" plants are dual-use and tricky to assign

**License.** Public domain (U.S. federal data).

**Phase 1 profiling (2023 zip):**
- Prior-year archives live at `.../archive/xls/eia860{year}.zip`; `.../xls/` alone returns HTTP 200 HTML for older years.
- Requires `openpyxl` to read Excel; generator sheet `3_1_Generator_Y2023.xlsx`.
- Plant Code is join key to geography; does not match EPA `Facility ID` without a crosswalk.

---

## Optional secondary sources

You may want one or more of these depending on your scope:

- **DSIRE state policy database** — Renewable Portfolio Standards and incentives. <https://programs.dsireusa.org/>
- **LBNL Tracking the Sun** — solar deployment trends, free PDF + data. <https://emp.lbl.gov/tracking-the-sun>
- **EIA-861** — utility-level sales and customer counts (annual)
- **FERC Form 714** — hourly demand for FERC-jurisdictional utilities, sometimes more reliable pre-2015 than EIA-930
- **Climate Action Tracker** — international context if you want to compare U.S. to peers

**EIA natural gas prices (Henry Hub, Phase 0/1 add-on):**
- Series `RNGWHHD` is on endpoint `natural-gas/pri/fut/data/` (spot/futures), **not** `pri/sum`.
- Units: `$/MMBTU`. Monthly frequency aligns to hourly grid data via forward-fill or monthly controls.

---

## Data dictionary template (you will fill this in during Phase 1)

For each dataset you actually use, document:

| Field | Description |
|-------|-------------|
| Source | Full URL |
| Refresh cadence | How often the source updates |
| Access method | API, bulk download, manual scrape |
| Authentication | None, free key, paid |
| License | What you are allowed to do with it |
| Date range covered | From to |
| Granularity | Hourly, daily, annual; plant, BA, state |
| Time zone | UTC, local clock, LST |
| Identifier | The primary key |
| Joinable to | Other datasets and the join key |
| Known gotchas | Schema drift, missing periods, etc. |
