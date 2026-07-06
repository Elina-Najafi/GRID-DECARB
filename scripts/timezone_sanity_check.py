"""Visual unit test that CEMS (LST->UTC) and EIA-930 (UTC) align in time.

The single most dangerous Phase 2 bug is a timezone misalignment between CEMS
(reported in plant Local Standard Time, no DST) and EIA-930 (UTC). A wrong
offset produces a plot that is shifted by ~8 hours (no conversion) or ~1 hour
in summer only (DST-aware tz used by mistake).

This script picks the highest-output fossil plant in the chosen state-year,
pulls one summer day of its CEMS gross load, overlays it on the BA's EIA-930
natural-gas generation for the same UTC day, and saves the chart.

If the two curves peak at roughly the same UTC hours, the LST->UTC conversion
in build_parquet_lake.py is working.

Usage:
    python scripts/timezone_sanity_check.py
    python scripts/timezone_sanity_check.py --ba CISO --state CA --date 2023-07-15
"""
from __future__ import annotations

import argparse
from pathlib import Path

import duckdb
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
ARTIFACTS = ROOT / "docs" / "Session June 27" / "artifacts"


def run(ba: str, state: str, day: str) -> Path:
    """Generate the timezone sanity-check chart and return its path.

    Picks the highest-output fossil plant in ``state`` for the year of ``day``,
    overlays that plant's CEMS gross load against the BA's EIA-930 natural-gas
    generation for the given UTC day, and saves the figure to
    ``artifacts/timezone_sanity_check.png``. Aligned peaks indicate the CEMS
    LST->UTC conversion is correct.

    Args:
        ba: Balancing-authority code for the EIA-930 series (e.g. ``"CISO"``).
        state: Two-letter state code for the CEMS plant (e.g. ``"CA"``).
        day: UTC day to inspect, formatted ``"YYYY-MM-DD"``.

    Raises:
        FileNotFoundError: if the DuckDB lake has not been built yet.
        RuntimeError: if no plants are found or the day slice is empty.
    """
    db_path = PROC / "lake.duckdb"
    if not db_path.exists():
        raise FileNotFoundError(
            f"{db_path} not found. Run scripts/build_parquet_lake.py first."
        )
    con = duckdb.connect(str(db_path), read_only=True)
    # Render all timestamps and DATE casts in UTC so the chart axis matches its
    # title (otherwise DuckDB uses the machine's local session timezone).
    con.execute("SET TimeZone='UTC';")

    # 1. Highest-output fossil plant in this state-year.
    top = con.execute(
        """
        SELECT facility_id, AVG(gross_load_mw) AS avg_load
        FROM cems_plant_hourly
        WHERE state = ? AND CAST(timestamp_utc AS DATE) BETWEEN ? AND ?
        GROUP BY facility_id
        ORDER BY avg_load DESC NULLS LAST
        LIMIT 1
        """,
        [state.upper(), f"{day[:4]}-01-01", f"{day[:4]}-12-31"],
    ).df()
    if top.empty:
        raise RuntimeError(f"No CEMS plants found for {state} in {day[:4]}")
    facility_id = int(top.loc[0, "facility_id"])
    avg_load = float(top.loc[0, "avg_load"])

    # 2. That plant's hourly load for the chosen UTC day.
    cems_day = con.execute(
        """
        SELECT timestamp_utc, gross_load_mw, co2_tonnes
        FROM cems_plant_hourly
        WHERE facility_id = ? AND CAST(timestamp_utc AS DATE) = ?
        ORDER BY timestamp_utc
        """,
        [facility_id, day],
    ).df()

    # 3. BA gas generation for the same UTC day.
    eia_day = con.execute(
        """
        SELECT timestamp_utc, NG
        FROM eia930_hourly
        WHERE ba_code = ? AND CAST(timestamp_utc AS DATE) = ?
        ORDER BY timestamp_utc
        """,
        [ba.upper(), day],
    ).df()
    con.close()

    if cems_day.empty or eia_day.empty:
        raise RuntimeError(
            f"Empty slice for {day} (CEMS rows={len(cems_day)}, EIA rows={len(eia_day)}). "
            "Pick a day inside your downloaded years."
        )

    # 4. Overlay on a shared UTC axis with twin y-axes.
    fig, ax_left = plt.subplots(figsize=(10, 5))
    ax_right = ax_left.twinx()

    l1, = ax_left.plot(
        cems_day["timestamp_utc"], cems_day["gross_load_mw"],
        color="#D55E00", marker="o", ms=3, label=f"CEMS plant {facility_id} load (MW)",
    )
    l2, = ax_right.plot(
        eia_day["timestamp_utc"], eia_day["NG"],
        color="#0072B2", marker="s", ms=3, label=f"{ba.upper()} EIA-930 NG (MWh)",
    )

    ax_left.set_xlabel("UTC timestamp")
    ax_left.set_ylabel("CEMS plant gross load (MW)", color="#D55E00")
    ax_right.set_ylabel(f"{ba.upper()} natural-gas generation (MWh)", color="#0072B2")
    ax_left.set_title(
        f"Timezone sanity check — {day} (UTC)\n"
        f"Peaks should align if CEMS LST->UTC conversion is correct"
    )
    ax_left.legend(handles=[l1, l2], loc="upper left")
    fig.autofmt_xdate()
    fig.tight_layout()

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    out = ARTIFACTS / "timezone_sanity_check.png"
    fig.savefig(out, dpi=120)
    plt.close(fig)

    print(f"[tz] top fossil plant: facility_id={facility_id} (avg load {avg_load:,.0f} MW)")
    print(f"[tz] CEMS peak hour (UTC): {cems_day.loc[cems_day['gross_load_mw'].idxmax(), 'timestamp_utc']}")
    print(f"[tz] EIA NG peak hour (UTC): {eia_day.loc[eia_day['NG'].idxmax(), 'timestamp_utc']}")
    print(f"[tz] wrote {out}")
    return out


def main() -> None:
    """Parse CLI arguments and generate the timezone sanity-check chart."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ba", default="CISO")
    p.add_argument("--state", default="CA")
    p.add_argument("--date", default="2023-07-15", help="UTC day to inspect (YYYY-MM-DD)")
    args = p.parse_args()
    run(args.ba, args.state, args.date)


if __name__ == "__main__":
    main()
