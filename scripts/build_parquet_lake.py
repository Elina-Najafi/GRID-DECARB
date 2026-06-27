"""Promote raw downloads in data/raw/ to a clean Parquet lake at data/processed/.

This is one of the project's central artifacts. After Phase 2 it should be
runnable end-to-end and produce the same output every time.

Usage:
    python scripts/build_parquet_lake.py
    python scripts/build_parquet_lake.py --years 2022 2023 --bas CISO ERCO
"""
from __future__ import annotations

import argparse
from datetime import timedelta, timezone
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
PROC.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------
# Step 1 — EIA-930: long → wide, UTC-indexed, one parquet per BA-year
# ---------------------------------------------------------------------

def build_eia930(years: list[int], bas: list[str]) -> None:
    for ba in bas:
        for year in years:
            src = RAW / "eia930" / f"{ba}_{year}.csv"
            dst = PROC / "eia930" / f"{ba}_{year}.parquet"
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not src.exists():
                print(f"[eia930] SKIP {src.name} (not downloaded)")
                continue
            if dst.exists():
                print(f"[eia930] OK   {dst.name} (already built)")
                continue

            df = pd.read_csv(src)
            df["period"] = pd.to_datetime(df["period"], utc=True)
            wide = (df
                    .pivot_table(index="period", columns="fueltype",
                                 values="value", aggfunc="sum")
                    .sort_index())
            wide.columns.name = None
            wide = wide.reset_index().rename(columns={"period": "timestamp_utc"})
            wide["ba_code"] = ba
            wide.to_parquet(dst, index=False)
            print(f"[eia930] wrote {dst.name} ({len(wide):,} hours, {len(wide.columns)-2} fuels)")


# ---------------------------------------------------------------------
# Step 2 — CEMS: standardize, aggregate to plant-hour, attach UTC timestamp
# ---------------------------------------------------------------------

# IMPORTANT: EPA CEMS reports hourly emissions in plant **Local Standard Time
# (LST), YEAR-ROUND**. Times are NOT adjusted for Daylight Saving Time.
# See EPA's documentation:
#   https://www.epa.gov/airmarkets/data-quirks-tips
#
# This means we CANNOT use a DST-aware IANA timezone like 'America/Los_Angeles'
# (which would convert the same wall-clock-hour to two different UTC hours
# depending on whether DST is in effect). We must use a **fixed-offset**
# timezone equal to that state's *standard* time.
#
# Pacific Standard Time = UTC-8 year-round (CEMS doesn't shift to PDT = UTC-7).
# Mountain Standard Time = UTC-7 year-round (CEMS doesn't shift to MDT).
# Etc.
#
# This is the single most common time-zone bug in CEMS analysis. If you skip
# this and use DST-aware tzs, your hourly emissions during DST months will
# be one hour earlier than they should be.
#
# Quick reference: standard-time UTC offset for each state.
STATE_LST_OFFSET_HOURS: dict[str, int] = {
    # Eastern Standard Time (UTC-5)
    "CT": -5, "DE": -5, "FL": -5, "GA": -5, "IN": -5, "KY": -5, "ME": -5,
    "MD": -5, "MA": -5, "MI": -5, "NH": -5, "NJ": -5, "NY": -5, "NC": -5,
    "OH": -5, "PA": -5, "RI": -5, "SC": -5, "VT": -5, "VA": -5, "WV": -5,
    # Central Standard Time (UTC-6)
    "AL": -6, "AR": -6, "IL": -6, "IA": -6, "KS": -6, "LA": -6, "MN": -6,
    "MS": -6, "MO": -6, "NE": -6, "ND": -6, "OK": -6, "SD": -6, "TN": -6,
    "TX": -6, "WI": -6,
    # Mountain Standard Time (UTC-7)
    "CO": -7, "ID": -7, "MT": -7, "NM": -7, "UT": -7, "WY": -7,
    # Arizona — already on standard time year-round (no DST), still UTC-7
    "AZ": -7,
    # Pacific Standard Time (UTC-8)
    "CA": -8, "NV": -8, "OR": -8, "WA": -8,
    # Alaska Standard Time (UTC-9), Hawaii-Aleutian (UTC-10)
    "AK": -9, "HI": -10,
}


def _read_cems_file(path: Path) -> pd.DataFrame:
    """Read a CEMS hourly file, returning a normalized schema."""
    if path.suffix == ".parquet":
        df = pd.read_parquet(path)
    else:
        # low_memory=False avoids the mixed-type DtypeWarning on the wide CEMS CSV.
        df = pd.read_csv(path, low_memory=False)

    # The 2023+ Parquet schema uses snake_case. The pre-2023 CSV uses Title Case.
    rename = {
        "Facility ID": "facility_id", "facility_id": "facility_id",
        "Unit ID": "unit_id",         "unit_id": "unit_id",
        "Date": "date",               "date": "date",
        "Hour": "hour",               "hour": "hour",
        "CO2 Mass (short tons)": "co2_mass_short_tons",
        "co2_mass_short_tons": "co2_mass_short_tons",
        "Gross Load (MW)": "gross_load_mw",
        "gross_load_mw": "gross_load_mw",
        "Heat Input (mmBtu)": "heat_input_mmbtu",
        "heat_input_mmbtu": "heat_input_mmbtu",
        "State": "state",             "state": "state",
    }
    df = df.rename(columns=rename)
    keep = [c for c in [
        "facility_id", "unit_id", "date", "hour", "state",
        "co2_mass_short_tons", "gross_load_mw", "heat_input_mmbtu",
    ] if c in df.columns]
    return df[keep]


def _gather_cems_for_state_year(state: str, year: int) -> pd.DataFrame | None:
    """Find every CEMS file in data/raw/cems/ for this state-year and concat.

    Handles several input layouts:
      - Annual file (CAMPD bulk):   emissions-hourly-{Y}-{ST}.csv / .parquet
      - Quarterly Parquet (2023+):  emissions-hourly-{Y}-q{Q}-{ST}.parquet
      - Quarterly CSV (legacy):     emissions-hourly-{Y}-q{Q}-{ST}.csv
      - Annual CSV (older):         hourly-{state}-{year}.csv (your own naming)
    """
    cems_dir = RAW / "cems"
    if not cems_dir.exists():
        return None

    patterns = [
        f"emissions-hourly-{year}-{state.lower()}.parquet",
        f"emissions-hourly-{year}-{state.lower()}.csv",
        f"emissions-hourly-{year}-q*-{state.lower()}.parquet",
        f"emissions-hourly-{year}-q*-{state.lower()}.csv",
        f"hourly-{state.lower()}-{year}.parquet",
        f"hourly-{state.lower()}-{year}.csv",
    ]
    files = []
    for pat in patterns:
        files.extend(sorted(cems_dir.glob(pat)))
    if not files:
        return None
    frames = [_read_cems_file(f) for f in files]
    return pd.concat(frames, ignore_index=True)


def build_cems(years: list[int], states: list[str]) -> None:
    for state in states:
        for year in years:
            dst = PROC / "cems" / f"plant_hourly_{state.lower()}_{year}.parquet"
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst.exists():
                print(f"[cems] OK   {dst.name} (already built)")
                continue

            raw = _gather_cems_for_state_year(state, year)
            if raw is None or raw.empty:
                print(f"[cems] SKIP {state} {year} (no input files in data/raw/cems/)")
                continue

            # Aggregate unit → plant
            plant_hr = (raw
                        .groupby(["facility_id", "date", "hour"], as_index=False)
                        .agg(co2_short_tons=("co2_mass_short_tons", "sum"),
                             gross_load_mw=("gross_load_mw", "sum"),
                             heat_input_mmbtu=("heat_input_mmbtu", "sum")))

            offset_hours = STATE_LST_OFFSET_HOURS.get(state.upper())
            if offset_hours is None:
                raise ValueError(f"No LST offset for state {state}; extend STATE_LST_OFFSET_HOURS")
            lst_tz = timezone(timedelta(hours=offset_hours))

            # CEMS hour is 1-24 (hour ending) in some files, 0-23 (hour beginning)
            # in others. The 2023+ Parquet schema uses 0-23 hour-beginning. Older
            # CSV uses 1-24 hour-ending. Normalize to hour-beginning [0,23].
            h = pd.to_numeric(plant_hr["hour"], errors="coerce").astype("Int64")
            if h.max() == 24:
                # 1-24 hour-ending -> shift to 0-23 hour-beginning
                plant_hr["hour"] = (h - 1).astype(int)
            else:
                plant_hr["hour"] = h.astype(int)

            local_naive = (
                pd.to_datetime(plant_hr["date"])
                + pd.to_timedelta(plant_hr["hour"], unit="h")
            )
            # Year-round LST: no ambiguous="infer" needed, no nonexistent= needed,
            # because fixed-offset timezones have no DST transitions.
            local_aware = local_naive.dt.tz_localize(lst_tz)
            plant_hr["timestamp_utc"] = local_aware.dt.tz_convert("UTC")

            plant_hr["co2_tonnes"] = plant_hr["co2_short_tons"] * 0.9072
            plant_hr["state"] = state.upper()
            plant_hr["year"] = year
            plant_hr.to_parquet(dst, index=False)
            print(f"[cems] wrote {dst.name} ({len(plant_hr):,} plant-hours, "
                  f"LST offset {offset_hours:+d}h)")


# ---------------------------------------------------------------------
# Step 3 — DuckDB views over the parquet lake
# ---------------------------------------------------------------------

def materialize_duckdb_views() -> None:
    """Create a tiny .duckdb database with views over the parquet lake."""
    db_path = PROC / "lake.duckdb"
    if db_path.exists():
        db_path.unlink()
    con = duckdb.connect(str(db_path))

    eia_glob = (PROC / "eia930").as_posix() + "/*.parquet"
    cems_glob = (PROC / "cems").as_posix() + "/plant_hourly_*.parquet"

    con.execute(f"CREATE VIEW eia930_hourly AS SELECT * FROM read_parquet('{eia_glob}');")
    con.execute(f"CREATE VIEW cems_plant_hourly AS SELECT * FROM read_parquet('{cems_glob}');")
    print(f"[duckdb] created {db_path}")
    print("   - view eia930_hourly")
    print("   - view cems_plant_hourly")


# ---------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--years", type=int, nargs="+", default=[2023, 2024])
    p.add_argument("--bas", nargs="+", default=["CISO"])
    p.add_argument("--states", nargs="+", default=["CA"])
    args = p.parse_args()

    build_eia930(args.years, args.bas)
    build_cems(args.years, args.states)
    materialize_duckdb_views()

    print("\nDone.")
    print(f"Parquet lake at: {PROC}")
    print(f"DuckDB file at:  {PROC / 'lake.duckdb'}")


if __name__ == "__main__":
    main()
