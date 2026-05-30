"""Helpers shared by the solution notebooks.

Importing this module solves three small problems that every notebook hits:

1. **Find the project root** regardless of where the notebook was launched
2. **Load the integrated dataset**, preferring the student's real Parquet
   output but transparently falling back to the committed synthetic sample
3. **Standard fuel-color palette** for consistent charts across phases

Solution notebooks import like this:

    from capstone_helpers import (
        PROJECT_ROOT, load_joined_hourly, FUEL_COLORS, FUEL_ORDER,
        block_bootstrap_mean, hydro_normalize,
    )
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------
# Project root discovery
# ---------------------------------------------------------------------

def _find_root(start: Path | None = None) -> Path:
    """Walk up from ``start`` (or CWD) until we see pyproject.toml."""
    p = (start or Path.cwd()).resolve()
    while p != p.parent:
        if (p / "pyproject.toml").exists():
            return p
        p = p.parent
    raise RuntimeError("Could not find project root (no pyproject.toml above CWD)")


PROJECT_ROOT = _find_root()


# ---------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------

REAL_PATH = PROJECT_ROOT / "data" / "processed" / "joined_hourly.parquet"
SAMPLE_PATH = PROJECT_ROOT / "data" / "sample" / "joined_hourly.parquet"


def load_joined_hourly(prefer: str = "real") -> tuple[pd.DataFrame, str]:
    """Load the integrated hourly dataset.

    Tries the student's real Parquet first; falls back to the committed
    synthetic sample if real data is not yet present. Returns ``(df, source)``
    where ``source`` is ``"real"`` or ``"sample"``.
    """
    candidates = [REAL_PATH, SAMPLE_PATH] if prefer == "real" else [SAMPLE_PATH, REAL_PATH]
    for path in candidates:
        if path.exists():
            df = pd.read_parquet(path)
            df["timestamp_utc"] = pd.to_datetime(df["timestamp_utc"], utc=True)
            df["year"] = df["timestamp_utc"].dt.year
            source = "real" if path == REAL_PATH else "sample"
            return df, source
    raise FileNotFoundError(
        "No integrated dataset found. Run `python scripts/build_parquet_lake.py` "
        "to build real data, or `python scripts/make_sample_data.py` for the "
        "synthetic sample."
    )


def print_data_banner(source: str) -> None:
    if source == "sample":
        print(
            "+----------------------------------------------------------+\n"
            "|  Using SYNTHETIC sample data (data/sample/).             |\n"
            "|  The numbers below are illustrative. Your real CISO     |\n"
            "|  numbers will differ. The *structure* of the conclusion |\n"
            "|  (e.g., hydro drives most of the apparent drop) holds.  |\n"
            "+----------------------------------------------------------+"
        )
    else:
        print(
            "+----------------------------------------------------------+\n"
            "|  Using REAL data from data/processed/joined_hourly.parquet.|\n"
            "+----------------------------------------------------------+"
        )


# ---------------------------------------------------------------------
# Fuel-color palette (Okabe-Ito family — colorblind-safe)
# ---------------------------------------------------------------------

FUEL_COLORS: dict[str, str] = {
    "NUC": "#0072B2",   # blue — nuclear (carbon-free)
    "WAT": "#009E73",   # green — hydro
    "SUN": "#F0E442",   # yellow — solar
    "WND": "#56B4E9",   # light blue — wind
    "NG":  "#D55E00",   # orange — natural gas
    "COL": "#000000",   # black — coal
    "OIL": "#CC79A7",   # pink — oil
    "OTH": "#999999",   # grey — other
}

# Stacked plots read better when fossils go on the bottom and renewables on top:
FUEL_ORDER: list[str] = ["COL", "OIL", "NG", "OTH", "NUC", "WAT", "WND", "SUN"]


# ---------------------------------------------------------------------
# Reusable analysis pieces
# ---------------------------------------------------------------------

def hydro_normalize(df: pd.DataFrame, hydro_col: str = "WAT") -> pd.DataFrame:
    """Add ``WAT_counterfactual`` and ``ci_counterfactual`` columns.

    The counterfactual replaces each hour's hydro with the cross-year mean for
    that same hour-of-year. This removes year-to-year hydro variability
    without removing the within-year seasonal pattern.
    """
    out = df.copy()
    out["hoy"] = out["timestamp_utc"].dt.dayofyear * 24 + out["timestamp_utc"].dt.hour
    hoy_mean = out.groupby("hoy")[hydro_col].mean()
    out[f"{hydro_col}_counterfactual"] = out["hoy"].map(hoy_mean)

    fuels_no_hydro = [c for c in ["NG", "COL", "OIL", "OTH", "NUC", "SUN", "WND"] if c in out.columns]
    out["total_counterfactual"] = out[fuels_no_hydro].sum(axis=1) + out[f"{hydro_col}_counterfactual"]

    if "co2_tonnes" in out.columns:
        out["ci_counterfactual"] = np.where(
            out["total_counterfactual"] > 0,
            out["co2_tonnes"] * 1000.0 / out["total_counterfactual"],
            np.nan,
        )
        if "carbon_intensity_kg_per_mwh" in out.columns:
            out["ci_actual"] = out["carbon_intensity_kg_per_mwh"]
    return out


def block_bootstrap_mean(
    arr: np.ndarray | pd.Series,
    block_size: int = 168,
    n_boot: int = 2000,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Block bootstrap of the mean for serially correlated data.

    Returns an array of ``n_boot`` bootstrap means. Use ``np.percentile(out,
    [2.5, 97.5])`` for a 95% CI.

    Block size matters: too small and you understate SE because hourly emissions
    are autocorrelated; too large and you have too few blocks for the bootstrap
    to converge. 168h (weekly) gives 52 blocks/year, which is a good default.
    """
    rng = rng or np.random.default_rng(0)
    a = np.asarray(arr, dtype=float)
    a = a[~np.isnan(a)]
    n = len(a)
    if n < 2 * block_size:
        raise ValueError(f"Series too short ({n}) for block size {block_size}")
    n_blocks = n // block_size
    means = np.empty(n_boot)
    for i in range(n_boot):
        starts = rng.integers(0, n - block_size + 1, size=n_blocks)
        sampled = np.concatenate([a[s : s + block_size] for s in starts])
        means[i] = sampled.mean()
    return means


def displacement_share(
    yearly: pd.DataFrame,
    fossil_cols: Iterable[str] = ("NG", "COL", "OIL", "OTH"),
    renewable_cols: Iterable[str] = ("SUN", "WND", "WAT"),
) -> dict:
    """Compute the year-over-year fossil-displacement share.

    Returns a dict with the deltas and the displacement share — the fraction of
    new renewable MWh that displaced fossil generation, as opposed to serving
    demand growth.
    """
    fossil_cols = list(fossil_cols)
    renewable_cols = list(renewable_cols)
    yearly = yearly.copy()
    # Total is the sum of the *input* fuel columns, before we add any derived
    # ones — otherwise we double-count fossil + renewable.
    yearly["total"] = yearly[list(yearly.columns)].sum(axis=1)
    yearly["fossil"] = yearly[fossil_cols].sum(axis=1)
    yearly["renewable"] = yearly[renewable_cols].sum(axis=1)

    if len(yearly) < 2:
        raise ValueError("Need at least two years to compute a delta")
    y_lo, y_hi = yearly.index[-2], yearly.index[-1]
    d_fossil = yearly.loc[y_hi, "fossil"] - yearly.loc[y_lo, "fossil"]
    d_renew = yearly.loc[y_hi, "renewable"] - yearly.loc[y_lo, "renewable"]
    d_total = yearly.loc[y_hi, "total"] - yearly.loc[y_lo, "total"]
    share = (-d_fossil / d_renew) if d_renew > 0 else float("nan")
    return {
        "year_lo": y_lo, "year_hi": y_hi,
        "delta_fossil": d_fossil, "delta_renewable": d_renew, "delta_total": d_total,
        "displacement_share": share,
    }
