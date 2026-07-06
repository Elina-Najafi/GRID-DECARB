# Phase 1 Navigator — Discovery & Acquisition


- downloading before profiling,
- committing secrets,
- locking scope on assumptions instead of evidence,

The path is **not deterministic**. At each step, something in the data may force a branch. This guide gives you the **cycle** to run regardless:

```
Intent → Execute → Profile → Validate → Document → Commit → Decide next branch
```

---

## Phase 1 in the larger architecture

Before Step 1, ensure the student understands where Phase 1 sits in the end-to-end design. Draw this mentally (or on a whiteboard):

```
┌─────────────────────────────────────────────────────────────────┐
│  ANALYTICAL LAYER (Phases 3–6)                                  │
│  intensity metrics, normalization, sensitivity, memo            │
└───────────────────────────────▲─────────────────────────────────┘
                                │ queries
┌───────────────────────────────┴─────────────────────────────────┐
│  INTEGRATED LAYER (Phase 2)                                     │
│  joined_hourly.parquet, lake.duckdb, UTC-aligned grain          │
└───────────────────────────────▲─────────────────────────────────┘
                                │ ETL / harmonization
┌───────────────────────────────┴─────────────────────────────────┐
│  PROCESSED LAYER (Phase 2)                                      │
│  columnar Parquet per source, typed schemas, version metadata     │
└───────────────────────────────▲─────────────────────────────────┘
                                │ promote + clean
┌───────────────────────────────┴─────────────────────────────────┐
│  RAW LAYER (Phase 1)  ◄── YOU ARE HERE                          │
│  immutable downloads, extract date, source vintage              │
└─────────────────────────────────────────────────────────────────┘
```

**Design principles to reinforce:**

| Principle | What it means in Phase 1 |
|---|---|
| **Immutable raw** | Never edit files in `data/raw/`. Re-download or version with a new filename if needed. |
| **Grain before join** | Document the unit of observation for each source *before* imagining joins. |
| **Timezone is schema** | Time is not a column; it is a contract between datasets. |
| **Scope follows evidence** | Phase 0 is a hypothesis; Phase 1 is the first falsification test. |
| **Document gotchas at source** | Future-you (Phase 2) has no memory; `docs/02_data_sources.md` is the institutional knowledge. |

**Phase 1 deliverable in one sentence:**  
*Prove the core data spine exists, behaves as documented, and supports the scoped question — with written evidence.*

---

## Statistical and engineering concepts for this phase

You do not need inferential statistics in Phase 1. You need **data literacy**:

| Concept | Why it matters now |
|---|---|
| **Unit of observation** | One row = one hour × fuel (EIA-930) vs one hour × unit (CEMS). Joins fail when grains differ. |
| **Population vs sample** | API week sample is a *structural* sample (schema), not a statistical sample (inference). |
| **Coverage** | Calendar completeness: ~8,760 hours/year; missing quarters in CEMS; API pagination gaps. |
| **Missingness mechanism** | Offline plant (true zero) ≠ sensor failure (null) ≠ not in dataset (structural missing). |
| **Schema drift** | 2023 CEMS Parquet vs pre-2023 CSV; EIA battery category split; column renames. |
| **Identifier stability** | EPA `facility_id` ≠ EIA `plant_id`; crosswalk is many-to-many and year-specific. |
| **Provenance** | Who published, when downloaded, which API version — required for reproducibility. |

---

## Pre-flight: before opening the notebook

### Goal
Start Phase 1 on a clean branch with a working environment. No data work until prerequisites are green.

### Git workflow

```bash
git checkout main
git pull origin main
git checkout -b phase-1-discovery
```

Confirm Phase 0 is merged. `main` should contain the completed Phase 0 notebook.

### Validation checklist

| Check | Command / action | Pass criterion |
|---|---|---|
| Environment | `python scripts/check_prerequisites.py` | All `[OK]` including EIA API round-trip |
| Keys present | Inspect `.env` (never commit) | `EIA_API_KEY` and `EPA_CAMD_API_KEY` set |
| Keys not staged | `git status` | `.env` does **not** appear |
| Branch | `git branch --show-current` | `phase-1-discovery` |
| Notebook | Open `student/phase1_discovery_and_acquisition.ipynb` | Launched from repo root |

### Coach prompts

- "What artifact from Phase 0 are we testing today?"
- "If the API returns 403, is that a code bug or a credentials bug? How will you tell?"

### If blocked → branch

| Symptom | Next step |
|---|---|
| Prerequisites fail on Python/libs | Fix `.venv` activation per `docs/00_setup_and_instructor_guide.md` |
| EIA 403 | Re-copy key from email; wait 5 min for new keys |
| EPA key missing | Register at EPA CAMD portal; add to `.env` |
| Git auth fails | HTTPS token or SSH — fix before any data pull |

### Git (after pre-flight passes)

```bash
# No commit yet unless you fixed setup docs
git status   # should be clean or only local .env (untracked)
```

---

## Step 1 — Credentials and API contract (Notebook Part 1)

### Goal
Establish authenticated access to EIA and EPA bulk APIs. Understand that keys are **secrets**, not configuration trivia.

### What the student should understand (senior framing)

API keys are **credentials with abuse limits**. In production you would use a secrets manager; here `.env` + `.gitignore` is the minimum viable discipline. The EIA and EPA APIs are not interchangeable — different auth, pagination, and manifest patterns.

### Execute

1. Verify `EIA_API_KEY` loads in the notebook cell.
2. Register `EPA_CAMD_API_KEY` if not done (CEMS download in Step 5 requires it).
3. Re-run `check_prerequisites.py`.

### Validation checklist

| # | Question | How to verify |
|---|---|---|
| 1 | Is the key loaded? | Notebook prints character count, not the key itself |
| 2 | Is `.env` gitignored? | `git status` never shows `.env` |
| 3 | Does EIA round-trip work? | Prereq script `[OK]` on EIA |

### Common failures

- Trailing space in `.env` value → 403
- Committing `.env` → revoke key immediately if pushed
- Using EPA portal key for EIA endpoint (or vice versa)

### Coach prompts

- "Show me `git status`. What must never appear there?"
- "If a teammate clones this repo, what do they need that is not in git?"

### Git

```bash
# Only if you updated .env.example or docs — NOT .env
git add docs/02_data_sources.md   # only if you added access notes
git commit -m "docs(phase1): note API key setup for CEMS"
```

---

## Step 2 — EIA-930 micro-sample (Notebook Part 2)

### Goal
Profile the **API response contract** on a tiny window (one BA, one week) before any full-year download. This is the single cheapest insurance policy in the project.

### Architecture note

EIA-930 arrives in **long format**: one row per (timestamp × fuel type). The analytical layer needs **wide format** (one row per hour, columns per fuel). Phase 1 should prove the student can pivot manually; Phase 2 automates it.

### Execute

1. Set `BA`, `SAMPLE_START`, `SAMPLE_END` (default CISO / June 2023 week).
2. Run one API request; inspect JSON structure.
3. Complete **TODO 1**: row count, columns, fuel types, units.

### Validation checklist (the four profiling questions)

| # | Question | Red flag |
|---|---|---|
| 1 | Rows returned vs `total` available | `total` ≫ returned rows → pagination required for full pull |
| 2 | Timestamp column and timezone | Ambiguous local vs UTC → document assumption |
| 3 | Unique `fueltype` values | Unexpected categories (e.g. `OTH`, `BAT`) → note for trend analysis |
| 4 | Units of `value` | MWh vs MW confusion later → write it down |

### Statistical / design thinking

- **Do not infer** from one week in June to annual patterns — but **do infer** schema stability from one week.
- Check **duplicates** on `(period, fueltype)` even in the sample; if present in one week, they will poison a full year.

### Coach prompts

- "If you had to download a full year, what loop structure would you need?"
- "What is the grain of this table?"
- "Which column would you use as a join key to CEMS?" *(Answer: none directly — that's a Phase 2 problem; if they say plant ID, correct gently.)*

### If blocked → branch

| Finding | Decision |
|---|---|
| BA code invalid / empty response | Pick another BA from EIA BA list; document in scope revision |
| Rate limit / timeout | Reduce window; use `download_data.py` which has retries |
| Unexpected fuel types | Add to `docs/02_data_sources.md`; do not drop silently |

### Git

```bash
jupyter nbconvert --clear-output --inplace student/phase1_discovery_and_acquisition.ipynb
git add student/phase1_discovery_and_acquisition.ipynb
git commit -m "feat(phase1): profile EIA-930 API sample for chosen BA"
```

---

## Step 3 — Full-year EIA-930 pull (Notebook Part 3)

### Goal
Download one **complete BA-year** into `data/raw/eia930/`. Profile for calendar completeness and pivot long → wide.

### Execute

```bash
python scripts/download_data.py --year 2023 --ba CISO --state CA
```

Adjust `--ba` and `--state` to match the student's scoped geography. Read `scripts/download_data.py` — pagination and skip-if-exists behavior are part of the lesson.

### Validation checklist

| # | Check | Expected | If wrong |
|---|---|---|---|
| 1 | File exists | `data/raw/eia930/{BA}_{year}.csv` | Re-run with network; check API key |
| 2 | Hour coverage | ~8,760 distinct hours in wide pivot | Gap analysis: which months missing? |
| 3 | Duplicates | 0 on `(period, fueltype)` after cleaning | Dedupe policy must be documented |
| 4 | Timestamp parsing | `period` parses as datetime, UTC-aware | Phase 2 join risk |
| 5 | Wide pivot | One row per hour; fuel columns numeric | Aggregation errors visible in row sums |
| 6 | Demand vs generation | Know which series exist in this extract | Cannot compute intensity without both |

### Senior checks (easy to miss)

- **Net generation vs demand:** EIA-930 demand ≠ sum of generation; interchange explains the gap. Student should notice, not smooth over.
- **Negative or zero values:** Legitimate for some fuels at some hours; distinguish from null.
- **Year boundary:** UTC timestamps can split local calendar days — note for later state-level rollups.

### Coach prompts

- "Sum generation columns for one hour. How does it compare to demand?"
- "If you only had this file, could you compute carbon intensity? What's missing?" *(CEMS numerator)*
- "What would you check to know this year is safe to compare to 2024?"

### If blocked → branch

| Finding | Decision |
|---|---|
| < 8,000 hours | Scope revision: exclude year or BA; document gap |
| Schema differs from sample week | Version note in data dictionary; may need year-specific ETL |
| Download too slow | Use class fallback zip if instructor provided; or single year only for v1 |
| Student wants 5 BAs now | **Defer** — prove one BA end-to-end first |

### Git

```bash
# Raw data should NOT be committed if large — check .gitignore
git check-ignore -v data/raw/eia930/CISO_2023.csv   # should be ignored

jupyter nbconvert --clear-output --inplace student/phase1_discovery_and_acquisition.ipynb
git add student/phase1_discovery_and_acquisition.ipynb
git commit -m "feat(phase1): profile full-year EIA-930 for {BA} {year}"
```

---

## Step 4 — CEMS pull and emissions schema (Notebook Part 4)

### Goal
Download one **state-year** of hourly fossil emissions. Profile unit-level grain, time basis, and CO₂ units. Aggregate mentally to plant-hour.

### Execute

```bash
python scripts/download_data.py --year 2023 --state CA --skip eia930 --skip noaa
```

Requires `EPA_CAMD_API_KEY`. Script concatenates four quarterly files.

### Validation checklist

| # | Check | Expected | Red flag |
|---|---|---|---|
| 1 | File format | `.parquet` for 2023+; `.csv` for older years | Wrong reader → garbage dtypes |
| 2 | Unit of observation | unit-hour (facility + unit + hour) | Treating as plant-hour without aggregation |
| 3 | Time columns | `date` + `hour`; **local standard time** | Applying DST-aware timezone |
| 4 | Hour convention | 0–23 (2023+) vs 1–24 (older CSV) | Off-by-one in Phase 2 |
| 5 | CO₂ units | short tons | Reporting as metric tonnes without conversion |
| 6 | Load column | `gross_load_mw` | Confusing with MWh generation |
| 7 | Zero vs null | Offline hours | Dropping zeros removes real information |

### Architecture note for Phase 2

CEMS provides the **numerator** (measured CO₂). EIA-930 provides **denominator context** (generation by fuel at BA level). They do not join on a shared plant key without **EIA-860 + EPA–EIA crosswalk**. Phase 1 only needs to prove CEMS is usable — not to complete the join.

### Coach prompts

- "What is the difference between a facility and a unit? Why does EPA report both?"
- "If CEMS is in local standard time and EIA is UTC, what happens if you merge without converting?"
- "Can you aggregate to plant-hour in five lines of pandas? What aggregation function for CO₂?"

### If blocked → branch

| Finding | Decision |
|---|---|
| Quarterly file missing | Try adjacent year; document EPA publication lag |
| Parquet read fails | Check pyarrow; try CSV path for pre-2023 |
| Facility count surprisingly low | Coverage threshold — note CEMS is fossil large plants, not all generation |
| Student merges to EIA-930 now | **Stop** — that's Phase 2; note risks in reflection |

### Git

```bash
git check-ignore -v data/raw/cems/hourly-ca-2023.parquet

jupyter nbconvert --clear-output --inplace student/phase1_discovery_and_acquisition.ipynb
git add student/phase1_discovery_and_acquisition.ipynb
git commit -m "feat(phase1): profile CEMS hourly emissions for {state} {year}"
```

---

## Step 5 — Cross-source feasibility assessment (not in notebook — navigator adds this)

### Goal
Before locking scope, explicitly assess whether the **planned question** is answerable with the profiled data. This is the senior design review between Parts 4 and 6.

### Questions to answer in a 10-minute student write-up (bullet form)

1. **Geographic alignment:** Does the chosen BA substantially overlap the chosen state for production-based analysis?
2. **Temporal alignment:** Do EIA and CEMS years match? Same calendar year comparability?
3. **Metric feasibility:** Can carbon intensity be computed at BA level from these sources alone, or only after Phase 2 join + crosswalk?
4. **Known blind spots:** Non-fossil generation has no CEMS CO₂ — how will denominator/numerator logic work?
5. **Add-on deferral:** Confirm gas prices, weather, policy are Phase 2+ — not blocking Phase 1 completion.

### Validation gate (navigator sign-off)

| Criterion | Pass? |
|---|---|
| Student can state grain of each source without looking | ☐ |
| Student can explain why CEMS time is not UTC | ☐ |
| Student can name what is missing for intensity metric | ☐ |
| Student has not started plotting "decarbonization trends" | ☐ |

### If feasibility fails

| Issue | Scope revision option |
|---|---|
| BA too small / incomplete | Switch BA or widen to multi-BA later |
| State has little fossil CEMS coverage | Pair with different state or use EIA estimated CO₂ only with caveat |
| 2015–2024 plan but 2015 CEMS is CSV hell | Anchor on 2019–2024 for v1; defer earlier years |

---

## Step 6 — Deferrals and reference sketches (Notebook Part 5)

### Goal
Resist scope creep. Document **intent** for weather and EIA-860 without downloading everything.

### Execute

- Optional paragraph: which NOAA ASOS stations for the BA (airports in demand centers).
- Note EIA-860 for Phase 2 crosswalk.
- List add-ons (gas, NSRDB, DSIRE, EIA-861) with **one line each** on when they enter the pipeline.

### Coach prompts

- "Why did the notebook tell you not to download NOAA yet?"
- "What is the minimum you need in Phase 2 to join plant → state?"

### Git

```bash
git add student/phase1_discovery_and_acquisition.ipynb
git commit -m "docs(phase1): sketch weather stations and Phase 2 data needs"
```

---

## Step 7 — Decision Point 3: Scope revision (Notebook Part 6)

### Goal
Produce a **one-paragraph evidence-based scope revision** comparing Phase 0 plan to Phase 1 reality. This is a formal decision record.

### Required content

1. What stays the same from Phase 0  
2. What changes, and why (cite profiling evidence)  
3. What might still change in Phase 2  

### Example structure (student writes in their own words)

> Phase 0 proposed [metric] for [geography] over [years]. After profiling EIA-930 for [BA] and CEMS for [state], [holds / changes] because [specific evidence: hours, schema, coverage]. Phase 2 risk: [timezone join / crosswalk / incomplete year]. Deferred: [marginal emissions, full national pull].

### Navigator review rubric

| Quality | Good | Weak |
|---|---|---|
| Evidence-linked | "CEMS 2023 has 8,760 hours after unit agg" | "Data looks fine" |
| Honest uncertainty | Names Phase 2 risks | Claims analysis is done |
| Metric clarity | States intensity still headline | Vague "decarbonization" |

### If nothing changed

Student must **justify** why Phase 0 survived contact with data — that is a valid and strong outcome.

### Git

```bash
jupyter nbconvert --clear-output --inplace student/phase1_discovery_and_acquisition.ipynb
git add student/phase1_discovery_and_acquisition.ipynb
git commit -m "feat(phase1): Decision Point 3 scope revision"
```

---

## Step 8 — Institutional documentation (Notebook Part 7)

### Goal
Update `docs/02_data_sources.md` with **discoveries**, not generic copy-paste. This is portfolio-grade data engineering hygiene.

### What to add per source touched

For each gotcha, use the template already in `docs/02_data_sources.md`:

- Source URL  
- Refresh cadence observed  
- Access method used  
- Date range actually pulled  
- Granularity confirmed  
- Time zone **confirmed by profiling**  
- Join keys (known or unknown)  
- Gotchas **you personally hit**  

### Validation

| Check | Pass |
|---|---|
| At least 2 new bullets per source (EIA-930, CEMS) | ☐ |
| Timezone documented in student's own words | ☐ |
| Units documented (MWh, short tons) | ☐ |

### Git

```bash
git add docs/02_data_sources.md
git commit -m "docs(data-sources): Phase 1 profiling gotchas for EIA-930 and CEMS"
```

---

## Step 9 — Reflection and Phase 2 risk register (Notebook Part 8)

### Goal
Convert Phase 1 lessons into an explicit **risk register** for integration. The reflection is not filler — it is the handoff to Phase 2.

### Student answers (coach for depth)

1. **Longest friction source** — API pagination? EPA manifest? Parquet dtypes?  
2. **Biggest Phase 2 risk** — should be timezone or crosswalk in most cases  
3. **Confidence in scope** — hedging is fine if named  

### Navigator: extend reflection to risk register

Ask the student to add three rows:

| Risk | Likelihood | Impact | Mitigation (Phase 2) |
|---|---|---|---|
| CEMS/EIA timezone misalignment | High | Critical | LST→UTC with fixed offset; sanity chart |
| EPA–EIA ID mismatch | Medium | High | Frozen annual crosswalk; unit-level join |
| Incomplete hour coverage | Medium | Medium | Coverage report before any EDA |

### Git

```bash
jupyter nbconvert --clear-output --inplace student/phase1_discovery_and_acquisition.ipynb
git add student/phase1_discovery_and_acquisition.ipynb
git commit -m "feat(phase1): reflection and Phase 2 risk notes"
```

---

## Step 10 — Phase close: PR and definition of done (Notebook Part 9)

### Goal
Merge Phase 1 cleanly. Raw data stays local; repo stays reproducible.

### Pre-PR checklist

| Artifact | Location | Committed? |
|---|---|---|
| Completed Phase 1 notebook | `student/phase1_discovery_and_acquisition.ipynb` | Yes (cleared outputs) |
| Updated data dictionary | `docs/02_data_sources.md` | Yes |
| Scope revision (DP3) | In notebook | Yes |
| Raw EIA-930 year | `data/raw/eia930/` | **No** (gitignored) |
| Raw CEMS year | `data/raw/cems/` | **No** (gitignored) |
| `.env` | repo root | **Never** |

### Git workflow (close phase)

```bash
jupyter nbconvert --clear-output --inplace student/phase1_discovery_and_acquisition.ipynb

git add student/phase1_discovery_and_acquisition.ipynb docs/02_data_sources.md
git status    # sanity: no .env, no data/raw

git commit -m "feat(phase1): complete discovery, sample downloads, scope revision"
git push -u origin phase-1-discovery
```

On GitHub:

1. Open PR: `phase-1-discovery` → `main`  
2. Student reads own diff  
3. Squash and merge  
4. Locally:

```bash
git checkout main
git pull origin main
git branch -d phase-1-discovery
```

### Definition of done

- [ ] Prerequisites green  
- [ ] EIA-930 week sample profiled  
- [ ] EIA-930 full year profiled (wide pivot, hour count)  
- [ ] CEMS full year profiled (unit grain, time basis, CO₂ units)  
- [ ] Decision Point 3 written  
- [ ] `docs/02_data_sources.md` updated with personal gotchas  
- [ ] Reflection includes Phase 2 top risk  
- [ ] PR merged to `main`  

**Only then** → `git checkout -b phase-2-integration`

---

## Troubleshooting playbook (navigator quick reference)

| Symptom | Likely cause | First move |
|---|---|---|
| EIA 403 | Bad key, trailing space, new key not activated | Re-copy key; wait 5 min |
| EIA empty `data` | Wrong BA code or date format | Verify `respondent` facet spelling |
| EIA partial year | Pagination not completed | Use `download_data.py`, not manual one-off |
| EPA download 401/403 | Missing `EPA_CAMD_API_KEY` | Add to `.env` |
| EPA manifest confusion | Guessing S3 paths | Read CAM API demo; manifest first |
| Parquet OOM | Loading full state without columns | `columns=[...]` or `pyarrow` filters |
| "My merge looks wrong" in Phase 1 | Student joining too early | Stop; defer to Phase 2 |
| Student plotting trends | Phase creep | Redirect to profiling tables only |

---

## Decision tree: when to change the roadmap

```
Phase 1 profiling complete?
│
├─ NO → stay in Phase 1; do not open Phase 2 notebook
│
└─ YES → Scope revision written?
         │
         ├─ Coverage < 90% hours → narrow years or change BA/state
         │
         ├─ Schema break 2023/2024 → version-specific ETL plan in data dict
         │
         ├─ CEMS/EIA geography mismatch → adjust production-based scope or
         │                                  document consumption sensitivity for Phase 5
         │
         └─ All gates pass → Phase 2: build Parquet lake for SAME scope first
```

---

## What Phase 2 will ask of Phase 1 (preview — do not execute yet)

When the student asks "what's next?", orient them:

| Phase 1 output | Phase 2 consumption |
|---|---|
| Confirmed BA/year raw CSV | `build_parquet_lake.py --years --bas --states` |
| Documented CEMS time basis | LST → UTC in build script |
| Documented unit grain | Aggregate to plant-hour in build script |
| Scope revision geography | Same flags for first integration pass |
| Risk register | Timezone sanity chart is first Phase 2 validation |

**Rule:** First integration pass uses **the same** BA/state/years as Phase 1. Scale geography only after one clean `joined_hourly.parquet`.

---

## Navigator session plan (suggested 2–3 meetings)

| Session | Duration | Focus |
|---|---|---|
| **A** | 60–90 min | Pre-flight, Steps 1–2, API profiling literacy |
| **B** | 90–120 min | Steps 3–4, full-year profiles, feasibility assessment |
| **C** | 60 min | Steps 6–10, DP3, docs, PR, Phase 2 handoff |

Between sessions: student runs downloads (wall-clock time); commits per step.

---

## Coach question bank (use instead of answers)

**Architecture**
- "What layer are we writing to, and is it immutable?"
- "What is the grain of the table in front of you?"

**Validation**
- "What number would make you distrust this file immediately?"
- "How would you prove this year is complete?"

**Statistics / methods**
- "Are we estimating or describing at this stage?"
- "What confounder would make this profile misleading?"

**Process**
- "What did you document so Phase-2-you does not repeat this debug?"
- "What belongs in git vs what stays local?"

---

## Optional deep-research prompts (if student is blocked)

Only escalate to a research agent if profiling hits a wall not covered in `docs/02_data_sources.md`. Copy one of these:

**EIA-930 API / schema**
> "Document the current EIA Open Data API v2 endpoints for hourly BA fuel-type data: pagination, rate limits, column schema, timezone of `period`, and known fueltype code changes 2019–2025. Include a minimal worked example for one BA-week and one BA-year row counts."

**EPA CAMPD bulk download**
> "Document the EPA CAMD bulk file API manifest workflow for hourly state emissions: authentication, quarterly file naming, 2023 Parquet schema vs pre-2023 CSV, hour column convention, and official guidance on local standard time. Include failure modes for missing quarters."

**BA–state mapping**
> "For production-based grid analysis, how do practitioners map EIA-930 balancing authorities to U.S. states for presentation? List standard approaches, tradeoffs, and 3 examples where state ≠ BA cleanly (e.g. PJM multi-state)."

---

## Handoff sentence for the student

> "Phase 1 is you proving the data is real and writing down its personality. Phase 2 is you making disparate personalities agree on time and IDs. You are not allowed to have opinions about decarbonization until Phase 3 — and even then, they're provisional until stress-tested."

---

*End of Phase 1 Navigator Guide. Next document to produce when ready: Phase 2 Navigator Guide (integration, DuckDB, timezone sanity check, crosswalk).*
