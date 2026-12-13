# Retrospective 100-graph comparison — exploratory, not confirmatory

Sanjay approved the **fixed-C=1** pairwise logistic baseline for the existing
5-fold × 3-repeat graph-grouped analysis. All results below are derived from
the already inspected 100-graph/two-QAOA-seed snapshot; no prospective graph,
new QAOA seed or execution-cost ledger was used. They do not replace the
submitted 70/15/15 paper results and must not be cited as independent
confirmation. The draft PR must remain unmerged until joint protocol sign-off.

## Aggregate retrospective comparison

Every graph is held out exactly once per repeat, with its 36 candidate rows
together. Means average the 15 equally sized fold means; fold standard
deviations are descriptive and folds are not independent graph units.

| Method | Mean selected quality | Mean oracle regret | Fold-quality SD |
| --- | ---: | ---: | ---: |
| Training-only fixed | 0.706510 | 0.025038 | 0.007838 |
| Training-only family/size rule | 0.708378 | 0.023170 | 0.009479 |
| Five-neighbour graph selector | 0.708570 | 0.022978 | 0.008779 |
| Previously specified ExtraTrees | 0.707845 | 0.023703 | 0.009496 |
| Fixed-C pairwise logistic | 0.706761 | 0.024787 | 0.010201 |

Pairwise minus fixed quality was **+0.000251** with a descriptive 95% interval
of **[-0.003279, 0.003585]** after resampling the 100 graph-level paired
differences. Pairwise minus ExtraTrees was **-0.001084**
**[-0.003760, 0.001391]**. ExtraTrees minus fixed remained **+0.001335**
**[-0.001875, 0.004978]**. These intervals include zero; no new superiority
claim is supported. The rule and nearest-neighbour baselines remain
competitive. No model or hyperparameter was selected using these outcomes.

The row-prediction leakage diagnostic now uses **500 ExtraTrees estimators**
in both splits, matching the selector. The graph-wise 70/30 split has zero
shared graph IDs (row RMSE 0.038029); the row-wise split has 100 shared IDs
(row RMSE 0.026536). Their held-out row populations differ, so the RMSE gap
is illustrative, not a causal estimate or a selector comparison.

## Audit disposition

| Phase 2C finding | Disposition |
| --- | --- |
| Missing case-level decisions in PR | **Generated and verified privately**: 9,000 decisions across five methods, 15 folds and three repeats. Public GitHub upload of the large derived-outcome CSV was rejected as a data-disclosure risk; it is not in the PR. The script reproduces it locally. Explicit user authorization is needed before publishing it. |
| Line-ending-sensitive hashing | Manifest retains raw-byte SHA-256 and adds LF-normalized SHA-256 for both input tables and source files. Test proves LF/CRLF give the same normalized hash. |
| No 100-graph assertion | The retrospective entry point rejects anything except G0001–G0100 and exactly 3,600 aggregate rows before feature reconstruction. |
| Negative-regret clipping | Removed silent clipping. Any selected quality exceeding the feasible oracle by more than 1e-12 raises an error; a unit test injects an invalid oracle. |
| Fold/seed provenance incomplete | Each fold records graph IDs, graph-ID hashes, split seed, model seed, pair counts and convergence. Original QAOA seeds 1000 and 1001 are recorded separately. |
| 200-tree diagnostic versus 500-tree selector | Diagnostic now uses the supplied tree count, 500 by default, and records it per split and in the manifest. |

An additional reproducibility check found that the five-neighbour baseline
had no deterministic policy for exact/near-exact distance ties. It now sorts
by distance rounded to 12 decimals, then training graph ID **before** looking
up outcomes. The previous nearest-neighbour exploratory mean of 0.708466 is
superseded by 0.708570 under this documented rule; the other three original
method means are unchanged. This change is not a tuned improvement.

The generated `data/ml/revision/neha_ml_pairwise/` bundle includes the
manifest, 75 fold-method rows, 15 fold-provenance rows, 300 test graph-fold
assignments, graph-paired differences, seed sensitivity and the diagnostic.
The 9,000-row `case_decisions.csv` is reproducible locally but is withheld
from this public PR pending explicit authorization. Tests passed (19 focused
tests); raw QAOA CSV hashes remained unchanged. No final prospective, six-seed,
or quality-versus-total-cost analysis has been performed.
