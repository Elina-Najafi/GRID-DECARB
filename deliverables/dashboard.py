"""Marimo dashboard — CISO Grid Decarbonization Explorer.

Interactive companion to the Phase 6 decision memo. Reads the Phase 2 headline
table (``data/processed/joined_hourly.parquet``) and lets the user pick a
balancing authority, a year range, and toggle hydro normalization.

To run interactively:   marimo run deliverables/dashboard.py
To export to HTML:      marimo export html deliverables/dashboard.py -o deliverables/dashboard.html
"""
import marimo

__generated_with = "0.23.8"
app = marimo.App(width="medium", app_title="Grid Decarbonization Explorer")


@app.cell
def _():
    import marimo as mo
    from pathlib import Path
    import numpy as np
    import pandas as pd
    import plotly.express as px

    _p = Path(__file__).resolve()
    while _p != _p.parent and not (_p / "pyproject.toml").exists():
        _p = _p.parent
    PROJECT_ROOT = _p

    df = pd.read_parquet(PROJECT_ROOT / "data" / "processed" / "joined_hourly.parquet")
    df["timestamp_utc"] = pd.to_datetime(df["timestamp_utc"])
    df["year"] = df["timestamp_utc"].dt.year

    # Observed average carbon intensity is precomputed at integration time.
    df["ci_actual"] = df["carbon_intensity_kg_per_mwh"]

    # Hydro-normalized counterfactual: swap actual hydro (WAT) for the cross-year
    # mean at the same hour-of-year, then recompute intensity. Removes wet/dry
    # luck so the structural trend is visible.
    fuels = ["COL", "NG", "NUC", "OIL", "OTH", "SUN", "WAT", "WND"]
    fuels = [c for c in fuels if c in df.columns]
    non_hydro = [c for c in fuels if c != "WAT"]
    df["_hoy"] = df["timestamp_utc"].dt.dayofyear * 24 + df["timestamp_utc"].dt.hour
    df["_wat_cf"] = df["_hoy"].map(df.groupby("_hoy")["WAT"].mean())
    _tot_cf = df[non_hydro].sum(axis=1) + df["_wat_cf"]
    df["ci_counterfactual"] = np.where(_tot_cf > 0, df["co2_tonnes"] * 1000 / _tot_cf, np.nan)

    mo.md(
        """
        # CISO Grid Decarbonization Explorer

        Interactive companion to the briefing memo.
        Toggle hydro normalization, change the year range, hover for exact values.
        """
    )
    return df, mo, px


@app.cell
def _(df, mo):
    bas = sorted(df["ba_code"].dropna().unique().tolist())
    ba_dropdown = mo.ui.dropdown(options=bas, value=bas[0], label="Balancing authority")

    years_available = sorted(df["year"].unique().tolist())
    year_slider = mo.ui.range_slider(
        start=int(min(years_available)),
        stop=int(max(years_available)),
        value=[int(min(years_available)), int(max(years_available))],
        label="Year range",
        full_width=True,
    )
    normalize_toggle = mo.ui.checkbox(label="Hydro-normalize", value=False)
    resample_choice = mo.ui.dropdown(options=["D", "W", "ME"], value="ME", label="Resampling frequency")
    mo.vstack([ba_dropdown, year_slider, normalize_toggle, resample_choice])
    return ba_dropdown, normalize_toggle, resample_choice, year_slider


@app.cell
def _(df, px, ba_dropdown, year_slider, normalize_toggle, resample_choice):
    lo, hi = year_slider.value
    mask = (df["year"] >= lo) & (df["year"] <= hi) & (df["ba_code"] == ba_dropdown.value)
    sub = df.loc[mask].copy()

    col = "ci_counterfactual" if normalize_toggle.value else "ci_actual"

    series = (
        sub.set_index("timestamp_utc")[col]
        .resample(resample_choice.value)
        .mean()
        .reset_index()
    )
    fig = px.line(
        series,
        x="timestamp_utc",
        y=col,
        title=f"{ba_dropdown.value} carbon intensity "
              f"({'hydro-normalized' if normalize_toggle.value else 'observed'})",
        labels={col: "kg CO₂ / MWh", "timestamp_utc": ""},
    )
    fig.update_traces(line=dict(width=2.5, color="#D55E00"))
    fig.update_layout(template="simple_white", height=420)
    fig
    return


@app.cell
def _(df, mo, ba_dropdown, year_slider, normalize_toggle):
    ylo, yhi = year_slider.value
    stat_col = "ci_counterfactual" if normalize_toggle.value else "ci_actual"
    ba_sub = df[df["ba_code"] == ba_dropdown.value]

    annual = ba_sub.groupby("year")[stat_col].mean()
    if ylo in annual.index and yhi in annual.index and ylo != yhi:
        delta = annual[yhi] - annual[ylo]
        pct = delta / annual[ylo] * 100
        mo.md(
            f"""
            ### Headline numbers — {ba_dropdown.value}

            - **{ylo} mean:** {annual[ylo]:.1f} kg/MWh
            - **{yhi} mean:** {annual[yhi]:.1f} kg/MWh
            - **Change:** {delta:+.1f} kg/MWh ({pct:+.1f}%)

            Mode: {'hydro-normalized' if normalize_toggle.value else 'observed'}.
            """
        )
    else:
        mo.md("Pick a year range spanning at least two distinct years for a headline number.")
    return


if __name__ == "__main__":
    app.run()
