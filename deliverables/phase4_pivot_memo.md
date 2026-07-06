# Phase 4 — Pivot Memo

**To:** Director, Office of Grid Transition
**From:** Analyst
**Re:** Stress-testing the Phase 3 headline — CISO, 2023–2024
**Status:** Revised reading. Supersedes the Phase 3 BLUF.

---

## What I thought (Phase 3)

CISO's average carbon intensity fell about **18% (191 → 158 kg CO₂/MWh)** from
2023 to 2024. Paired with solar generation up +20% and wind up +22%, the natural
reading was clean, structural decarbonization: renewables displacing gas. My
Phase 3 memo already flagged that a two-year window and hydro variability were
the things to test — so I tested them.

## What the data is telling me now

**Stress test 1 — hydro normalization (the finding survived).** I recomputed
carbon intensity holding hydro at its 2-year, hour-of-year average, keeping CO₂
fixed. The decline barely moves:

| | 2023 | 2024 | Change |
|---|---|---|---|
| Actual intensity | 191.2 | 157.5 | **−17.6%** |
| Hydro-normalized | 187.7 | 157.0 | **−16.4%** |

Only ~9% of the drop is attributable to hydro variability. This was the test most
likely to break the headline, and it didn't — the per-MWh decline is structural,
not a wet-year artifact. (Note: 2023 was actually the *wetter* hydro year; hydro
fell 6.7% in 2024, so it was a mild headwind, not a tailwind.)

**Stress test 2 — demand decomposition (this is the pivot).** Splitting the
year-over-year change:

- Renewable generation (SUN+WND+WAT): **+9.6 TWh (+12.3%)**
- Fossil generation (NG+COL+OIL+OTH): **−3.5 TWh**
- Total demand: **+6.7 TWh (+3.6%)**
- **Displacement share = −Δfossil / Δrenewable = ~37%**

Only about a third of the new renewable generation displaced fossil fuel; the
other ~63% served new demand (plus a small nuclear increase). That is why
absolute CO₂ fell only **~10%** even though *intensity* fell ~18%.

## What the revised headline should be

**The grid is genuinely getting cleaner per unit of energy, but demand growth is
eating most of the renewable gains — only ~37% of new clean generation actually
displaced fossil fuel, so absolute emissions are falling far more slowly than the
intensity headline suggests.**

## Behind-the-meter (BTM) solar caveat

One large blind spot cuts the *other* way. EIA-930 does not see most
behind-the-meter rooftop solar; CAISO estimates BTM at ~10–15% of California
electricity consumption. Because BTM solar suppresses metered daytime demand, our
grid-only view likely *understates* the true renewable contribution and
*overstates* residual demand. I am handling this by citing the CAISO figure as a
documented limitation rather than modeling it — the right call for the timeline.

## Implications for the deliverable

- The carbon-intensity chart stays, but no longer stands alone — it must be shown
  next to the displacement-share chart and an absolute-CO₂ trend.
- The "demand is growing" point is promoted from footnote to headline.
- Any "renewables grew ~20%" statement must carry the "~37% displaced fossils"
  qualifier.

## What I do next

1. Report intensity, absolute CO₂, and demand trends **side by side** so the
   dilution is visible at a glance.
2. Keep the BTM caveat attached to every renewable-share claim.
3. Carry the displacement framing into Phase 5 (robustness / uncertainty) — e.g.
   block-bootstrap confidence intervals on the displacement share and the
   intensity change.

---

## Decision Point 6 — revised headline (BLUF for the final memo)

> CISO's carbon intensity fell a structural ~18% from 2023 to 2024 (it survives
> hydro normalization), but because demand grew ~3.6%, only ~37% of new renewable
> generation displaced fossil fuel — so absolute CO₂ fell only ~10%, and real
> decarbonization is proceeding more slowly than the per-MWh headline implies.
