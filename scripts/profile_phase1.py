"""Profile raw Phase 1 downloads and emit a JSON report per scope-year.

Reads the raw EIA-930 CSV and the raw CEMS hourly file for a BA/state/year,
computes coverage and schema facts, and writes a JSON artifact under
``docs/Session June 27/artifacts/phase1_profile_{BA}_{STATE}_{YEAR}.json``.

This is the reproducible version of the manual profiling done in the Phase 1
notebook. It is intentionally read-only on the data.

Usage:
    python scripts/profile_phase1.py --year 2023
    python scripts/profile_phase1.py --year 2024 --ba CISO --state CA
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
ARTIFACTS = ROOT / "docs" / "Session June 27" / "artifacts"


def _profile_eia930(ba: str, year: int) -> dict:
    """Profile the raw EIA-930 CSV for one BA-year.

    Returns a dict of coverage and schema facts (row counts, hour coverage vs.
    expected, date span, fuel types, duplicate count). If the file is missing,
    returns a dict with an ``"error"`` key instead.
    """
    path = RAW / "eia930" / f"{ba}_{year}.csv"
    if not path.exists():
        return {"source": "EIA-930", "error": f"missing {path.name}"}

    df = pd.read_csv(path)
    df["period"] = pd.to_datetime(df["period"], utc=True)
    wide = (
        df.pivot_table(index="period", columns="fueltype", values="value", aggfunc="sum")
        .sort_index()
    )
    expected = 8784 if (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)) else 8760
    return {
        "source": "EIA-930",
        "path": str(path),
        "rows_long": int(len(df)),
        "hours_wide": int(len(wide)),
        "expected_hours": expected,
        "coverage_pct": round(100.0 * len(wide) / expected, 2),
        "date_min": str(df["period"].min()),
        "date_max": str(df["period"].max()),
        "fuel_types": sorted(df["fueltype"].dropna().unique().tolist()),
        "duplicates_long": int(df.duplicated(["period", "fueltype"]).sum()),
        "timezone": "UTC (period column)",
    }


def _profile_cems(state: str, year: int, probe_rows: int = 50_000) -> dict:
    """Profile the raw CEMS hourly file for one state-year.

    Probes the largest matching CEMS file (reads only ``probe_rows`` for CSVs)
    and returns a dict describing its columns, the facility/hour/CO2 column
    names, the detected hour convention, timezone note, and file size. If no
    file matches, returns a dict with an ``"error"`` key instead.
    """
    cems_dir = RAW / "cems"
    candidates = [
        p for p in cems_dir.glob("*")
        if p.is_file() and "manifest" not in p.name.lower()
        and str(year) in p.name and state.lower() in p.name.lower()
    ] if cems_dir.exists() else []
    if not candidates:
        return {"source": "EPA CEMS", "error": f"no CEMS file for {state} {year}"}

    path = sorted(candidates, key=lambda p: p.stat().st_size, reverse=True)[0]
    if path.suffix == ".parquet":
        probe = pd.read_parquet(path)
        cols = probe.columns.tolist()
        hour_conv = "0-23 hour-beginning"
    else:
        probe = pd.read_csv(path, nrows=probe_rows, low_memory=False)
        cols = probe.columns.tolist()
        hour_col = "Hour" if "Hour" in cols else ("hour" if "hour" in cols else None)
        hmax = pd.to_numeric(probe[hour_col], errors="coerce").max() if hour_col else None
        hour_conv = "1-24 hour-ending" if hmax == 24 else "0-23 hour-beginning"

    fac_col = next((c for c in ["Facility ID", "facility_id"] if c in cols), None)
    hour_col = next((c for c in ["Hour", "hour"] if c in cols), None)
    co2_col = next((c for c in ["CO2 Mass (short tons)", "co2_mass_short_tons"] if c in cols), None)

    return {
        "source": "EPA CEMS",
        "paths": [str(path)],
        "probe_rows": probe_rows if path.suffix != ".parquet" else int(len(probe)),
        "columns_sample": cols[:15],
        "facility_col": fac_col,
        "hour_col": hour_col,
        "hour_convention": hour_conv,
        "co2_col": co2_col,
        "unit_of_observation": "unit-hour (aggregate to plant-hour in Phase 2)",
        "timezone": f"{state.upper()} Local Standard Time (no DST) — convert in Phase 2",
        "file_size_mb": round(path.stat().st_size / 1e6, 1),
    }


def main() -> None:
    """Parse CLI arguments, profile both sources, and write the JSON report."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--ba", default="CISO")
    p.add_argument("--state", default="CA")
    args = p.parse_args()

    report = {
        "scope": {"ba": args.ba, "state": args.state, "year": args.year},
        "eia930": _profile_eia930(args.ba, args.year),
        "cems": _profile_cems(args.state, args.year),
    }

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    out = ARTIFACTS / f"phase1_profile_{args.ba}_{args.state}_{args.year}.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"[profile] wrote {out}")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
