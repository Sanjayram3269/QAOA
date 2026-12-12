# Major revision: Neha's exploratory ML protocol

This revision branch starts from `experiment/config-id-ablation` because its
frozen derived input contains all 100 complete graphs. Repository `main` still
describes the superseded 89-graph ML snapshot. Never overwrite the original
raw QAOA results, submitted 70/15/15 split, or paper tables.

## What this analysis can establish

The 100 existing graphs and original 15-graph test results have already been
inspected. Repeated cross-validation across all 100 graphs is therefore a
**retrospective robustness analysis**, not an untouched confirmatory test.
New prospectively held-out graphs must be reserved before their outcomes are
viewed or used for model selection. The present script never uses raw QAOA CSVs.

## Locked initial protocol

- Unit: graph ID, 36 candidate rows per graph (3 noise conditions × 12 configs).
- Deterministic five-fold, three-repeat stratification on graph family and size;
  each graph is in one test fold per repeat. Seed 2027.
- Previously selected ExtraTrees full-feature selector, 500 trees, no tuning
  against any outer-fold outcomes. Preprocessing is fitted on training graphs.
- Fixed baseline: maximize mean training quality by noise and budget.
- Rule baseline: maximize mean training quality within family/size/noise/budget;
  use the train-only fixed choice if fewer than three training graphs support
  a cell.
- Nearest-neighbour baseline: scale pre-execution graph descriptors on
  training graphs only; average each configuration's outcomes on the five
  nearest training graphs, separately by noise.
- Both budgets remain *per-circuit shot-feasibility* constraints, not a claim
  about total execution cost. Sanjay's cost ledger is a future join.
- Report fold-wise mean selected quality and feasible-oracle regret; pair
  methods on the same graph/noise/budget cases. Bootstrap whole graph means
  for descriptive intervals. Repeated test folds do not create independent
  observations. Report seed-level selected quality for the two existing seeds.
- Leakage demonstration: independent 70/30 graph-wise and row-wise splits,
  same model, row-level RMSE only. The row-wise split does not contain complete
  candidate sets and must not be turned into a selection comparison or used
  for model choice. The split test populations differ, so do not attribute
  any RMSE difference solely to leakage.

The rule and nearest-neighbour policies are implemented now. Pairwise ranking
is an investigation item: only add it after agreeing on a train-only pair
construction, inner-fold tuning policy, runtime budget and tie/feasibility
rules. Do not report an unrun ranking result.

## Run and verify

```bash
python scripts/revision_ml_evaluation.py
python -m pytest tests/test_revision_ml.py
```

Use `--repeats 1 --folds 5 --trees 100` for an integration smoke run; such
numbers are *not* the specified full analysis. Default outputs are confined
to `data/ml/revision/neha_ml/` and include fold assignments, case decisions,
paired graph differences, seed sensitivity, the leakage diagnostic and hashes.
Before any final revised run, Sanjay and Neha must agree on new holdout IDs,
noise evidence, cost definition, dataset manifest and the full protocol.
