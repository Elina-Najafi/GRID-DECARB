# Glossary

A working dictionary of grid terms. Skim it once. Come back when you hit a term you don't recognize.

---

## Grid structure

**Balancing Authority (BA)** — the entity responsible for matching electricity supply with demand within a region in real time. Examples: PJM, MISO, CAISO, ERCOT, BPA. Roughly 60 BAs cover the contiguous U.S. EIA-930 reports by BA.

**Independent System Operator (ISO)** / **Regional Transmission Organization (RTO)** — a particular kind of BA that operates a competitive wholesale electricity market. CAISO, ERCOT, MISO, PJM, NYISO, ISO-NE, and SPP are the seven U.S. ISOs/RTOs. The rest of the country (mostly Southeast, Northwest, parts of the Mountain West) runs on bilateral contracts.

**Interconnection** — one of the three large electrically synchronized regions of North America: Eastern, Western, and Texas (ERCOT). Power flows freely within an interconnection and only through specific DC ties between them.

**Transmission** vs **Distribution** — transmission is the high-voltage long-distance grid (typically 100kV–765kV); distribution is the lower-voltage local network that delivers to homes and businesses. EIA-930 is about transmission-level flows. Behind-the-meter solar on a residential roof is not measured by EIA-930.

---

## Generation

**Nameplate Capacity** — the maximum power a generator is rated to produce, in megawatts (MW).

**Capacity Factor** — actual energy produced over a period, divided by maximum possible if the generator ran at nameplate the whole time. Solar PV ≈ 20-30%; onshore wind ≈ 30-45%; nuclear ≈ 90%+; gas combined cycle ≈ 50-60%.

**Dispatchable** vs **Variable** generation — dispatchable plants (gas, coal, nuclear, hydro with reservoir) can be ramped up and down on demand. Variable plants (wind, solar PV) generate when nature lets them.

**Baseload** — generation that runs (nearly) continuously, mostly nuclear and coal historically. The term is somewhat dated; flexible gas is increasingly the modern equivalent.

**Peaker** — a plant that runs only during the highest-demand hours of the year, typically simple-cycle gas or oil. Few operating hours, high marginal cost, often higher emissions per MWh.

**Curtailment** — when renewable generation is *available* but the grid operator does not take it (because the local transmission cannot move it, or local demand is low). CAISO curtailed about 3.4 TWh of solar in 2023.

---

## Energy and emissions metrics

**MWh** (megawatt-hour) — the standard unit of electricity generation or consumption. One MWh ≈ what an average U.S. home uses in a month.

**TWh** (terawatt-hour) = 1,000,000 MWh — the unit for state- or country-level statistics.

**kWh** (kilowatt-hour) = 0.001 MWh — what your electric bill is in.

**Heat Rate** — Btu of fuel input per kWh of electricity output. Lower = more efficient. A modern gas combined-cycle plant has a heat rate around 6,500-7,000; an older coal plant might be 10,000+.

**Carbon Intensity** (kg CO2 / MWh) — emissions per unit of electricity. The headline metric for grid decarbonization. U.S. average ≈ 380 kg/MWh in 2023; varies by state from <50 (VT, WA) to >700 (KY, WY).

**Generation Mix** — the share of total generation by fuel type. Often reported as a stacked area chart over time.

**Renewable Share** — proportion of generation from renewable sources. *What counts as "renewable" varies.* In some accounting frameworks, large hydro counts; in others, it does not. Be precise.

**Carbon-Free Share** — proportion from sources that emit no CO2 at the point of generation. Includes nuclear. Often a more useful metric for decarbonization than "renewable share."

---

## Policy

**Renewable Portfolio Standard (RPS)** — a state-level requirement that utilities source a specified percentage of their electricity from renewable sources by a target year. 30+ states have one, with widely varying targets.

**Clean Energy Standard (CES)** — like an RPS but typically includes nuclear and large hydro.

**Inflation Reduction Act (IRA)** — the U.S. federal law passed August 2022 that significantly expanded clean energy tax credits. Major effects on the grid are still rolling in.

**Production Tax Credit (PTC)** / **Investment Tax Credit (ITC)** — federal tax credits for renewable energy. PTC is per-MWh produced; ITC is per-dollar invested.

**LCOE** (Levelized Cost of Energy) — the total lifetime cost of building and running a generator, divided by total lifetime energy produced. Useful for comparing technologies; less useful for understanding what actually gets dispatched on the grid (which is set by marginal cost, not LCOE).

**Capacity Market** — a market that pays generators to be available, not just to produce. PJM and ISO-NE have well-developed capacity markets; ERCOT famously does not.

---

## Time and weather

**HE (Hour Ending)** vs **HB (Hour Beginning)** — when reporting hourly data, conventions differ. "10:00 HE" means the hour from 9:00 to 10:00. "10:00 HB" means 10:00 to 11:00. EIA-930 uses HB; CEMS uses HE.

**UTC** — Coordinated Universal Time. The reference clock everyone uses for cross-region work.

**Local Clock Time** — the time on a wall clock in a location, including daylight saving. The time CEMS reports.

**Local Standard Time (LST)** — local time without DST. NOAA's hourly weather data uses LST so it does not have the missing-hour-in-spring problem.

**Cooling Degree Days (CDD)** / **Heating Degree Days (HDD)** — sum of degrees above (or below) a reference temperature (typically 65°F) over a day. Demand is a near-linear function of CDD + HDD in most regions.

---

## Acronyms cheat sheet

| Acronym | Means |
|---------|-------|
| BA | Balancing Authority |
| ISO | Independent System Operator |
| RTO | Regional Transmission Organization |
| EIA | U.S. Energy Information Administration |
| EPA | U.S. Environmental Protection Agency |
| NOAA | National Oceanic and Atmospheric Administration |
| NREL | National Renewable Energy Laboratory |
| LBNL | Lawrence Berkeley National Laboratory |
| FERC | Federal Energy Regulatory Commission |
| NERC | North American Electric Reliability Corporation |
| CEMS | Continuous Emissions Monitoring System |
| CAMPD | Clean Air Markets Program Data |
| ATB | (NREL) Annual Technology Baseline |
| RPS | Renewable Portfolio Standard |
| CES | Clean Energy Standard |
| IRA | Inflation Reduction Act |
| LCOE | Levelized Cost of Energy |
| LMP | Locational Marginal Price |
| GW / MW / kW | Gigawatt, Megawatt, Kilowatt — units of power |
| GWh / MWh / kWh | Units of energy (power × time) |

---

## A note on terms

Energy people use the same word to mean different things. "Renewable" varies by state law. "Clean" varies by who is talking. "Capacity" can mean nameplate, accredited, or net summer rating. In a deliverable, **always define your terms in a footnote on first use.** Real analysts get caught when they use a word imprecisely.
