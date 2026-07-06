# Final Reflection — Grid Decarbonization Capstone

**1. The single most important thing I learned.** Analysis is not the act of
computing a number — it is the discipline of not trusting your own number until you
have tried to break it. The Phase 3 headline ("intensity fell ~18%, renewables must
be crushing gas") was *technically correct and substantively misleading*. What
changed the project was the habit of asking, at every step, "what else could produce
this pattern?" — hydro luck, demand growth, a timezone bug, an autocorrelation
overclaim. The value I added was almost entirely in the caveats, not the point
estimate. The mental model I am keeping: the first answer is a hypothesis about the
data, not a finding.

**2. What I got wrong at the start.** I treated "get the data joined" as the hard part
and interpretation as the easy part. It was the reverse. I under-budgeted time for
timezone alignment (CEMS in Local Standard Time vs EIA-930 in UTC — an 8-hour bug
hiding in plain sight) and I initially reported a bootstrap CI that "excluded zero"
without checking whether my block length matched the real persistence in the series.
Both were failures of skepticism about my own pipeline, not of technique. I would
never again ship an interval without a block-length sensitivity check, or a join
without a visual timezone sanity plot.

**3. How I would redo it.** I would pull five years (2019–2024) up front instead of
two. Almost every genuine limitation in this project — "can't separate trend from
weather," "annual persistence unresolvable," "one wet year vs one hot year" — traces
back to the two-year window. The marginal cost via the existing pipeline is a few
days; the payoff is that most of my caveats would shrink or disappear. I would also
build the EIA-860 ↔ CEMS facility crosswalk early so I never lean on the
"CA-plants-≈-CISO" state proxy.

**4. One skill to develop further.** Causal inference beyond controls-in-a-regression.
I can draw a DAG and normalize a confounder, but I want to learn proper
quasi-experimental design (event studies around plant retirements, synthetic controls
across balancing authorities) so I can make displacement claims that survive an
economist's scrutiny, not just a bootstrap.

**5. How I feel about the time investment.** Worth it. The individual techniques
(DuckDB, Quarto, bootstrapping, marimo) are learnable in an afternoon each; what this
project actually taught was the *shape* of a real engagement — ambiguous question →
self-scoped analysis → a pivot where the data refuses your first story → robustness →
communication → pushback. The Phase 4 pivot and the Phase 7 pushback round were the
most uncomfortable and the most valuable parts, because they are the parts a tutorial
never simulates. I would rather have one project that went through a pivot and a
pushback round than five that ended at "here is my chart."
