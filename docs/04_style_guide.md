# Style Guide

Conventions for code, prose, and visualization. These are not arbitrary — they match what a senior analyst would expect to see in a deliverable.

---

## Code style

### Notebooks

- **Short, focused cells.** A cell does one thing. If you find yourself with a 40-line cell, split it.
- **Markdown between cells, not inside code.** Long explanatory comments in code are a sign that the markdown above was thin.
- **Import once, at the top.** A notebook should have one cell of imports near the top, not imports scattered everywhere.
- **Re-runnable end to end.** Before you commit, `Kernel → Restart & Run All`. If it fails, fix it. Notebooks that cannot be re-run from scratch are not deliverables.

### Python

- Follow [PEP 8](https://peps.python.org/pep-0008/), but do not be religious about line length (we set Ruff to 100 chars, and we ignore E501 in notebooks).
- Snake_case for functions and variables. CamelCase for classes only.
- Type hints on function signatures when the function is non-trivial. Skip them on three-line helper functions.
- Docstrings on any function that you will call from outside the cell it's defined in.

```python
# Good
def load_eia930(year: int, ba_code: str) -> pd.DataFrame:
    """Load one year of EIA-930 hourly data for one balancing authority.

    Returns a DataFrame with columns: timestamp_utc, demand_mwh, generation_mwh,
    and one column per fuel category.
    """
    ...
```

### Pandas / Polars

- Prefer chained methods over intermediate variables. It reads top-to-bottom like a recipe:
  ```python
  out = (df
         .query("year >= 2018")
         .groupby(["ba_code", "fuel"])
         ["generation_mwh"]
         .sum()
         .reset_index())
  ```
- Use `.assign()` rather than mutating columns in place when you can.
- Never use `inplace=True`. It is being deprecated and it hides the data flow.
- Prefer `pd.read_parquet` over `pd.read_csv` once you've integrated the data — Parquet preserves types and is 10× faster.

### DuckDB

- Use parameterized queries when you have variables (`con.execute("... WHERE state = ?", [state])`).
- For one-off exploration, an inline `con.sql("SELECT ...").df()` is fine.
- Persist intermediate tables to Parquet, not to DuckDB's own database — the file is your interface, not the engine.

---

## Visualization style

We use Okabe-Ito for categorical colors and viridis for sequential. Both are colorblind-safe. Both are loaded by `styles/capstone.mplstyle`.

### The five rules

1. **The chart title should state the finding, not the variables.** Bad: "Generation by fuel, 2018–2024." Good: "Wind and solar overtook coal in CAISO in 2020; ERCOT followed in 2022."
2. **No more than one chart per finding.** If you find yourself making five charts to explain one point, the point is wrong.
3. **Direct labeling beats legends.** If you can put the series name next to the line, do.
4. **Dual y-axes are almost always wrong.** Use two panels, or normalize.
5. **Bars require a zero baseline. Lines do not.**

### Output format

- **For paper / report:** `fig.savefig("out.pdf")` — vector PDF, no resolution loss.
- **For browser / notebook exploration:** Plotly Express — interactive tooltips.
- **For maps:** Folium for shareable HTML; GeoPandas + contextily for static.

### Color use

- **Categorical (≤ 8 categories):** Okabe-Ito, the built-in cycler in our mplstyle.
- **Sequential (e.g., a heatmap of values):** viridis.
- **Diverging (e.g., change from a baseline):** RdBu or coolwarm.
- **Never** use rainbow / jet for any continuous variable. It is perceptually misleading and one of the field's most well-known anti-patterns.

For diagrams you put in a final deliverable, run them through a colorblindness simulator. The [Coblis simulator](https://www.color-blindness.com/coblis-color-blindness-simulator/) is fast and free.

### Annotation

A chart in a final deliverable should be readable without its caption. Add:

- A descriptive title (the finding)
- Axis labels with units
- A short footnote with the data source
- Direct labels on important series
- At most one or two annotations highlighting key features

If your chart needs three paragraphs of caption to be understood, the chart is doing it wrong.

---

## Prose style

### For internal notebook markdown

Conversational, first-person plural ("we"), short paragraphs. Skip filler words. Write like a senior analyst sketching their thinking, not like a textbook.

Bad: *"It is important to note that, in the context of this analysis, we will leverage the EIA-930 dataset to obtain a comprehensive understanding of..."*

Good: *"Let's pull a year of EIA-930 first and look at it. The point right now is just to see what's actually in the file."*

### For deliverable memos

Follow the [Minto Pyramid Principle](https://en.wikipedia.org/wiki/Pyramid_principle): start with the answer, then the supporting reasoning, then the evidence. Specifically:

1. **BLUF (Bottom Line Up Front)** — the single most important sentence is the first sentence.
2. **Three supporting points**, each one paragraph.
3. **Evidence and caveats** below the fold.

Executives read top-down and stop the moment they have what they need. Reward that.

### Numbers in prose

- Always state the unit (`$39.55` not just `39.55`)
- Always give appropriate precision (don't say `4.4781` if your data justifies `4.48`)
- Pair point estimates with confidence intervals: *"median price $39.55 (95% CI $36, $42)"*
- Use a thousands separator (`1,234,567` not `1234567`)

---

## Reproducibility

Every chart and every number in a deliverable should be reproducible. The discipline:

- Set a random seed at the top of any notebook that uses random sampling
- Pin your `pyproject.toml` dependencies (already done)
- Include the `Restart & Run All` test in your pre-commit ritual
- If you used a one-off manual download, document it in `scripts/`

This is also a hiring signal. Reviewers will look at whether your work is reproducible. Make sure it is.
