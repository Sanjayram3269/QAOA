# Phase 3C.6 — Seed-Level Quality Pipeline Contract

Status: **PROPOSED**. This document defines the prospective input contract and
the end-to-end analysis pipeline. It does not create an outcome and does not
open the holdout.

Implementation: `src/prospective.py`. Entry point: `scripts/analyze_phase3c.py`.
Tests: `tests/test_phase3c_pipeline.py`.

---

## 1. Raw quality-result schema

One row is one attempt of one candidate cell. No seed or attempt identifier is
discarded.

| Field | Type | Rule |
|---|---|---|
| `dataset_version` | string | Must equal `nqcomp-2027-v1`. |
| `graph_id` | string | Must be one of the 30 manifest graph IDs. |
| `graph_hash` | string | Must equal the manifest structure hash. |
| `config_id` | string | Must be one of `C01`–`C12`. |
| `noise_condition` | string | One of `N0`, `N1`, `N2`. |
| `qaoa_seed` | integer | One of `1000`, `1001`, `1002`. |
| `replicate_index` | integer | `1000 -> 0`, `1001 -> 1`, `1002 -> 2`. |
| `run_id` | string | Unique attempt identity. |
| `attempt_order` | integer | `1` for the initial attempt, `2` for the one retry. |
| `run_status` | string | `success` or `failed`. |
| `success` | integer | Must agree with `run_status`. |
| `expected_approximation_ratio` | number | Approved quality metric; required for a successful attempt. |

A **candidate cell** is `graph_id × config_id × qaoa_seed × noise_condition`.

The loader rejects: an unknown graph, a graph-hash mismatch, an unknown
configuration, an unknown noise condition, a seed outside the prescribed set, a
replicate mismatch, an empty or duplicate `run_id`, a conflicting attempt
status, a non-contiguous attempt order, more than one retry, a duplicate attempt
identity, and a successful attempt without a quality value.

## 2. Retry policy

- At most one technical retry, so at most two attempts per candidate cell.
- The retry keeps the candidate-cell identity and the prescribed seed
  derivation, uses a new `run_id`, and increments `attempt_order`.
- The **primary** result is the **first successful attempt by `attempt_order`**.
- Never choose the best-quality attempt.
- Failed attempts and their resource use are preserved.
- If every permitted attempt fails, the candidate cell is missing.
- Duplicate attempts are never averaged silently.

## 3. Three-seed aggregation

After attempt resolution, every `graph/config/noise` cell must have all three prescribed seeds. The approved metric is averaged over the three successful
seed-level cells. The output keeps the seed list, the source `run_id` values and
the aggregation rule. One validated row is produced per
`graph/config/noise`. Duplicate aggregate keys are rejected.

A graph has `12 configs × 3 noise conditions × 3 seeds = 108` required
successful quality cells. Cost records are never used to compute quality.

## 4. Frozen model decisions

Each method has one decision per `(graph, noise, budget)`:

- methods: `M1_fixed`, `M2_rule`, `M3_nearest`, `M4_extra_trees`,
  `M5_pairwise_logistic`;
- budgets: `B256`, `B512`;
- decision key: `(method, graph, noise, budget)`.

The validator rejects a duplicate decision key, an unknown configuration, an
unknown budget, an unknown graph, a wrong dataset version, and any
outcome-derived column. A missing decision is reported as a missing key and
excludes the graph; it is not imputed.

## 5. Complete-case policy and exclusion report

A graph is complete only if all required quality cells, all decisions, and all
key and status validations pass. The expected graph IDs come from the manifest.

If a graph is incomplete, the whole graph is excluded from all four primary
comparisons. The exclusion report is machine-readable (`exclusions.csv` and
`exclusions.json`) with columns:

| Column | Meaning |
|---|---|
| `graph_id` | Excluded graph. |
| `stage` | `attempt_resolution`, `seed_aggregation` or `decision_validation`. |
| `missing_key` | Exact missing cell or decision key. |
| `reason` | Human-readable reason. |

No value is imputed or replaced, and the expected design is never reduced
silently. If fewer than 24 graphs are complete, the primary analysis is marked
`descriptive_only_incomplete_primary` and no confirmatory superiority is
claimed. The graph remains the statistical unit.

## 6. Separate resource analysis

Execution cost is validated by `validate_cost_ledger` and stays separate from
quality aggregation.

- Identity: `run_id`, `attempt_order`, `qaoa_seed`, `replicate_index`, noise
  condition, `parent_run_id`, configuration, budget.
- Totals: circuit executions, shots, optimizer evaluations, runtime.
- Retries and failed attempts remain represented.
- `N0` runs have no parent. Every `N1` and `N2` run must reference an existing
  `N0` parent with the same graph, configuration, seed and replicate.
- Run totals are read once per run; they are never summed over per-execution
  rows and never averaged with quality logic.

## 7. Analysis stages

1. Load raw quality attempts.
2. Validate schema and identities.
3. Resolve retry attempts.
4. Determine successful seed-level candidate cells.
5. Aggregate three-seed quality.
6. Load and validate frozen model selections.
7. Compute graph completeness and exclusions.
8. Construct one common complete graph set for all four comparisons.
9. Perform the paired graph-level analysis.
10. Apply the bootstrap, sign-flip and Holm procedures.
11. Produce the primary and secondary outputs.
12. Produce the exclusion report and the full provenance report.

Primary comparisons: `M2/M3/M4/M5` versus `M1`. Frozen settings: graph-level
paired differences, 2,000 bootstrap repetitions (seed 2027), 1,000,000
sign-flip permutations (seed 20271213, two-sided, plus-one correction), Holm
across four comparisons, complete-case threshold 24.

## 8. Open items

- Joint sign-off of the decision register is still required.
- An independent witness is still unassigned.
- No prospective outcome exists; the holdout remains closed.
