# Phase 5 — Uncertainty Memo (Decision Point 7)

**To:** Director, Office of Grid Transition
**From:** Analyst
**Re:** How confident should we be in the carbon-intensity decline? — CISO, 2023–2024

---

## The number, with its uncertainty

The year-over-year change in average carbon intensity is **−33 kg CO₂/MWh**
(191 → 158). A block bootstrap that respects hourly serial correlation gives:

| Block size | Δ mean (kg/MWh) | 95% CI | As % of 2023 |
|---|---|---|---|
| 24 h (daily) | −33.5 | [−57.0, −17.8] | −17.6% |
| 168 h (weekly) | −32.9 | [−65.3, −6.6] | −3% to −34% |

The weekly-block interval is the honest one: it is wide, but **every bootstrap
draw is negative**, so the *direction* is not in doubt.

## 1. What is decision-relevant

**The magnitude of the drop, not its sign.** "CISO got cleaner per MWh in 2024"
is safe to state. But the 95% CI spans roughly −3% to −34% — a "3% structural
improvement" and a "30% improvement" are both consistent with the data and imply
very different narratives for the governor. **Lead with the range, not a single
number.** A supporting daily trend regression (controlling for hydro share) gives
≈ **−45 kg/MWh per year, p ≈ 1e-6**, i.e. strongly non-zero and, if anything,
steeper once hydro is held fixed.

## 2. What is noise (acknowledge, don't lead with)

The *absolute level* of intensity is sensitive to scope choices, but the
*year-over-year percentage* is not:

| Variant | 2023 | 2024 | YoY |
|---|---|---|---|
| Base (CEMS / EIA total) | 191 | 158 | −17.6% |
| Hydro-normalized (2-yr avg) | 188 | 157 | −16.4% |
| +13% behind-the-meter solar in denominator | 169 | 139 | −17.6% |
| +10% upstream methane in numerator | 210 | 173 | −17.6% |

Behind-the-meter solar and upstream methane are ~multiplicative: they shift the
level 10–13% but leave the trend essentially unchanged. Only hydro normalization
touches the relative headline, and only by ~1 point. These belong in a footnote.

## 3. What could be reduced, and how fast

The dominant uncertainty is the **two-year window** — with only two years we are
comparing two weather draws (wet-hydro 2023 vs hot 2024). Extending the download
to **2018–2022** through the existing `download_data.py` → `build_parquet_lake.py`
→ `build_joined_hourly.py` pipeline (~2–3 days incl. the large CEMS pulls) would
shrink the CI materially and separate a multi-year structural trend from
single-year weather. A weather (HDD/CDD) normalization using the NOAA data
profiled in Phase 1 is the next-best addition (~1 day).

## Bottom line for the governor

> CISO's electricity got cleaner per unit of energy in 2024 — by somewhere
> between a few percent and about a third, most plausibly ~15–18% — and the
> decline is structural (it survives hydro normalization and a controlled trend
> test). The wide range reflects having only two years of data; it is the one
> caveat that would change the story if it broke the other way.
