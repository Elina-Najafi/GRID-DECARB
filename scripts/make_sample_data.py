"""Generate a small, realistic synthetic dataset that ships with the repo.

Used by the solution notebooks so they can execute end-to-end *before* the
student has downloaded real data. Also used by the Quarto build action so
the rendered solution site has actual charts instead of placeholders.

The synthetic data is intentionally constructed to embody the planted
pedagogical gotcha:
  - 2024 is a wet hydro year vs 2023 (drives most of the apparent CI drop)
  - 2024 has ~5% higher demand than 2023 (the offset for renewable growth)
  - Solar and wind grow ~12% year-over-year (real renewable build-out)
  - Fossil generation falls modestly (real but smaller than headlines suggest)

Run from the repo root:
    python scripts/make_sample_data.py

Writes:
    data/sample/joined_hourly.parquet   (committed to git)

This file is small (~5-10 MB) and the layout matches what
`scripts/build_parquet_lake.py` would produce on real data, so the solution
notebooks can swap in real data later by just changing one path.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "sample"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT = OUT_DIR / "joined_hourly.parquet"

rng = np.random.default_rng(20261105)


def _hour_of_day_shape(hours_local: np.ndarray, fuel: str) -> np.ndarray:
    """Return a [0, 1] shape modulating a fuel's output over a 24-hour cycle."""
    h = hours_local
    if fuel == "SUN":
        # Bell curve peaking at hour 13 local
        s = np.exp(-0.5 * ((h - 13) / 3.2) ** 2)
        return s
    if fuel == "WND":
        # Slight nighttime peak
        return 0.6 + 0.4 * np.sin((h - 4) / 24 * 2 * np.pi)
    if fuel == "WAT":
        # Mid-evening peak (dispatchable)
        return 0.55 + 0.45 * np.exp(-0.5 * ((h - 19) / 4) ** 2)
    if fuel == "NG":
        # Strong morning + evening peaks
        morn = np.exp(-0.5 * ((h - 8) / 2.5) ** 2)
        eve  = np.exp(-0.5 * ((h - 19) / 2.5) ** 2)
        return 0.4 + 0.6 * np.maximum(morn, eve)
    if fuel == "NUC":
        return np.ones_like(h, dtype=float)
    return 0.5 + 0.0 * h


def _seasonal_shape(day_of_year: np.ndarray, fuel: str) -> np.ndarray:
    doy = day_of_year
    if fuel == "SUN":
        # Sine peaking in summer (around day 172)
        return 0.55 + 0.45 * np.cos((doy - 172) / 365 * 2 * np.pi)
    if fuel == "WND":
        # Higher in spring (around day 90)
        return 0.55 + 0.45 * np.cos((doy - 90) / 365 * 2 * np.pi)
    if fuel == "WAT":
        # Snowmelt peak in late spring (around day 130)
        return 0.4 + 0.6 * np.exp(-0.5 * ((doy - 130) / 60) ** 2)
    if fuel == "NG":
        # Summer peak (cooling load)
        cool = np.exp(-0.5 * ((doy - 200) / 40) ** 2)
        heat = np.exp(-0.5 * (((doy - 365) % 365 - 20) / 35) ** 2)
        return 0.45 + 0.45 * cool + 0.20 * heat
    if fuel == "NUC":
        return np.ones_like(doy, dtype=float) - 0.05 * np.exp(-0.5 * ((doy - 260) / 18) ** 2)  # outage notch
    return np.ones_like(doy, dtype=float)


def _generate_year(year: int) -> pd.DataFrame:
    n_hours = 366 * 24 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 365 * 24
    idx = pd.date_range(f"{year}-01-01 00:00", periods=n_hours, freq="h", tz="UTC")
    h_local = ((idx.hour - 8) % 24).to_numpy()        # CISO is UTC-8 (PST)
    doy = idx.dayofyear.to_numpy()

    # Year-over-year scale factors — this is where the planted gotcha lives
    if year == 2023:
        ren_scale = 1.0
        demand_scale = 1.0
        hydro_scale = 0.85     # 2023 was a slightly drier year
    elif year == 2024:
        ren_scale = 1.12       # +12% renewables yoy (matches typical CISO build-out)
        demand_scale = 1.05    # +5% demand (record heat + AI load)
        hydro_scale = 1.30     # 2024 was a notably wet year — the pivot mover
    else:
        ren_scale = 1.0 + 0.07 * (year - 2023)
        demand_scale = 1.0 + 0.02 * (year - 2023)
        hydro_scale = 1.0

    # Base levels in MWh per hour (very loosely CISO-like)
    base = {
        "NG":  10500,
        "SUN":  4500 * ren_scale,
        "WND":  1500 * ren_scale,
        "WAT":  1700 * hydro_scale,
        "NUC":  2200,
        "COL":   50,
        "OIL":   80,
        "OTH":   500,
    }

    out = {"timestamp_utc": idx}
    for fuel, lvl in base.items():
        shape_hod = _hour_of_day_shape(h_local, fuel)
        shape_doy = _seasonal_shape(doy, fuel)
        noise = rng.normal(loc=1.0, scale=0.06, size=n_hours)
        out[fuel] = np.clip(lvl * shape_hod * shape_doy * noise * demand_scale, 0, None)

    df = pd.DataFrame(out)

    # Demand is the sum; carbon intensity uses CEMS emissions over total generation
    fuels = ["NG", "SUN", "WND", "WAT", "NUC", "COL", "OIL", "OTH"]
    df["total_actual"] = df[fuels].sum(axis=1)
    # Emission factors (kg CO2 / MWh) — approximate
    ef = {"NG": 410, "COL": 900, "OIL": 700, "OTH": 200,
          "SUN": 0, "WND": 0, "WAT": 0, "NUC": 0}
    co2_kg_per_hour = sum(df[f] * ef[f] for f in fuels)
    df["co2_tonnes"] = co2_kg_per_hour / 1000.0
    df["fossil_load_mw"] = df[["NG", "COL", "OIL", "OTH"]].sum(axis=1)
    df["carbon_intensity_kg_per_mwh"] = np.where(
        df["total_actual"] > 0,
        co2_kg_per_hour / df["total_actual"],
        np.nan,
    )
    df["ba_code"] = "CISO"
    return df


def main():
    frames = [_generate_year(y) for y in (2023, 2024)]
    df = pd.concat(frames, ignore_index=True)

    df.to_parquet(OUT, index=False)
    print(f"Wrote {OUT} ({OUT.stat().st_size / 1e6:.1f} MB, {len(df):,} rows)")

    # Quick sanity-print so the generator can be eyeballed
    annual = df.assign(year=df["timestamp_utc"].dt.year).groupby("year").agg(
        ci_mean=("carbon_intensity_kg_per_mwh", "mean"),
        total_twh=("total_actual", lambda x: x.sum() / 1e6),
        sun_twh=("SUN", lambda x: x.sum() / 1e6),
        wat_twh=("WAT", lambda x: x.sum() / 1e6),
        ng_twh=("NG", lambda x: x.sum() / 1e6),
    )
    print()
    print(annual.round(1).to_string())
    print()
    delta_ci = annual["ci_mean"].diff().iloc[-1]
    pct = delta_ci / annual["ci_mean"].iloc[0] * 100
    print(f"Observed delta carbon intensity (2024 vs 2023): "
          f"{delta_ci:+.1f} kg/MWh ({pct:+.1f}%)")


if __name__ == "__main__":
    main()
