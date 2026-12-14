# Phase 3C — Response to Neha and PR #10

Repository: `C:/Users/SANJAYRAM/QAOA-revision-2027`, branch
`revision/nqcomp-2027`, revision `b89cc98`.
PR #10 reviewed at head `5d55c99`. The PR is draft, open and unmerged. This
document does not approve, merge or change it.

---

## 1. What is approved

| Item | Status | Basis |
|---|---|---|
| Retrospective 5-fold × 3-repeat evaluation as exploratory analysis | approved | Sanjay's earlier approval; correctly labelled in PR #10 |
| Pairwise logistic baseline with fixed C = 1, no tuning, dry run first | approved | `PAIRWISE_DRY_RUN.md` records the approval |
| Graph-level splitting, graph-clustered inference | approved | `DECISIONS.md` D12, D26 |
| B256/B512 as per-circuit feasibility labels | approved | `DECISIONS.md` D22 |
| Historical raw data stays untouchable | approved | `DECISIONS.md` D11 |

Nothing else in PR #10 is approved. The prospective protocol in this package is
PROPOSED.

## 2. What needs correction in PR #10

| # | Issue | Required action |
|---|---|---|
| 1 | `case_decisions.csv` is listed in `manifest.json` `outputs` but is not in the bundle | Either publish it with authorisation and re-hash the bundle, or remove it from `outputs` and add `withheld_outputs` with the reason. A manifest must describe the files that exist. |
| 2 | `input_sha256_raw_bytes` differs by checkout | Keep the LF-normalised digest as canonical. Rename the raw field to `input_sha256_worktree_bytes` and mark it non-portable, or drop it. Verified on this machine: raw `d3ca3cce…`, recorded `615c1e0a…`, LF hash matches. |
| 3 | The older `neha_ml/manifest.json` uses the pre-fix schema | Regenerate it, or mark it superseded, so one branch does not carry two manifest schemas. |
| 4 | `RETROSPECTIVE_PAIRWISE_RESULTS.md` says "19 focused tests"; the two revision test files define 13 | Correct the count or state which additional tests are included. |
| 5 | `validate_population` does not check the graph count; only the entry point does | Add the population check inside the validator, or document that the validator is not a population guard. |

## 2.1 Agreed correction scope for PR #10 (Neha implements; Sanjay does not duplicate)

Neha will implement the following corrections on her branch. Sanjay does not
edit PR #10.

1. **withheld_outputs correction**: add a `withheld_outputs` key with the reason
   for `case_decisions.csv`, or publish it under authorisation and re-hash.
2. **Canonical LF-normalised hash**: keep the LF-normalised digest as canonical;
   rename or drop the raw-byte field (`input_sha256_raw_bytes`).
3. **Superseded label for the older manifest**: mark
   `data/ml/revision/neha_ml/manifest.json` as superseded or regenerate it, so
   one branch does not carry two manifest schemas.
4. **Clarification that 19 tests include additional selector tests**: correct the
   "19 focused tests" claim in `RETROSPECTIVE_PAIRWISE_RESULTS.md` or state which
   additional tests are included.
5. **Population guard inside `validate_population`**: move the population-count
   check into the validator, not only the entry point.
6. **Explicit ML budget-to-feasibility-filter mapping**: document that `budget`
   in the ML tables maps to the B256/B512 feasibility filter, not to a ledger
   column.

`case_decisions.csv` stays private; its disclosure is an OPEN decision
(P3C-D25).

## 3. What requires a joint decision

| ID | Decision | Why it is joint |
|---|---|---|
| P3C-D02 | 20 familiar + 10 shifted composition | It fixes the confirmatory claim |
| P3C-D04 | Shifted settings p = 0.50, d = 6 | It fixes what "shift" means |
| P3C-D11 | Three seeds (1000–1002) | It fixes cost and the analysis |
| P3C-D13 | Extra seeds on G0001–G0100 | It changes the historical evidence base |
| P3C-D16 | Marginal and amortized cost formulas | It fixes reported cost |
| P3C-D18 | The five frozen methods | No method may be added after opening |
| P3C-D20 | Primary metric = mean selected quality | It fixes the success criterion |
| P3C-D23 | Holdout freeze and opening | One shot only |
| P3C-D24 | Independent witness | Not assigned |
| P3C-D25 | Publish or withhold `case_decisions.csv` | Disclosure risk vs reproducibility |

## 4. Graph schema and feature extraction

Required handoff, per graph:

`graph_id, split, family, num_nodes, num_edges, probability, degree,
graph_seed, generator, generator_version, hash_scheme, graph_hash, edge_list,
is_connected, duplicate_edges, degree_min, degree_max, degree_mean, density,
population_version, manifest_status`

Machine-readable schema: `schemas/graph_manifest.schema.json`.
Manifest: `graphs/prospective_graph_manifest.csv` (30 rows, sha256 in
`.sha256`).

Feature-extraction requirements:

1. Read `edge_list`. Do not rebuild the graph from `probability = 0.35` and
   `degree = 4`. That rebuild returns a different graph for shifted settings.
2. Recompute `graph_hash` and abort if it differs from the manifest.
3. Keep only pre-execution structural features.
4. The shifted indicator is omitted from predictive features. Familiar/shifted
   classification is kept solely for reporting and subgroup analysis. The declared
   manifest family is authoritative. Graph structural features are computed from
   the actual edge lists.
5. Do not use `graph_seed` or `graph_id` as features.
6. Record the ordered feature list and its code hash before the holdout opens.

## 5. Seed coverage decision

Recommended: **3 seeds, 1000, 1001 and 1002, on the 30 new graphs only.**

- 3,240 new raw rows.
- 88,560 executions upper bound, 34.01 M shots upper bound.
- 58 % of the historical execution count.
- Six seeds are not approved: 6,480 rows, 177,120 executions, 68.01 M shots.
- No extra seeds on the old 100 graphs: one extra seed alone costs 98,400
  executions.

The replicate index is the rank of the seed in sorted order. N0 and N1/N2 use
the same association. A reversed seed tuple must give the same association.

What Neha needs to confirm:

- labels are aggregated as a prespecified mean over the three seeds;
- per-seed results are reported separately as sensitivity only;
- the 2-seed historical subset stays labelled historical.

## 6. Ledger fields and cost definitions

Ledger columns available today (36): `dataset_version, code_commit,
source_tree_hash, run_id, parent_run_id, attempt_order, graph_id, graph_hash,
config_id, configuration_hash, noise_condition, noise_model_hash, qaoa_seed,
master_seed, replicate_index, execution_role, eval_index, execution_index,
optimizer_evaluations, circuit_executions, shots_per_circuit,
recorded_shot_budget, total_executed_shots, circuit_depth, two_qubit_gates,
transpiled_circuit_hash, simulator_seed, backend_name, simulator_method,
device, package_versions, wall_seconds, run_start_timestamp,
run_end_timestamp, run_status, failure_reason`.

The seven fields added in Phase 3C.1 are: `parent_run_id`, `attempt_order`,
`configuration_hash`, `noise_model_hash`, `recorded_shot_budget`,
`run_start_timestamp`, `run_end_timestamp`.

Rules the ML side must respect:

- use `execution_role` to separate `optimizer_eval`, `final_sampling` and
  `fixed_parameter_eval`;
- never infer executions from optimizer iterations;
- join ML cases to the ledger on `dataset_version, graph_id, config_id,
  noise_condition, qaoa_seed, replicate_index, run_id` and attempt identity
  (`parent_run_id` for noisy rows, `attempt_order`);
- for N1/N2, the successful N0 attempt is the parent run: its `run_id` is
  recorded as `parent_run_id` on the N1/N2 ledger rows; N1/N2 never
  re-optimize and reuse the N0 angles;
- report marginal and amortized cost separately;
- B256/B512 are per-circuit limits.

`dataset_version` on prospective raw CSVs: IMPLEMENTED via `src/evaluation.py`
(`nqcomp-2027-v1`); historical CSVs keep `schema_version` only and are never
rewritten (P3C-D29, Phase 3C.3).

## 7. Pairwise retrospective status

- The dry run passed and is a one-fold feasibility check, not a result.
- The 5-fold × 3-repeat comparison is exploratory. Its published numbers:
  pairwise 0.706761 vs fixed 0.706510, difference +0.000251, 95 % interval
  [−0.003279, 0.003585]. The interval includes zero.
- It must not be cited as prospective evidence, as a superiority claim, or as a
  reason to retune ExtraTrees.
- It may continue as a separately labelled exploratory analysis, with C = 1 and
  no tuning.

## 8. Holdout responsibilities

| Task | Owner |
|---|---|
| Generate prospective outcomes, store them outside `data/results/` | Sanjay |
| Keep the holdout closed until sign-off | Sanjay |
| Verify the freeze hashes and the opening record | Witness (OPEN) |
| Run the frozen analysis once after opening | Neha |
| Publish the opening record and the data hash | Sanjay |
| Report any deviation in the results document | Joint |

Neha must not access prospective outcomes before the opening record is signed.
The opening procedure, the compromise rule and the replacement block are in
`HOLDOUT_GOVERNANCE.md`.

## 9. Actions requested from Neha

1. Reply to P3C-D02, D04, D11, D16, D18, D20 and D23 with agree or disagree.
2. Fix or explicitly reject the five corrections in §2.
3. Confirm the edge-list feature path and the constant-zero shifted encoding.
4. Confirm the ledger join keys and both cost views.
5. Confirm that the retrospective analysis remains exploratory and will not be
   presented as confirmation.
6. Name the independent witness, or accept P3C-D24 as OPEN.

## 10. Phase 3C.6 response to the Phase 3C.5 review

Both blockers are addressed. No prospective run, outcome access, or holdout
opening occurred.

### A. Canonical reproducibility across ZIP and fresh bundle checkout

- The canonical digest rule is now the SHA-256 of LF-normalised bytes. The exact
  algorithm is documented in `REPRODUCIBILITY.md` and implemented once in
  `src/provenance.py`.
- The checksum manifest is generated after every other package file and does not
  list itself. The external `phase3c_release_metadata.json` records the manifest
  hash, ZIP hash, bundle hash, final HEAD and parent.
- `ARTIFACT_MANIFEST.json` lists every model, selection, prediction, analysis
  script, statistical setting, feature schema, source file and the pinned
  environment.
- The ZIP and a fresh clone of the Git bundle are verified with the same
  commands (`verify_checksums.py`, `verify_phase3c.py`, `pytest`).

### B. Three-seed prospective quality pipeline

- `src/prospective.py` implements schema validation, attempt identity checks,
  retry resolution, three-seed aggregation, frozen decision validation,
  complete-case exclusion and a separate cost-ledger validation.
- `scripts/analyze_phase3c.py` runs the twelve required stages end to end.
- `tests/test_phase3c_pipeline.py` covers the complete synthetic dataset, missing
  seed, retry, retry exhaustion, missing decision, invalid configuration,
  invalid budget, wrong dataset version and hash, conflicting run identity,
  parent-N0 mismatch, common complete-case exclusion, the 24-graph threshold
  and determinism.
- The synthetic command and expected output are in `REPRODUCIBILITY.md`.

### Reconciled artifact hashes

Phase 3C.5 recorded model and prediction hashes that do not match the delivered
artifacts. Phase 3C.6 preserves the delivered artifacts and records their actual
canonical hashes in `FREEZE_MANIFEST.md` and `ARTIFACT_MANIFEST.json`. The
model-generation source commit is `d47d78f`; the model-generation source tree
hash is `2f6f27f...`. The delivered HEAD and parent are recorded externally.

### Still open

- Joint sign-off of P3C-D30 to D33 and the earlier 15 PROPOSED decisions.
- An independent witness for the holdout opening (P3C-D24 remains OPEN).
- No confirmatory claim is made until at least 24 of 30 graphs are complete and
  the opening record is signed.
