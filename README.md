# Where Is the Grid Actually Decarbonizing?

A real-world, multi-phase data analysis capstone built around U.S. electricity grid data. You play the role of a junior analyst at a (fictional) state Office of Grid Transition. Your director gives you an ambiguous question. You find your own data. You scope your own analysis. You ship a memo a governor could read.

> *"We keep getting contradictory headlines. Some say wind and solar are crushing fossil fuels, some say we are barely moving, some say new gas plants are quietly cancelling out renewable gains. I have to brief the governor in three weeks. Tell me what is actually happening, where, and how confident we can be."*

---

## Findings (this analysis — CISO, 2023 → 2024)

Scope: California ISO (CISO), calendar years 2023 and 2024, EIA-930 generation joined to EPA CEMS emissions.

- **Carbon intensity fell ~18% (191 → 158 kg CO₂/MWh)**, and the decline is *structural* — it survives hydro normalization (−16.4% with hydro held at its two-year average).
- **But demand grew ~3.6%, so only ~37% of new renewable generation displaced fossil fuel** — absolute CO₂ fell only ~10%. The grid is cleaner per MWh faster than it is cutting total emissions.
- **Direction is robust; magnitude is uncertain.** The year-over-year change stays negative under every bootstrap block length, but the interval widens to include zero at monthly-or-longer blocks — two years cannot separate trend from weather.

Full story: [`deliverables/decision_memo.md`](deliverables/decision_memo.md) (one-page BLUF), the [briefing slides](deliverables/briefing_slides.qmd), the [pushback responses](deliverables/response_to_pushback.md), and the phase notebooks in [`student/`](student/).

### Reproduce the analysis

```bash
uv sync                                      # environment
cp .env.example .env                         # add EIA_API_KEY + EPA_CAMD_API_KEY
python scripts/download_data.py              # raw EIA-930 + CEMS (2023, 2024)
python scripts/build_parquet_lake.py         # raw -> Parquet lake + DuckDB views
python scripts/build_joined_hourly.py        # headline data/processed/joined_hourly.parquet
# then run student/phase2 ... phase7 notebooks in order
```

---

## What this project is

This is **not** a tutorial. It is a guided imitation of a real consulting engagement. You will:

- Scope an ambiguous business question into something you can actually answer
- Find, download, profile, integrate, and clean data from four different public sources
- Use SQL (via DuckDB) on Parquet files — the modern analyst's data-engineering stack
- Run iterative EDA in rounds, the way real analysts do
- Hit a moment where the data does not answer your original question, and pivot
- Build a defensible causal/quasi-causal analysis with proper robustness checks
- Produce a decision memo, briefing slides, an interactive map, and a technical appendix
- Push everything to GitHub and host the rendered report on GitHub Pages
- Respond to a pushback round from your "director"

By the end you will have one repository on GitHub that demonstrates, in one artifact, every skill an entry-level data analyst is expected to have.

---

## How this repository is organized

```
grid-decarb-capstone/
├── README.md                       <- you are here
├── docs/                           <- reference materials, read these first
│   ├── 00_setup_and_instructor_guide.md  <- START HERE — full setup + teaching roadmap
│   ├── 01_stakeholder_brief.md     <- the full project brief
│   ├── 02_data_sources.md          <- where the data lives
│   ├── 03_git_workflow.md          <- your Git/GitHub playbook
│   ├── 04_style_guide.md           <- visualization & code conventions
│   ├── 05_glossary.md              <- domain terms (RPS, LMP, BA, ISO, ...)
│   ├── 06_references.md            <- reading list & source citations
│   └── 07_pedagogical_principles.md  <- how to use the hint ladders
├── student/                        <- YOUR work goes here
│   ├── phase0_kickoff_and_scoping.ipynb
│   ├── phase1_discovery_and_acquisition.ipynb
│   ├── phase2_integration_and_sql.ipynb
│   ├── phase3_first_pass_eda.ipynb
│   ├── phase4_the_pivot.ipynb
│   ├── phase5_causal_and_robustness.ipynb
│   ├── phase6_communication.ipynb
│   └── phase7_pushback_and_second_pass.ipynb
├── solution/                       <- reference solutions (peek only after you've tried)
├── solution_site/                  <- Quarto-rendered solution book
├── deliverables/                   <- example final outputs (memos, slides, dashboards)
├── scripts/                        <- reproducible data-fetch and build scripts
│   ├── check_prerequisites.py      <- one-stop "can I start?" environment check
│   ├── download_data.py            <- pulls EIA, EPA CAMPD, NOAA samples
│   ├── build_parquet_lake.py       <- raw -> integrated Parquet + DuckDB
│   ├── make_sample_data.py         <- synthetic data so solutions run without downloads
│   ├── capstone_helpers.py         <- shared helpers used by solution notebooks
│   ├── _build_notebook.py          <- programmatic notebook generator
│   ├── _run_nb.py                  <- run a notebook headless and print errors
│   └── build_all_notebooks.py      <- regenerate every student & solution notebook
├── styles/capstone.mplstyle        <- matplotlib defaults you'll use
├── data/
│   ├── raw/                        <- API downloads (gitignored)
│   ├── processed/                  <- your integrated Parquet lake (gitignored)
│   └── sample/joined_hourly.parquet  <- small synthetic dataset committed to git
│                                      so solution notebooks always run
└── .env.example                    <- copy to .env and fill in your API keys
```

---

## Getting started

> **For the complete, step-by-step setup walk-through (with Windows/Anaconda troubleshooting, first commit/push, and the daily-work pattern), read [`docs/00_setup_and_instructor_guide.md`](docs/00_setup_and_instructor_guide.md). That document is the single starting point. Instructors should read Part 2 as well.**

The quick version is below. If anything goes wrong, switch to the full guide.

### 1. Install the prerequisites

You need:

- **Python 3.11 or newer** ([python.org](https://www.python.org/downloads/) or [conda](https://docs.conda.io/projects/miniconda/))
- **Quarto** ([quarto.org/docs/get-started](https://quarto.org/docs/get-started/)) — for the final rendered report
- **Git** ([git-scm.com](https://git-scm.com/downloads)) and a **GitHub account** ([github.com](https://github.com/signup))
- A code editor — **VS Code** or **Cursor** strongly recommended

### 2. Fork this repository

1. Click **Fork** at the top right of this repo's GitHub page. This creates *your own* copy under your GitHub account.
2. On your fork, click the green **Code** button → copy the HTTPS URL.
3. Open a terminal on your computer and clone your fork:

   ```bash
   git clone https://github.com/YOUR-USERNAME/grid-decarb-capstone.git
   cd grid-decarb-capstone
   ```

### 3. Set up your environment

We recommend [uv](https://docs.astral.sh/uv/) — it is fast, modern, and Pythonic. If you prefer pip + venv, instructions are at the bottom.

```bash
# Install uv if you don't have it
pip install uv

# Create a virtual env from pyproject.toml
uv sync

# Activate it
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate
```

### 4. Set up your API keys

Two free keys are needed:

| Key | Used by | Sign up |
|-----|---------|---------|
| `EIA_API_KEY` | EIA-930 grid data | <https://www.eia.gov/opendata/register.php> |
| `EPA_CAMD_API_KEY` | EPA CEMS emissions | <https://www.epa.gov/airmarkets/cam-api-portal> |

Then:

```bash
# Copy the template
copy .env.example .env       # Windows
# cp .env.example .env       # macOS / Linux
```

Open the new `.env` file in your editor and paste your two keys in. **Never commit this file** — it is already in `.gitignore`.

### 5. Run the one-stop prerequisite check

```bash
python scripts/check_prerequisites.py
```

This script verifies:

- Python version is ≥ 3.11
- All required libraries import cleanly
- The `capstone.mplstyle` loads
- `quarto --version` works
- Your `git config user.name` / `user.email` are set
- Both API keys are present in `.env`
- (Optional) one round-trip call to each API to confirm the keys work

Fix anything it flags before continuing.

### 6. Open Phase 0

```bash
jupyter lab
```

Then open `student/phase0_kickoff_and_scoping.ipynb`. Follow the instructions inside.

---

## How to use the hint ladders

Every phase has 3-tier hint cells next to each exercise. They are collapsed by default. **Do not open them first.** The discipline is:

1. **Try the exercise yourself for at least 10 minutes.** Get stuck. Notice what's confusing.
2. **If still stuck after 10 minutes, open Hint 1** (a nudge — just a question that points you in the right direction).
3. **If still stuck, open Hint 2** (a subgoal — a specific intermediate step).
4. **Only if completely blocked, open Hint 3** (near-pseudocode).

Productive failure ([Kapur, 2008](https://link.springer.com/article/10.1007/s11251-007-9034-5)) is *better learning than instant success.* The hints are there for unblocking; opening them all immediately defeats the purpose.

If after Hint 3 you are still stuck, peek at the solution notebook *for that exercise only* — and immediately type out what you see (do not copy/paste). Then close it and continue.

---

## How to use the reference solution

The `solution/` notebooks are not the "right" answer — they are *one* fully worked-out answer. There are almost always other reasonable paths. The reference solution shows:

- One full working approach with explanations
- Alternative approaches in callout boxes (with the tradeoffs spelled out)
- Common student mistakes
- References to papers/blogs/textbooks for deeper reading

Treat it as a senior analyst's worked example, not a grading key.

---

## The phases at a glance

| Phase | Topic | Hours | Decision Points | Key Skills |
|-------|-------|-------|-----------------|------------|
| 0 | Kickoff & Scoping | 3–5 | 2 | Scoping memos, pre-mortems, environment setup, Git |
| 1 | Discovery & Acquisition | 4–6 | 1 | APIs, bulk downloads, data dictionaries |
| 2 | Integration & SQL | 8–12 | 1 | DuckDB, Parquet, time-zone harmonization, identity resolution |
| 3 | First-Pass EDA | 6–8 | 1 | seaborn objects, Plotly Express, headline-finding |
| 4 | The Pivot | 6–8 | 1 | Confounders, decomposition, pivot memos |
| 5 | Causal & Robustness | 6–8 | 1 | DAGs, regression with controls, sensitivity analysis |
| 6 | Communication | 5–7 | 1 | Decision memo, Quarto slides, Folium / Marimo dashboard |
| 7 | Pushback & Second Pass | 3–5 | — | Defending assumptions, follow-up memo |

**Total: ~40–55 hours.** Roughly 5–6 weeks at 8 hours/week, or a two-week sprint full-time.

---

## When you are done

Your final deliverable is:

1. A `main` branch on your GitHub fork with all eight phases committed
2. A GitHub Pages site rendering your solution as a polished web book (the included GitHub Action handles this automatically)
3. The four artifacts in `deliverables/`: decision memo, briefing slides, interactive map, technical appendix

The repo URL becomes a portfolio piece you can put at the top of your resume.

---

## Fallback: pip + venv

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1     # Windows
# source .venv/bin/activate    # macOS/Linux
pip install --upgrade pip
pip install -e .               # installs from pyproject.toml
```

---

## Acknowledgments

The project structure draws from:
- [Berkeley Data 100](https://ds100.org/) — process book + reproducible Jupyter Book
- [Harvard CS109 capstone](https://cs109.github.io/web/) — milestone-based design
- Microsoft's [Team Data Science Process](https://learn.microsoft.com/en-us/azure/architecture/data-science-process/overview)
- Cassie Kozyrkov's [Decision Intelligence](https://towardsdatascience.com/) writings on memo discipline

The dataset choices and framing were inspired by [Carbon Brief](https://www.carbonbrief.org/), [Our World in Data](https://ourworldindata.org/electricity), and [LBNL Tracking the Sun](https://emp.lbl.gov/tracking-the-sun).
