# Pairwise baseline: approved one-fold feasibility check

Sanjay approved a fixed-C pairwise logistic baseline, subject to a small dry
run and runtime check. This is **not** the final 5-fold × 3-repeat result and
does not use any prospective graph outcomes. PR #10 remains draft.

## Frozen baseline construction

- Each training graph/noise context supplies 12 configurations and 66
  unordered pairs. An exact quality tie is excluded. The reverse ordered
  difference and opposite label are added for every surviving pair.
- The model learns a scalar candidate utility with an L2 logistic pairwise
  loss, `C=1`, no intercept, fixed 1,000-iteration cap and no hyperparameter
  search. At inference the highest-utility feasible configuration wins;
  exact utility ties choose the lowest configuration ID.
- Its 312 sparse columns consist of configuration identity and interactions
  of configuration identity with 20 scaled structural graph descriptors,
  three noise indicators and two existing-family indicators. Scaling and
  known-category lists are fitted on training graphs only. An unseen family
  is encoded with zero family indicators while structural features remain
  active; this does **not** remove the need for accurate new edge lists.
- The candidate quality of a held-out graph is used only after selection to
  measure quality/regret. Unit tests perturb held-out QAOA outcomes and verify
  choices do not change.

## Measured dry run

The first deterministic fold of the existing 100-graph retrospective split
trained on 80 graphs/240 graph-noise contexts and held out 20 graphs. The
training data yielded 15,821 non-tied unordered pairs (19 exact ties
excluded), or 31,642 augmented rows. The model converged within its fixed
cap. On this execution environment, model fitting took about **0.67 s**, and
pair construction plus fitting about **0.82 s** (excluding deterministic
feature reconstruction). These timings do not predict Sanjay's laptop or a
different data volume. The dry run made 120 graph/noise/budget decisions.

The dry-run selected-quality mean was **0.718176** and feasible-oracle regret
was **0.016308** on this one already-inspected fold. Do not compare this
single fold with 15-fold averages or use it to choose hyperparameters. Full
numbers are in `data/ml/revision/neha_ml/ranker_dry_run.json`.

Four new ranker tests and the ten existing ML/revision tests passed (14 total).
The test suite covers pair counts, reverse-pair symmetry, held-out outcome
invariance, budget feasibility, unknown-family encoding and incomplete
context rejection. Raw QAOA files and the submitted results were unchanged.

## Remaining gate

Sanjay has since approved the full **retrospective** 5-fold × 3-repeat
comparison under this fixed specification. The prospective evaluation remains
blocked until the compute/seed coverage, 30-graph manifest and holdout rule,
edge-list schema and cost definitions are frozen jointly. PR #10 remains
draft and unmerged.
