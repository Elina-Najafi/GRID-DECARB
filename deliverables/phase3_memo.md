# Phase 3 — "What I Think I See" Memo (PROVISIONAL)

**To:** Director, Office of Grid Transition
**From:** Analyst
**Re:** First-pass EDA findings — CISO, 2023–2024
**Status:** Provisional. Numbers are directional and pending Phase 4 stress-testing.

---

## Headline (BLUF)

**CISO's average carbon intensity fell ~18% between 2023 and 2024 (191 → 158 kg
CO₂/MWh), and on this data the driver is renewable buildout — solar and wind
generation each grew ~20% — not hydro luck.** In fact hydro *declined* this year,
so the intensity drop happened despite a hydro headwind. The magnitude is real
but the window is short; I want Phase 4 to weather-normalize before we publish a
trend.

---

## Three supporting findings

1. **Renewables grew strongly in absolute terms.** Solar generation rose
   **+20.4%** (37.1 → 44.7 TWh) and wind **+22.0%** (16.4 → 20.0 TWh) from 2023
   to 2024. Gas fell only **−2.7%**. *(Chart: generation mix; renewable-share bars.)*

2. **Carbon intensity and total CO₂ both fell.** Average intensity dropped
   **191.2 → 157.5 kg CO₂/MWh (−17.6%)** and total measured CO₂ fell
   **33.2 → 29.9 Mt (−10.1%)**. *(Chart: carbon intensity over time.)*

3. **Demand grew, so renewables did double duty.** Total generation rose
   **+3.6%**, yet renewable *share* (incl. hydro) moved only **42.4% → 45.9%
   (+3.5 pp)** — a smaller headline than the +20% solar number, because new clean
   MWh served both new demand and displaced gas. *(Chart: renewable share by definition.)*

---

## Three biggest caveats

1. **Two-year window.** One year of change cannot separate structural trend from
   weather. A single dry-hydro / low-solar year could shrink or reverse the drop.
2. **Hydro is the wild card.** 2023 was an unusually wet year; hydro fell 6.7% in
   2024. The intensity story is currently *robust to* hydro, but that also means a
   future wet year would flatter the numbers for reasons unrelated to policy.
3. **Behind-the-meter solar is invisible.** EIA-930 does not see rooftop solar, so
   the true renewable contribution is understated; and the intensity denominator
   (EIA generation) and numerator (CEMS CO₂) come from different reporting
   systems joined under a CA≈CISO state proxy.

---

## Decision Point 5 — advancing to Phase 4 (stress test)

1. **Hydro normalization.** Recompute the trend with year-over-year hydro
   variability removed (counterfactual hydro = cross-year hour-of-year mean).
   Does the structural decline survive when hydro is held constant?
2. **Demand-growth offset / displacement share.** Of the new renewable MWh, what
   fraction displaced fossil generation vs. served new load? This is the honest
   version of the "renewables grew 20%" headline.
3. **Definition sensitivity of "renewable share."** Is a press line like "CISO is
   now ~46% renewable" defensible, or does it swing materially with hydro/nuclear
   inclusion and the BTM-solar blind spot?

## Setting aside (deferred)

1. **Cross-BA national comparison** — too much additional integration for the
   Phase 4 timeline; one BA proven first.
2. **Behind-the-meter modeling** — requires modeling beyond current scope and
   data; document as a known limitation instead.

---

## Chart index

| # | Chart | File / cell |
|---|---|---|
| 1 | Monthly generation mix (stacked area) | `phase3_first_pass_eda.ipynb` TODO 1 |
| 2 | Carbon intensity over time | TODO 2 |
| 3 | Diurnal duck curve (Jul vs Jan) | TODO 3 |
| 4 | Clean-energy share by definition | TODO 4 |
