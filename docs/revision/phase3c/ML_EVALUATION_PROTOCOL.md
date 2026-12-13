# Phase 3C — ML Evaluation Protocol

Status: **PROPOSED**. The retrospective parts describe work that already exists
in PR #10 and stay exploratory. Nothing here authorises a prospective run.

Inputs: the frozen derived table
`data/ml/splits/ml_performance_common.csv` (100 graphs, 3,600 rows) for the
retrospective work, and the prospective 30-graph manifest for the confirmatory
work.

---

## 1. Unit of analysis

The independent sampling unit is the **graph**. A decision case is
`(graph, noise condition, budget)`; there are 30 × 3 × 2 = 180 cases for the
prospective population. Each case has 12 candidate configurations, reduced by
the budget feasibility filter.

Graph × noise × budget cases and pairwise training rows are **not** independent
graphs. Every confidence interval and paired test resamples whole graphs.

## 2. Candidate methods (frozen list)

| ID | Method | Definition | Exists in code |
|---|---|---|---|
| M1 | Train-only fixed | One configuration per `(noise, budget)`, chosen by mean training quality | yes, `fixed_choices` |
| M2 | Train-only rule | Best config per `(family, size, noise, budget)`, fall back to M1 when fewer than 3 training graphs support a cell | yes, `rule_choices` |
| M3 | Graph-feature nearest neighbour | 5 nearest training graphs by scaled structural features, averaged per config and noise; distance ties broken by rounded distance then graph ID before outcomes are read | yes, `nearest_choices` |
| M4 | Extra Trees selector | 500 trees, frozen feature set, predicts mean expected approximation ratio per candidate | yes, `make_model` / ExtraTrees |
| M5 | Pairwise logistic ranker | L2 logistic pairwise loss, `C = 1`, no intercept, 1,000 iterations, reverse-pair augmentation, interactions with graph/noise descriptors | yes, `src/revision_ranker.py` |

All five are fixed. No method may be tuned on any outer-fold or prospective
outcome. M5 keeps `C = 1`; no search over `C`, no feature selection inside a
fold.

## 3. Cross-validation (retrospective only)

- Five folds, three repeats, `RepeatedStratifiedKFold` on sorted graph IDs,
  stratified by `(graph_family, num_nodes)`, seed 2027.
- Each graph is in exactly one test fold per repeat, with all 36 candidate rows
  together.
- The fold generator is not changed. A graph that appears in train in repeat 0
  may appear in test in repeat 1; that is a property of repeated CV and is
  reported as such.
- No graph may appear in both train and test within one fold. This is asserted
  in code and must be asserted in any replacement implementation.

## 4. Preprocessing and leakage

- All scaling, category encoders and known-category lists are fitted on
  training graphs only.
- Categorical encoding for an unseen family or category uses the frozen rule:
  zero family indicators, structural features remain active.
- No test outcome may influence model choice, feature choice, threshold or
  hyperparameter.
- Forbidden inputs: exact optimum of the target graph, QAOA outcomes of the
  target graph, runtime, post-execution measurements, oracle labels.
- Nearest-neighbour and ranker tie-breaking must be deterministic and must not
  read outcomes before the neighbour set is fixed.

## 5. Metrics

**Primary metric:** mean selected quality, where quality is the mean expected
approximation ratio of the selected configuration, averaged over cases and
graphs. Higher is better.

**Secondary metrics:**

| Metric | Definition |
|---|---|
| Feasible-oracle regret | feasible oracle quality − selected quality, per case |
| Fixed-baseline gain | selected quality − M1 quality, per case |
| Exact-oracle selection accuracy | fraction of cases where the selected config equals the feasible oracle |
| Top-3 oracle coverage | fraction of cases where the feasible oracle is in the top 3 predicted |
| Row-level MAE / RMSE / R² | prediction quality, secondary only |
| Selection stability | fraction of repeats in which a method picks the same config for the same case |
| Seed sensitivity | per-seed selected quality for each available seed |

Regret must never be clipped. A selected quality above the feasible oracle by
more than `1e-12` is an error, not a zero. This is already implemented and
tested in PR #10.

## 6. Statistics

- Paired differences are computed per graph: mean over that graph's cases of
  method A minus method B. The case set is aggregated to one value per graph
  before inference (seed, noise and budget cases are averaged within graph).
- Primary comparisons: each learned selector (M2, M3, M4, M5) against the fixed
  baseline M1. These four comparisons form one multiplicity family with Holm
  correction. Any other comparison is secondary or exploratory.
- Confidence intervals: graph-clustered bootstrap, 2,000 repetitions, seed 2027,
  resampling graphs with replacement. Intervals are descriptive.
- Paired test: Monte Carlo paired sign-flip test, 1,000,000 random sign
  assignments, fixed random seed 20271213, two-sided, with plus-one correction
  for Monte Carlo p-values, plus Holm correction across the four primary
  comparisons. (PROPOSED settings, not approved.)
- Complete-case paired graph analysis: if a graph lacks a required primary
  comparison, exclude it from that paired comparison and report the exclusion
  and reason. Do not impute missing candidate outcomes from test data.
- Tie handling: ties in utility are broken by the frozen tie-breaking rule in
  `src/ml_dataset.py` (shots, depth, shots_per_circuit, config_id). Regret is
  never clipped; a selected quality above the feasible oracle by more than
  `1e-12` is an error.
- Missing and failed candidate-cell handling: a failed or missing candidate cell
  is not imputed. The case is reported as missing and the graph is handled under
  the complete-case rule above.
- Missing graph handling: a graph with no required rows is excluded from the
  affected paired comparison and reported.
- Oracle feasibility: the feasible oracle is the best configuration among those
  allowed by the budget, judged by observed quality. It is a non-deployable
  reference and appears only in scoring.
- Report the number of graphs, the number of cases and the number of repeats in
  every table.
- Do not report a p-value that treats cases or folds as independent.
- With 14 or fewer test graphs, treat intervals as descriptive and say so.
- Familiar versus shifted subgroup reporting: report point estimates, graph-level
  differences and case counts for each subgroup; label the shifted subgroup
  "descriptive". Never pool subgroups into one headline without showing both.

## 6.1 Attempt, retry and missing-cell policy (frozen before outcomes)

### Attempt policy

- An attempt is identified by a unique `run_id`.
- A technical failure may receive at most one retry.
- The retry must use the same graph, configuration, QAOA seed, noise condition
  and prescribed RNG derivation.
- The retry gets a new `run_id` and an incremented `attempt_order`.
- A valid completed execution is never retried merely because its quality is
  poor.
- Do not choose the best-quality retry.
- The primary analysis uses the first successful attempt by `attempt_order`.
- If both attempts fail or remain incomplete, the execution cell is missing.
- Preserve all failed and incomplete attempts.
- Report failed attempts and their consumed resources separately.

### Candidate-cell completeness

A candidate cell is `graph x configuration x QAOA seed x noise condition`.
A candidate cell is complete only when it has one accepted successful attempt
under the frozen retry rule.

### Graph completeness

For the primary analysis, a graph is complete only if every required candidate
cell is available across all 12 configurations, all three QAOA seeds, and N0,
N1 and N2. If any required candidate cell remains missing after the retry
allowance, mark the graph incomplete. Do not impute missing candidate
outcomes.

### Paired comparison policy

Use the same complete graph set for all four primary comparisons (M2, M3, M4,
M5 each against M1). If a graph is incomplete for any required primary
comparison: exclude it from all four primary paired comparisons; record the
graph ID and the missing-cell reason; report total complete and incomplete
graph counts; report excluded graphs explicitly; do not silently reduce the
graph population or replace a missing graph.

A comparison is not confirmatory if fewer than 24 of the 30 prospective graphs
remain complete. In that situation, label the primary analysis
incomplete/descriptive and do not make a confirmatory superiority claim.

Secondary available-case analyses may be reported only as explicitly
exploratory, with their denominators and missingness disclosed.

Do not use outcomes to decide retries, exclusions or replacement graphs.
This prospective policy is distinct from historical data handling, which keeps
submitted rows immutable and labels them historical.

## 7. Model selection and final fitting

Retrospective:

1. Fit every candidate on the training graphs of a fold.
2. Score on the validation graphs by mean selection regret.
3. For the frozen final selector, refit M4 on train + validation.
4. Report the test partition once.
5. No step may use test outcomes.

Prospective (after sign-off only):

1. Refit the frozen specifications on all historical graphs available at the
   freeze, with fixed seeds and fixed hyperparameters.
2. Fit nothing on the 30 prospective graphs.
3. Predict every candidate utility from pre-execution features only.
4. Select under B256 and B512.
5. Score only afterwards.

No model is chosen using prospective results. If a model must be chosen, the
choice is made before the holdout is opened and recorded in the holdout record.

## 8. Oracle role

The feasible oracle is the best configuration among those allowed by the
budget, judged by the observed quality. It is a **non-deployable reference**. It
uses outcomes of the target graph, so it can never be a feature, a training
label, or an input to selection. It appears only in scoring.

## 9. Subgroups

- Familiar (20 graphs) and shifted (10 graphs) are reported separately.
- The shifted subgroup is descriptive. Ten graphs do not support a subgroup
  inferential claim; report point estimates, graph-level differences and the
  case count, and label the section "descriptive".
- Report the size mix inside each subgroup. Shifts change edge density, so a
  quality difference may be a density effect, not a family effect.
- Never pool the subgroups into one headline number without also showing both.

## 10. Retrospective versus prospective

| Aspect | Retrospective (PR #10) | Prospective (Phase 3C) |
|---|---|---|
| Graphs | G0001–G0100 | G0101–G0130 |
| Outcomes already seen | yes | no |
| Status | exploratory robustness | confirmatory, one-shot |
| Label in any output | "retrospective exploratory" | "prospective confirmation" |
| May be cited as independent evidence | no | yes, if the holdout procedure is followed |

The retrospective pairwise result (pairwise minus fixed = +0.000251,
95 % interval [−0.003279, 0.003585]) does not support a superiority claim and
must not be presented as prospective evidence.

## 11. Audit of PR #10

PR #10 is draft, open and unmerged. Commit `5d55c99` addressed several earlier
findings. Current state, checked against the branch content:

| # | Earlier finding | Current state | Status |
|---|---|---|---|
| 1 | `case_decisions.csv` listed in the manifest but missing | The script writes the file and the manifest lists what it writes, but the published bundle still omits the 9,000-row file while listing it in `outputs`. The stated reason is disclosure risk. | **OPEN** — either publish under authorisation and re-hash, or remove it from `outputs` and add a `withheld_outputs` key with a reason |
| 2 | Digest calculation is line-ending sensitive | Both a raw and an LF-normalised digest are recorded, and a test covers LF/CRLF equality. New finding: the field named `input_sha256_raw_bytes` equals the LF hash and does not match the file on a CRLF checkout (verified: raw `d3ca3cce…` vs recorded `615c1e0a…`; the LF hash matches). | **PARTIAL** — the normalised digest is sound; the raw field must be renamed or dropped as canonical |
| 3 | Population validator does not enforce the expected graph count | The entry point now rejects anything except exactly 3,600 rows and the exact ID set G0001–G0100. `validate_population` itself still checks only 36 rows per graph, so a library call can pass a smaller population. | **FIXED at entry point**; residual library-level gap |
| 4 | Negative regret is clipped to zero | Clipping removed; a quality above the feasible oracle by more than `1e-12` raises an error; a test injects an invalid oracle. | **FIXED** |
| 5 | Per-fold model seeds are not fully recorded | `fold_provenance.csv` records `split_seed`, `model_seed` (2027–2041), membership hashes, pair counts and convergence; the manifest states the formula. | **FIXED** |
| 6 | Leakage diagnostic uses 200 trees while the selector uses 500, without recording it | The diagnostic now uses the supplied tree count, 500 by default, and records `leakage_diagnostic_trees` in the manifest and `extra_trees_estimators` per split. | **FIXED** |

New inconsistencies found in this audit:

| # | Finding | Effect |
|---|---|---|
| 7 | `RETROSPECTIVE_PAIRWISE_RESULTS.md` says "19 focused tests"; the two revision test files contain 13 test functions | Documentation claim does not match the repository |
| 8 | The older `data/ml/revision/neha_ml/manifest.json` keeps the pre-fix schema: `input_sha256` only, no normalised hash, no fold provenance file, and it lists `case_decisions.csv` | Two manifest schemas now exist on one branch |
| 9 | `validate_population` accepts any population size, while the entry point rejects it | Behaviour depends on the call path |
| 10 | The pairwise ranker uses the key `budget`, while the raw data uses `shots_per_circuit` and the protocol uses B256/B512 | A join between the ledgers and the ML tables needs an explicit mapping |

Issue 10 is not an error in PR #10; it is a join requirement for Phase 3C.

## 12. Not authorised

- No prospective run.
- No change to the submitted 70/15/15 results or paper tables.
- No merge of PR #10.
- No tuning of M5, and no use of retrospective fold outcomes to change the five
  candidate definitions.
