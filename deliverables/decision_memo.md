# Decision Memo: Is the CISO Grid Actually Decarbonizing?

**To:** Director, Office of Grid Transition
**From:** Analyst
**Date:** July 6, 2026
**Length:** One page

---

## Bottom Line Up Front

CISO's average carbon intensity fell a real, structural **~18% in 2024 (191 → 158 kg CO₂/MWh)** — but because electricity demand grew ~3.6%, only about **a third of the new renewable generation actually displaced fossil fuel**, so absolute CO₂ fell just ~10% and the pace of decarbonization is slower than the per-MWh headline implies.¹

## Three findings

1. **The intensity decline is structural, not a wet-year fluke.** Holding hydro at its two-year average, the drop is still −16.4% (vs −17.6% observed); a controlled daily trend is ≈ −45 kg/MWh per year (p ≈ 1e-6). Hydro was actually a *headwind* in 2024 — 2023 was the wetter year — so the decline happened despite less hydro (see hero chart, `figures/hero_chart.pdf`).

2. **Renewables grew fast, but demand ate most of the gain.** Solar generation rose +20% and wind +22% (renewables +9.6 TWh), yet fossil generation fell only −3.5 TWh. The **displacement share is ~37%** — the other ~63% of new clean energy served rising demand rather than pushing out gas.

3. **The direction is certain; the magnitude is not.** A block bootstrap that respects hourly serial correlation puts the year-over-year change at −33 kg/MWh with a 95% CI of roughly [−7, −65] (−3% to −34%). Every draw is negative, so "the grid got cleaner" is safe — but "3%" and "30%" are both inside the interval.

## Caveats

- Only two years of data, so we are partly comparing a wet-hydro year (2023) to a hot, high-demand year (2024).
- Behind-the-meter rooftop solar (~10–15% of CA consumption per CAISO) is invisible to EIA-930, so the true renewable contribution is understated.
- Emissions are production-based and use a CA-plants-≈-CISO state proxy; a few CA plants belong to other balancing authorities.

## What I would do with more time

- Extend the download to 2018–2022 through the existing pipeline (~2–3 days) to separate structural trend from single-year weather.
- Add HDD/CDD weather normalization using the NOAA data profiled in Phase 1 (~1 day).
- Build the EIA-860 ↔ CEMS facility crosswalk to replace the state proxy with true CISO-footprint emissions (~1 day).

## Reproducibility

Repo `Elina-Najafi/GRID-DECARB`, branch `phase-6-communication`. Rebuild end-to-end: `scripts/download_data.py` → `scripts/build_parquet_lake.py` → `scripts/build_joined_hourly.py`. Analysis in `student/phase2`–`phase6` notebooks; assumptions in `docs/integration_log.md`.

## Footnotes

¹ **Data:** EIA-930 Hourly Grid Monitor (CISO generation by fuel, UTC, 2023–2024); EPA CAMPD/CEMS hourly emissions (CA plants, LST→UTC, 2023–2024); EIA-860 inventory and NOAA ASOS profiled but not yet integrated.
² **Methodology:** average (not marginal) carbon intensity = CEMS CO₂ ÷ EIA total generation; hydro counterfactual = cross-year hour-of-year mean; displacement share = −Δfossil/Δrenewable.
³ **Uncertainty:** 168-hour block bootstrap, 2,000 resamples, 2.5/97.5 percentiles.
