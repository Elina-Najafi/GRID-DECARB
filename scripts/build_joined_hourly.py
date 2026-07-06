"""Build the headline integrated table: data/processed/joined_hourly.parquet.

This is the Phase 2 capstone artifact. It runs the headline join over the
Parquet lake produced by ``build_parquet_lake.py``:

    EIA-930 BA-hour generation (UTC)
      LEFT JOIN
    CEMS plant-hour emissions, aggregated to BA-hour (UTC)
      ON (timestamp_utc, ba_code)

and computes average carbon intensity at integration time (denormalization on
purpose — every downstream phase reads this one file).

Design decisions (see docs/integration_log.md):
  * CEMS is aggregated state -> BA. For CISO we treat all CA CEMS plants as the
    CISO footprint (a documented state-proxy assumption).
  * Intensity numerator is measured fossil CO2 (CEMS). Denominator is *all*
    generation from EIA-930 (includes zero-carbon fuels) -> this is the
    standard *average* carbon intensity (not marginal).
  * LEFT JOIN keeps every EIA hour even when CEMS has no match.

Usage:
    python scripts/build_joined_hourly.py
    python scripts/build_joined_hourly.py --bas CISO --states CA
"""
from __future__ import annotations

import argparse
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"

# Which state's CEMS emissions stand in for each BA's footprint.
# CISO is almost entirely within California. Multi-state BAs (PJM, MISO, SPP…)
# would need a real BA<->state footprint map; out of scope for v1.
BA_STATE_FOOTPRINT: dict[str, list[str]] = {
    "CISO": ["CA"],
    "ERCO": ["TX"],
    "NYIS": ["NY"],
    "ISNE": ["CT", "ME", "MA", "NH", "RI", "VT"],
}

# Canonical EIA-930 fuel columns. Not every BA-year has every fuel, so we
# COALESCE missing ones to 0 when summing total generation.
FUEL_COLS = ["COL", "NG", "NUC", "OIL", "OTH", "SUN", "WAT", "WND"]


def _eia_columns(con: duckdb.DuckDBPyConnection) -> list[str]:
    """Return the column names of the ``eia930_hourly`` view.

    Used to detect which fuel columns are actually present so the join is robust
    to BA-years that are missing a fuel (e.g. no coal).
    """
    cols = con.sql("DESCRIBE eia930_hourly").df()["column_name"].tolist()
    return cols


def build_joined(bas: list[str], states: list[str]) -> Path:
    """Build ``joined_hourly.parquet`` and return its path.

    Aggregates CEMS plant-hours to a BA-hour, LEFT JOINs them onto the (deduped)
    EIA-930 BA-hour generation, computes average carbon intensity at join time,
    writes the result to ``data/processed/joined_hourly.parquet``, and prints a
    validation summary (row count, time span, null-intensity count, mean CI).

    Args:
        bas: Balancing-authority codes to keep (first is the primary BA the CEMS
            rollup is attributed to).
        states: State codes whose CEMS emissions form the BA footprint when a BA
            is not present in ``BA_STATE_FOOTPRINT``.

    Raises:
        FileNotFoundError: if the DuckDB lake has not been built yet.
    """
    db_path = PROC / "lake.duckdb"
    if not db_path.exists():
        raise FileNotFoundError(
            f"{db_path} not found. Run scripts/build_parquet_lake.py first."
        )

    con = duckdb.connect(str(db_path))

    available = _eia_columns(con)
    present_fuels = [c for c in FUEL_COLS if c in available]
    missing_fuels = [c for c in FUEL_COLS if c not in available]
    if missing_fuels:
        print(f"[joined] note: fuels not in EIA lake, treated as 0: {missing_fuels}")

    # Select-list pieces that are robust to missing fuel columns.
    fuel_select = ",\n            ".join(
        [f"COALESCE(e.{c}, 0) AS {c}" for c in FUEL_COLS]
    )
    total_gen = " + ".join([f"COALESCE(e.{c}, 0)" for c in present_fuels])

    # States whose CEMS we roll up for the requested BAs.
    footprint_states = sorted({
        s.upper()
        for ba in bas
        for s in BA_STATE_FOOTPRINT.get(ba.upper(), states)
    } | {s.upper() for s in states})
    states_sql = ", ".join(f"'{s}'" for s in footprint_states)
    bas_sql = ", ".join(f"'{b.upper()}'" for b in bas)

    # For the headline we map every footprint state's emissions onto the BA.
    # With one BA (CISO) and one state (CA) this is a clean 1:1.
    primary_ba = bas[0].upper()

    out_path = PROC / "joined_hourly.parquet"
    query = f"""
        COPY (
            WITH eia930_dedup AS (
                -- The Jan-1 00:00 UTC boundary hour lands in both the prior-year
                -- and current-year EIA files. Keep one row per (timestamp, BA).
                SELECT * FROM eia930_hourly
                QUALIFY ROW_NUMBER() OVER (
                    PARTITION BY timestamp_utc, ba_code ORDER BY timestamp_utc
                ) = 1
            ),
            ba_emissions AS (
                SELECT
                    timestamp_utc,
                    '{primary_ba}' AS ba_code,
                    SUM(co2_tonnes)    AS co2_tonnes,
                    SUM(gross_load_mw) AS fossil_load_mw,
                    COUNT(DISTINCT facility_id) AS n_plants
                FROM cems_plant_hourly
                WHERE state IN ({states_sql})
                GROUP BY timestamp_utc
            )
            SELECT
                e.timestamp_utc,
                e.ba_code,
            {fuel_select},
                ({total_gen}) AS total_generation_mwh,
                c.co2_tonnes,
                c.fossil_load_mw,
                c.n_plants,
                CASE
                    WHEN ({total_gen}) > 0 AND c.co2_tonnes IS NOT NULL
                    THEN c.co2_tonnes * 1000.0 / ({total_gen})
                    ELSE NULL
                END AS carbon_intensity_kg_per_mwh
            FROM eia930_dedup e
            LEFT JOIN ba_emissions c
                USING (timestamp_utc, ba_code)
            WHERE e.ba_code IN ({bas_sql})
            ORDER BY e.timestamp_utc
        ) TO '{out_path.as_posix()}' (FORMAT PARQUET);
    """
    con.execute(query)

    # Validation summary
    summary = con.sql(f"""
        SELECT
            COUNT(*)                                   AS rows,
            MIN(timestamp_utc)                         AS ts_min,
            MAX(timestamp_utc)                         AS ts_max,
            SUM(CASE WHEN carbon_intensity_kg_per_mwh IS NULL THEN 1 ELSE 0 END) AS null_ci,
            ROUND(AVG(carbon_intensity_kg_per_mwh), 2) AS mean_ci
        FROM read_parquet('{out_path.as_posix()}')
    """).df()
    con.close()

    print(f"[joined] wrote {out_path}")
    print(summary.to_string(index=False))
    return out_path


def main() -> None:
    """Parse CLI arguments and build the joined hourly table."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bas", nargs="+", default=["CISO"])
    p.add_argument("--states", nargs="+", default=["CA"])
    args = p.parse_args()
    build_joined(args.bas, args.states)


if __name__ == "__main__":
    main()
