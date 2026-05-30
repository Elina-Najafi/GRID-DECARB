"""Marimo dashboard template.

To run interactively:   marimo run docs/dashboard_template.py
To export to HTML:      marimo export html docs/dashboard_template.py -o deliverables/dashboard.html

This file is a Python script — Marimo uses cell markers (@app.cell) instead of
notebook cell delimiters. Edit and run normally.
"""
import marimo

__generated_with = "0.7.0"
app = marimo.App(width="medium", app_title="Grid Decarbonization Explorer")


@app.cell
def _():
    import marimo as mo
    from pathlib import Path
    import pandas as pd
    import plotly.express as px

    _p = Path(__file__).resolve()
    while _p != _p.parent and not (_p / "pyproject.toml").exists():
        _p = _p.parent
    PROJECT_ROOT = _p

    df = pd.read_parquet(PROJECT_ROOT / "data" / "processed" / "joined_hourly.parquet")
    df["timestamp_utc"] = pd.to_datetime(df["timestamp_utc"])
    df["year"] = df["timestamp_utc"].dt.year

    mo.md(
        """
        # CISO Grid Decarbonization Explorer

        Interactive companion to the briefing memo.
        Toggle hydro normalization, change the year range, hover for exact values.
        """
    )
    return df, mo, pd, px


@app.cell
def _(df, mo):
    years_available = sorted(df["year"].unique().tolist())
    year_slider = mo.ui.range_slider(
        start=int(min(years_available)),
        stop=int(max(years_available)),
        value=[int(min(years_available)), int(max(years_available))],
        label="Year range",
        full_width=True,
    )
    normalize_toggle = mo.ui.checkbox(
        label="Hydro-normalize",
        value=False,
    )
    resample_choice = mo.ui.dropdown(
        options=["D", "W", "M"],
        value="M",
        label="Resampling frequency",
    )
    mo.vstack([year_slider, normalize_toggle, resample_choice])
    return normalize_toggle, resample_choice, year_slider


@app.cell
def _(df, px, year_slider, normalize_toggle, resample_choice):
    lo, hi = year_slider.value
    mask = (df["year"] >= lo) & (df["year"] <= hi)
    sub = df.loc[mask].copy()

    col = "ci_counterfactual" if normalize_toggle.value else "ci_actual"
    if col not in sub.columns:
        col = "ci_actual"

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
        title=f"CISO carbon intensity ({'hydro-normalized' if normalize_toggle.value else 'observed'})",
        labels={col: "kg CO2 / MWh", "timestamp_utc": ""},
    )
    fig.update_traces(line=dict(width=2.5))
    fig.update_layout(template="simple_white", height=420)
    fig
    return fig


@app.cell
def _(df, mo, year_slider, normalize_toggle):
    lo, hi = year_slider.value
    col = "ci_counterfactual" if normalize_toggle.value else "ci_actual"
    if col not in df.columns:
        col = "ci_actual"

    annual = df.groupby("year")[col].mean()
    if lo in annual.index and hi in annual.index:
        delta = annual[hi] - annual[lo]
        pct = delta / annual[lo] * 100
        mo.md(
            f"""
            ### Headline numbers

            - **{lo} mean:** {annual[lo]:.1f} kg/MWh
            - **{hi} mean:** {annual[hi]:.1f} kg/MWh
            - **Change:** {delta:+.1f} kg/MWh ({pct:+.1f}%)

            Mode: {'hydro-normalized' if normalize_toggle.value else 'observed'}.
            """
        )
    return


if __name__ == "__main__":
    app.run()
