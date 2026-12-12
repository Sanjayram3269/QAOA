# Exploratory first pass on the frozen 100-graph snapshot

These are **not** new prospective test findings or replacements for the
submitted 70/15/15 paper results. They are an initial robustness analysis of
already inspected graphs. The source is the 100-graph
`experiment/config-id-ablation` snapshot, not the superseded 89-graph state
on repository `main`. The executable protocol is in `REVISION_ML_PROTOCOL.md`.

Three deterministic repeats of five graph-grouped folds (15 fold evaluations)
kept all 36 candidate rows for each graph in one fold. Every graph appeared
in the held-out fold exactly once per repeat. ExtraTrees retained its
previously specified full feature set and 500 trees; the new rule and nearest
policies used training graphs only. Mean quality and regret average the
equal-sized fold means:

| Selector | Mean quality | Mean feasible-oracle regret | Fold-quality SD |
| --- | ---: | ---: | ---: |
| Fixed, trained within fold | 0.706510 | 0.025038 | 0.007838 |
| Family/size rule with fixed fallback | 0.708378 | 0.023170 | 0.009479 |
| Five-nearest training graphs | 0.708466 | 0.023082 | 0.008781 |
| ExtraTrees | 0.707845 | 0.023703 | 0.009496 |

ExtraTrees minus fixed is +0.001335 (descriptive graph-bootstrap 95% interval
[-0.001875, 0.004978]); minus rule is -0.000533
([-0.002573, 0.001440]); minus nearest is -0.000621
([-0.002995, 0.001733]). The intervals include zero and should not be
presented as confirmatory tests. The stronger train-only baselines are at least
competitive with the selector in this retrospective run.

The separately labelled row-prediction leakage diagnostic found 0 overlapping
graph IDs in its graph-wise 70/30 split and 100 in its row-wise 70/30 split.
Row RMSE was 0.038171 graph-wise and 0.026573 row-wise. These are different
test-row populations; the gap is not by itself a causal estimate of leakage.
No row-wise selector/regret result was computed or used for model selection.

For the two existing QAOA run seeds, selected-quality means differed markedly:
ExtraTrees 0.697307 (seed 1000) versus 0.718383 (seed 1001). The difference
describes this frozen outcome table, not performance across an independent
population of random initializations. Sanjay's planned additional seeds are
needed before making a stronger stability claim.

## Before calling anything final

Agree with Sanjay on untouched new graph IDs, expanded seed coverage, cost
fields and units, noise-evidence route, and the frozen data handoff. Then lock
the model/baseline and analysis protocol before viewing prospective outcomes.
Cost-aware results and a pairwise-ranking result are **not available yet**.
The ranking idea is computationally plausible (12 configs give 66 unordered
pairs per graph/noise), but pair construction, graph-grouped fitting, candidate
tie rules and runtime must be specified before implementation.
