# Phase 0 — R&D Brainstorm Summary & Decisions

> Working notes from the team's Phase-0 framing discussion for the Office of Grid Transition brief
> (*"Where is the grid actually decarbonizing?"*). This is a planning artifact, not curriculum.
> It captures the good ideas, the arguments, the tradeoffs, and the decisions we have locked so far.

---

## 1. Why the headlines contradict each other (the core insight)

The director's whiplash comes from three different claims being presented as one:

- **"Wind & solar crushed fossil fuels"** → a *national, generation-share* claim.
- **"New gas plants cancel renewable gains"** → a *capacity-additions / forward-looking* claim.
- **"On track / off track for net zero"** → a *trajectory-vs-target* claim.

They are not contradictory; they answer different questions. **Our entire value-add is forcing the question to be precise.** The director's worst case — *"being precisely wrong about the wrong question"* — is literally the gap between these definitions.

---

## 2. Terminology we locked (familiarization)

- **The grid is not one grid.** 3 interconnections (Eastern, Western, ERCOT), ~66 Balancing Authorities (BAs: PJM, MISO, CAISO, ERCOT…). A BA matches supply/demand second-by-second. **Electricity does not respect state lines**, so "a state's emissions" is ambiguous (produced-in vs consumed-in).

- **Three legitimate definitions of "decarbonizing," which can disagree in the same year:**

  | Metric | Measures | Failure mode |
  |---|---|---|
  | Renewable / clean share (%) | structural fuel-mix shift | can rise while *absolute* emissions also rise (demand grows faster) |
  | **Carbon intensity (kg CO₂/MWh)** | emissions per unit electricity | can fall while *absolute* emissions stay flat |
  | Absolute emissions (tonnes) | total atmospheric impact | can fall for a recession, not a transition |

- **Average vs. marginal emissions** (most-misunderstood concept in the field):
  - **Average (AEF)** = total emissions ÷ total generation → right for "what *is* the footprint" and for retrospective reporting.
  - **Marginal (MEF)** = emissions of the *next* plant that ramps when load changes → right for "what if I add an EV / data center."
  - They are nearly uncorrelated; optimizing one can worsen the other. **We use average for v1**; marginal is the deferred "data-center" question.

- **Production-based vs consumption-based** accounting differ because BAs import/export. EIA-930 "Net Generation" ≠ "Demand" because of interchange.

---

## 3. What "actually" means — the confounders (the heart of the project)

A measured emissions drop may not be "real decarbonization." Ranked register of why:

1. **Cheap gas, not virtue.** ~60% of the 2005–2015 U.S. power-CO₂ drop was coal→gas switching driven by the shale price collapse; ~30% wind; ~10% other. If gas prices rise (EIA forecasts Henry Hub → $4.60 by 2027), some of this reverses. **Must control for gas prices.**
2. **Weather / hydro luck.** Hydro swings ±20% YoY on rainfall/snowpack; a "greener" year may just be a wet/mild one. → **weather normalization** (this is the planted Phase-4 pivot — make discoverable, don't give away).
3. **Moving denominator.** Demand is growing fastest since 2000 (data centers ~55% of 5-yr peak growth + reshoring + electrification + EVs). Renewables can grow while *absolute* emissions rise.
4. **Imports/exports.** A clean-looking state may import dirty power; consumption claims need flow-tracing.
5. **Aggregation paradox (Simpson's / ecological fallacy).** A national trend can reverse at state level. Since the director wants state-by-state answers, **build bottom-up (plant → BA → state → national)** and never infer one level from another. → also why every headline number needs a confidence interval.

---

## 4. Data sources

### Core (committed — the spine)
| Source | Role |
|---|---|
| EIA-930 Hourly Grid Monitor | generation by fuel, demand, interchange, by BA, hourly (the denominator) |
| EPA CAMPD / CEMS | hourly CO₂ by fossil plant (the numerator) |
| EIA-860 Plant Inventory | crosswalk: plant → state, lat/lon, fuel, capacity, dates |
| NOAA / NCEI ASOS weather | temperature → demand; needed for weather normalization |

**80% of engineering risk** is in three known quirks: CEMS **Local Standard Time** (no DST), CEMS Plant-ID ≠ EIA Plant-Code join, and EIA-930 UTC vs CEMS LST alignment.

### Add-ons promoted into v1 (director's decisions)
1. **Natural gas prices (Henry Hub + regional)** — free via EIA Open Data API. Separates "cheap gas" from real decarbonization. *Single most important add-on.*
2. **NREL NSRDB (solar irradiance) + wind resource** — purpose-built for the "new solar vs sunny weather" normalization (ASOS is a weak solar proxy).
3. **State policy / RPS data (DSIRE, LBNL RPS/CES)** — enables a "policy-vs-outcome" cut. Timely: 2025–26 landscape is *reversing* (RPS repeals/suspensions, IRA credits under threat).
4. **Demand drivers (EIA-861 sales/customers; data-center & reshoring context)** — the denominator story; lets us separate "less demand" from "cleaner supply."

### Considered and (for v1) deferred — documented per director's "show me what you rejected"
- **Agriculture chain** (drought → hydro vs. irrigation water-rights → emissions): the drought→hydro link is genuinely relevant and folds into weather normalization; the broader ag/ethanol/biomass angle is deferred.
- **EV registrations**, **interconnection-queue data**, **industrial production / reshoring indices**, **population/ACS** — kept as context or appendix, integrated only if they change a number.

**Discipline rule:** an add-on earns its place only if it *changes a number the director sees or our confidence in it*. Otherwise it goes in the "considered and rejected" appendix (itself a deliverable).

---

## 5. Decisions locked

| Decision | Choice | Rationale |
|---|---|---|
| Headline metric | **Carbon intensity (kg CO₂/MWh)** | survives the "does it reverse?" test; report share + absolute as sensitivity |
| Geographic resolution | **Analyze at BA, present at state** | physically correct underneath, answers the press's state questions on top |
| Average vs marginal | **Average for v1** | correct for a retrospective; marginal named as deferred data-center question |
| Gas prices | **Include** | free, and the biggest confounder |
| Add-ons in v1 | **Gas prices, NSRDB, policy/RPS, demand drivers** | each changes an answer or our confidence |
| Hydro normalization | **Build data so it's possible; let finding emerge** | the project's central learning moment |

---

## 6. Proposed Phase-0 roadmap (decision gates)

Run Phase 0 as structured R&D with gates where we choose together before any code:

- **Gate A — Frame & vocabulary lock.** Define the terms; confirm the working headline.
- **Gate B — Scope commitment.** Time window, geography, generator categories (nuclear "clean"? large hydro "renewable"? behind-the-meter solar?).
- **Gate C — Confounder register.** Ranked confounders, each with a planned control.
- **Gate D — Data-source commitment.** Core-4 + chosen add-ons + "rejected" appendix.
- **Gate E — Pre-mortem & risk plan.** ≥5 failure modes + mitigations.
- **Gate F — One-paragraph commitment memo** to the director (approval to start Phase 1).

---

## 7. Top risks (pre-mortem flavor)

1. CEMS Local-Standard-Time bug silently corrupts the CEMS↔EIA-930 join → mitigate with an early timezone sanity-check chart.
2. Scope creep into forecasting → the brief says *"I do not want a forecast"*; hold the line.
3. Attribution overconfidence → crediting renewables for what cheap gas did.
4. Aggregation paradox → reporting a national number that's false at state level.
5. Getting attached to a hypothesis before the data argues back.

---

## 8. Curated references (inspiration)

**Field & best-in-class reporting**
- Ember — Global Electricity Review 2026: <https://ember-energy.org/latest-insights/global-electricity-review-2026/>
- Carbon Brief — "UK's electricity was cleanest ever in 2024": <https://cb.2x2.graphics/post/analysis-uks-electricity-was-cleanest-ever-in-2024>
- Electricity Maps live app: <https://app.electricitymaps.com/>
- WRI — State of Climate Action: <https://publications.wri.org/state_of_climate_action/assessment-of-progress-by-sector>

**Metric subtleties (average vs marginal)**
- WattTime — Average vs. Marginal: <https://watttime.org/data-science/data-signals/average-vs-marginal/>
- Electricity Maps — on marginal signals: <https://www.electricitymaps.com/resources/publications/optimizing-electricity-consumption-with-a-marginal-signal-may-not-reduce-its-carbon-footprint>

**Confounders (our methodological blueprint)**
- "Turning the corner" — state-level CO₂ decomposition 1990–2015: <https://iopscience.iop.org/article/10.1088/1748-9326/ab3080>
- PPCA — coal-to-gas switch: <https://poweringpastcoal.org/insights/coal-to-gas-switch-slashes-u-s-power-sector-co2/>
- EIA — gas surpasses coal (fuel switching): <https://www.eia.gov/todayinenergy/detail.php?id=25392>
- PNNL — utility planning with climate variability: <https://www.pnnl.gov/sites/default/files/media/file/Final%20Report%206_7_2023.pdf>
- EnergyStar — weather normalization method: <https://portfoliomanager.energystar.gov/pdf/reference/Climate%20and%20Weather.pdf>

**Demand-side / current trends**
- EIA — Jan-2026 load forecast (data centers): <https://www.eia.gov/pressroom/releases/press582.php>
- Grid Strategies — National Load Growth Report 2025: <https://gridstrategiesllc.com/wp-content/uploads/Grid-Strategies-National-Load-Growth-Report-2025.pdf>
- TCW — "More than just data centers" (reshoring): <https://www.tcw.com/insights/2025/2025-07-14-americas-thirst-for-power>
- Goldman Sachs — data-center demand to double by 2027: <https://www.goldmansachs.com/insights/articles/us-data-center-power-demand-projected-to-double-by-2027>

**Policy data**
- DSIRE summary maps (quarterly): <https://dsireusa.org/resources/detailed-summary-maps/>
- LBNL — RPS/CES status update: <https://emp.lbl.gov/publications/us-state-renewables-portfolio-clean-0>
- NC Clean Energy — 50 States of Power Decarbonization: <https://nccleantech.ncsu.edu/wp-content/uploads/2025/05/Q1-25-PowerDecarb-Exec-Final.pdf>

**Statistical traps**
- Ecological fallacy / Simpson's paradox: <https://en.wikipedia.org/wiki/Ecological_fallacy>

**Data-source homes**
- EIA Open Data API: <https://www.eia.gov/opendata/>
- EPA CAMPD: <https://campd.epa.gov/>
- NREL NSRDB: <https://nsrdb.nrel.gov/>
