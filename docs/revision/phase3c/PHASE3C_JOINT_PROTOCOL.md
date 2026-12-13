# Phase 3C — Joint Experimental Protocol

Status: **PROPOSED**. This package is ready for joint review, not for
execution. No prospective outcome exists, and none may be generated until the
sign-off block at the end of this document is complete.

Repository: `C:/Users/SANJAYRAM/QAOA-revision-2027`
Branch: `revision/nqcomp-2027`
Source revision: `b89cc98`
Frozen baseline: `44c26ad` (unchanged)
PR #10: draft, open, unmerged, not modified

---

## 1. Objective

Define one internally consistent experimental protocol for the NQComp 2027
revision, covering:

1. the prospective graph population;
2. seed and replicate coverage;
3. execution-resource accounting;
4. ML baselines and evaluation;
5. prospective holdout governance;
6. reproducibility, provenance and implementation requirements;
7. the joint decision record and open issues.

Phase 3C produces no experimental result. It produces the rules that Phase 4
would follow.

## 2. Documents in this package

| Document | Content | Status |
|---|---|---|
| `PHASE3C_JOINT_PROTOCOL.md` | umbrella protocol, readiness, sign-off | PROPOSED |
| `GRAPH_POPULATION_SPEC.md` | 30-graph population, schema, hash, validation, feature rules | PROPOSED |
| `SEED_COVERAGE_PLAN.md` | seed hierarchy, plans A/B/C, cost, recommendation | PROPOSED |
| `RESOURCE_ACCOUNTING_CONTRACT.md` | ledger quantities, budgets, marginal/amortized formulas, gaps | PROPOSED |
| `ML_EVALUATION_PROTOCOL.md` | five methods, CV, metrics, statistics, PR #10 audit | PROPOSED |
| `HOLDOUT_GOVERNANCE.md` | freeze list, access, opening, compromise | PROPOSED |
| `DECISION_REGISTER.md` | every decision with evidence and status | mixed |
| `NEHA_RESPONSE.md` | response and required actions for Neha | PROPOSED |
| `schemas/graph_manifest.schema.json` | machine-readable graph manifest schema | PROPOSED |
| `schemas/seed_manifest.schema.json` | machine-readable seed manifest schema | PROPOSED |
| `graphs/prospective_graph_manifest.csv` | the 30 generated graphs | PROPOSED |
| `graphs/prospective_graph_manifest.sha256` | manifest checksum | PROPOSED |
| `seeds/seed_manifest.csv` | seed design | PROPOSED |
| `VERIFICATION_REPORT.md` | protocol-level checks and results | final for this package |
| `CHECKSUMS.sha256` | hashes of every package file | final for this package |

## 3. What is proposed, in one page

**Graphs.** 30 new graphs, G0101–G0130. 20 use the original settings
(ER p = 0.35, RR d = 4), two per family–size cell. 10 use denser settings
(ER p = 0.50, RR d = 6), one per family–size cell. Both families are kept. No
third family. Graph seeds come from block 30000. The manifest carries the full
edge list, a structure-only hash, the generator version and a connectivity flag.

**Features.** Extraction reads the edge list. It no longer rebuilds a graph from
`p = 0.35` and `d = 4`. The graph hash is recomputed and checked before
features are used. The declared manifest family is authoritative. Graph
structural features are computed from the actual edge lists. The shifted
indicator is omitted from predictive features; familiar/shifted classification
is kept solely for reporting and subgroup analysis.

**Seeds.** Three QAOA seeds on the 30 new graphs: 1000, 1001, 1002. Six seeds
are not approved. No extra seeds on G0001–G0100. Historical rows keep seed
labels 1000/1001 and stay separate. Eight independent role streams per run, with
no arithmetic offsets.

**Cost.** The ledger counts simulator executions, not optimizer iterations.
Marginal cost covers N1/N2 only. Amortized cost splits N0 across the three
conditions that reuse it. B256/B512 stay per-circuit feasibility labels.

**ML.** Five frozen methods: train-only fixed, train-only rule, nearest
neighbour, ExtraTrees, pairwise logistic with C = 1. Graph-grouped CV, no
tuning, graph-clustered inference, one primary metric (mean selected quality).
Retrospective results stay exploratory.

**Holdout.** Freeze the manifest, seeds, features, models, metrics, cost rules
and source hashes. One authorised opening. No changes after opening. A
compromise voids the exposed graphs and replaces them.

## 4. Arithmetic summary

| Quantity | Value | Source |
|---|---:|---|
| Prospective graphs | 30 | manifest |
| Familiar / shifted | 20 / 10 | manifest |
| Configurations | 12 | `src/configurations.py` |
| Conditions | 3 (N0, N1, N2) | config |
| Seeds on new graphs | 3 | plan B |
| New raw rows | 3,240 | 30 × 12 × 3 × 3 |
| Decision cases | 180 | 30 × 3 × 2 budgets |
| Executions per N0 run, cap | 80 | ledger |
| Final-sampling reservation | 1 execution | ledger |
| New executions, upper bound | 88,560 | 30 × (12 × 3 × 80 + 24 × 3) |
| New shots, upper bound | 34,007,040 | executions × 384 |
| New executions, empirical estimate | 68,569 | committed-data means |
| Historical spend | 152,375 executions / 58,619,136 shots | committed CSVs |
| Plan B vs historical | 58 % of executions | computed |

The upper bound assumes every optimizer run uses the full 80-execution cap. The
empirical estimate uses the committed two-seed data as a planning figure and is
not a measurement of the new protocol.

## 5. Reproducibility and implementation requirements

These are preconditions for any Phase 4 run:

1. The graph manifest is signed off and hashed; the hash is in the holdout
   record.
2. The seed manifest is signed off and hashed.
3. Feature extraction consumes the edge list and verifies the graph hash.
4. The ledger is written for every run, and the missing fields in
   `RESOURCE_ACCOUNTING_CONTRACT.md` §6 are either added or explicitly waived in
   the holdout record. The Phase 3C.1 revision adds noise_model_hash,
   parent_run_id, attempt_order, configuration_hash, run timestamps and
   recorded_shot_budget; only dataset_version on raw CSVs remains open.
5. The provenance JSON is written with `provenance_schema_version 2.0`, a clean
   working tree, and `source_revision` without the `-dirty-` suffix.
6. The experiment configuration hash is recorded and unchanged.
7. Package versions are recorded per run.
8. No historical file is rewritten. New data goes to a new dataset version and
   a new directory.
9. The frozen model and baseline code are identified by hash.
10. The analysis script that opens the holdout is committed before the opening.

A dirty tree is acceptable for exploratory work. It is **not** acceptable for
the prospective run. The run must be made from a committed revision, and the
provenance must show `working_tree_clean = true` and a plain commit
`source_revision`.

## 6. Consistency with Phase 3B

| Phase 3B component | Phase 3C use |
|---|---|
| `derive_seed`, eight namespaces | seed manifest and plan |
| `seed_replicate_map` | replicate index 0/1/2, order-independent |
| `ExecutionLedger` 36 columns | cost contract |
| 80-execution cap with final reservation | budgets |
| `run_id` per attempt | cost_all_attempts |
| `append_ledger_csv` uniqueness | rerun policy |
| `source_tree_hash`, `source_revision` | holdout freeze and provenance |
| `validate_ledger`, `validate_provenance` | pre-open checks |
| `validate_raw_results` | post-run validation |

Gaps found while writing this protocol are recorded as OPEN in the decision
register. They do not change the committed implementation.

## 7. Readiness for joint sign-off

| Requirement | State |
|---|---|
| Population defined and generated | yes (PROPOSED) |
| Population arithmetic verified | yes, 55 checks pass |
| Graph IDs and hashes unique | yes |
| Duplicates against G0001–G0100 | none |
| Seed plan and arithmetic | yes (PROPOSED) |
| Cost contract and formulas | yes (PROPOSED) |
| ML protocol frozen list | yes (PROPOSED) |
| PR #10 audit | done; 4 fixed, 1 partial, 1 open, 5 new findings |
| Holdout governance | defined (PROPOSED) |
| Prospective outcomes generated | no, by design |
| Historical data touched | no |
| PR #10 merged or changed | no |

Remaining blockers for sign-off:

1. Agreement on P3C-D02, D04, D11, D16, D18, D20, D23 (all PROPOSED).
2. Decision on P3C-D13 (extra seeds on old graphs).
3. Assignment of the independent witness (P3C-D24).
4. Decision on the PR #10 disclosure and digest items (P3C-D25, D26).

## 8. Sign-off

Complete only by explicit written agreement of both named people. Leave blank
until then.

```text
Protocol version: phase3c-v1 (PROPOSED)
Graph manifest sha256: <fill at sign-off>
Seed manifest sha256: <fill at sign-off>
Source revision: <fill at sign-off>
Experiment config sha256: <fill at sign-off>

Sanjay:  name ................  date ............  signature ............
Neha:    name ................  date ............  signature ............
Witness: name ................  date ............  signature ............
```

Until this block is complete, the status of this package is PROPOSED and the
holdout is closed.

## 9. Limits of this package

- No prospective outcome exists, so no claim about generalisation can be made.
- The execution and shot numbers are bounds and planning estimates. They are not
  measurements of the new protocol.
- The shifted subgroup has 10 graphs. It supports description, not inference.
- The cost contract depends on ledger fields that do not all exist yet.
- Three seeds give two degrees of freedom for seed variance.
- PR #10 remains draft. Nothing in this package adopts its results as
  confirmatory evidence.
