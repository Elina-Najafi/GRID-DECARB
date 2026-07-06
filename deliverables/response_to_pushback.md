# Response to Pushback — CISO Decarbonization Memo

**From:** Analyst, Office of Grid Transition
**Re:** Three comments received via the director (renewables trade group, gas consultant, academic reviewer)
**Date:** July 6, 2026

Thank you for the review. I take all three points as legitimate. Below I triage each
against four tests — is it factually correct, is it decision-relevant, is it fixable
now, and what is the source's motivation — and then respond. Two points I have folded
into the memo as caveats; the third exposed a real overstatement in my uncertainty
claim, which I have corrected.

## Triage summary

| # | Topic | Factually correct? | Decision-relevant? | Fixable now? | Motivation |
|---|---|---|---|---|---|
| 1 | Behind-the-meter (BTM) solar excluded | Yes | Not to the direction (bias favors renewables) | Partly — stronger caveat | Renewables trade group (advocate) |
| 2 | Displacement ignores gas grid services | Yes | Yes, to interpretation | Yes — framing caveat | Gas-industry consultant (advocate) |
| 3 | 168-h blocks understate the standard error | Yes | **Yes — strongest point** | Yes — sensitivity + softened claim | Academic reviewer (rigor) |

## Response to #1 — BTM solar (partially accept; conclusion unchanged)

You are right that EIA-930 does not capture behind-the-meter solar and that CAISO
estimates it near 13% of California consumption. But the omission cuts *in your
favor*: BTM solar is zero-carbon generation missing from my denominator, so including
it would push carbon intensity **down** and displacement share **up** — it makes the
grid look cleaner, not dirtier, and therefore cannot reverse the finding. It also
largely cancels in the *year-over-year* comparison because the same gap exists in both
2023 and 2024. I have sharpened the memo caveat to state the direction of the bias and
that the true renewable contribution is likely *larger* than reported. Fully
re-baselining the absolute numbers would need a dedicated BTM dataset (e.g. LBNL
Tracking the Sun) and a separate timeline.

## Response to #2 — Gas grid services (accept as a framing caveat)

This is a fair guardrail and I have added it to the memo. "Displacement share ~37%" is
an **energy-accounting** statement — how many fossil MWh were pushed out — not a
**capacity** or **reliability** statement. It does not claim the gas fleet can shrink
by 37%; ramping, operating reserves, and reactive power can keep gas capacity online
even as its energy output falls. The analysis is scoped to emissions per MWh and MWh
displaced, and the memo now says so explicitly so the figure is not misread as a
retirement target.

## Response to #3 — Autocorrelation / block length (accept; I overstated significance)

You are correct, and I tested it directly. Sweeping the bootstrap block length leaves
the **point estimate essentially fixed** but widens the interval until it includes
zero:

| Block length | # blocks | YoY Δ (kg/MWh) | 95% CI | Excludes 0? |
|---|---:|---:|---|---|
| 24 h (1 day) | ~364 | −34 | [−58, −18] | yes |
| 168 h (1 week) | ~52 | −34 | [−66, −7] | yes |
| 720 h (30 days) | ~12 | −34 | [−81, +11] | **no** |
| 2160 h (90 days) | ~4 | −30 | [−91, +27] | **no** |

My Phase 5 "the drop excludes zero" claim relied on weekly blocks and was too strong.
With only two years of data we have ~1–2 annual-scale blocks, so annual persistence
(hydrology, retirement cycles) is genuinely *unresolvable* from this sample — which is
why the memo's dominant caveat has always been "two years cannot separate trend from
weather." I have accordingly softened the memo from "statistically distinguishable
from zero" to "the point estimate is robustly negative across block lengths, but its
magnitude and significance depend on assumed persistence." The stronger robustness
evidence remains the **hydro-normalization**, which removes the largest source of
annual persistence and leaves the decline nearly intact (−16.4% vs −17.6%). The
correct fix is a five-year baseline, which I have moved up the "what I'd do next" list.

---

*Method note: block-length sensitivity computed in `student/phase7_pushback_and_second_pass.ipynb` (168-h bootstrap in `student/phase5_causal_and_robustness.ipynb`).*
