# Phase 3C — Resource Accounting Contract

Status: **PROPOSED** for the cost formulas; the ledger itself is committed
implementation (`b89cc98`).

Purpose: define one set of cost quantities that can be computed from the
execution ledger, so that no result ever infers circuit executions from
optimizer iterations.

---

## 1. Counting rule

A **circuit execution** is one call of the simulator that returns measurement
counts. It is counted at the simulator boundary. An **optimizer evaluation** is
one call of the objective function by the classical optimizer. One optimizer
evaluation normally costs exactly one circuit execution, but the two numbers
are not interchangeable and must never be derived from each other.

The ledger writes one row per circuit execution. Run totals are copied onto
every row of the run when the run ends. The committed columns are:

```
dataset_version, code_commit, source_tree_hash, run_id, parent_run_id,
attempt_order, graph_id, graph_hash, config_id, configuration_hash,
noise_condition, noise_model_hash, qaoa_seed, master_seed, replicate_index,
execution_role, eval_index, execution_index, optimizer_evaluations,
circuit_executions, shots_per_circuit, recorded_shot_budget,
total_executed_shots, circuit_depth, two_qubit_gates,
transpiled_circuit_hash, simulator_seed, backend_name, simulator_method,
device, package_versions, wall_seconds, run_start_timestamp,
run_end_timestamp, run_status, failure_reason
```

`execution_role` is one of `optimizer_eval`, `final_sampling`,
`fixed_parameter_eval`. `eval_index = -1` marks the final sampling execution.

## 1.1 N0 parameter source for N1/N2

For each N1/N2 execution, the parameters come from the successful N0 run with
the same `(graph_id, config_id, qaoa_seed, replicate_index)`. The selected
successful attempt is identified by `run_id` and recorded as `parent_run_id` on
the N1/N2 ledger rows. N1/N2 never re-optimize.

## 2. Required quantities

| Quantity | Definition | Source |
|---|---|---|
| Optimizer evaluations | `optimizer_evaluations` for the run | ledger, run total |
| Simulator circuit executions | count of execution rows for the run; equals `circuit_executions` | ledger |
| Final sampling executions | rows with `execution_role = final_sampling` | ledger |
| Fixed-parameter executions | rows with `execution_role = fixed_parameter_eval` | ledger |
| Shots per circuit | `shots_per_circuit` | ledger |
| Total executed shots | `total_executed_shots`; also `sum(shots_per_circuit)` over execution rows | ledger, must agree |
| Circuit depth | `circuit_depth` per execution | ledger |
| Two-qubit gate count | `two_qubit_gates` per execution | ledger |
| Wall-clock runtime | `sum(wall_seconds)` over execution rows | ledger |
| Backend, method, device | `backend_name`, `simulator_method`, `device` | ledger |
| Provenance | `code_commit`, `source_tree_hash`, `package_versions`, `dataset_version` | ledger + provenance JSON |

Reconciliation rule, checked by `validate_ledger`:

- `count(rows) == circuit_executions` for every run;
- `sum(shots_per_circuit) == total_executed_shots` for every run;
- `optimizer_evaluations <= circuit_executions` for an optimized run;
- exactly one `final_sampling` row for a completed optimized run;
- `execution_index` values are unique inside a `run_id`;
- `run_id` is unique per attempt.

## 3. Budgets and limits

| Budget | Value | Meaning |
|---|---|---|
| Shots per circuit | 256 (B256) or 512 (B512) | per-circuit shot limit, set by the configuration |
| Execution budget | 80 circuit executions per N0 run | hard cap, enforced before submission |
| Shot budget | `80 × shots_per_circuit` per N0 run | derived from the two above |
| Optimizer budget | at most 79 executions per optimized run | one execution kept for final sampling |
| Final-sampling reservation | 1 execution | always reserved in an optimized run |
| Fixed-parameter runs | 1 execution each | N1/N2 reuse the N0 angles |

B256 and B512 are **per-circuit shot limits**, not total execution budgets.
They are the feasibility labels used by the ML analysis. Never describe them as
total cost.

The historical runs used a different cap before the ledger existed. Do not
apply the 80-execution rule backwards to historical rows. The historical
`circuit_executions` mean is 61.4896 per N0 row under the older setting.

### Early optimizer termination

The optimizer may stop before the budget for three reasons:

1. It converged.
2. It reached the execution cap. `run_qaoa` catches `ExecutionLimitError`, stops
   the optimizer, and uses the best parameters found so far. This is required
   because SciPy's PRIMA COBYLA can ask for evaluations past the limit.
3. It failed. The run is written with `run_status = failed` and a
   `failure_reason`.

In cases 1 and 2 the run is complete and costed normally. In case 3 the run is
incomplete: its executions still count (the shots were spent), but it provides
no N1/N2 parameters.

### Failed and incomplete runs

- Attempts are never deleted automatically. A rerun creates a new `run_id` with
  a new random suffix and appends new rows.
- An incomplete attempt stays in the ledger and is excluded from analysis by
  `run_status`, not by deleting rows.
- A crash before the CSV append loses those rows. The ledger is an audit trail,
  not a transactional database. The protocol must state the re-run rule and the
  possible duplicate attempt.
- Costs are reported for completed runs and for all attempts. The two totals
  must be shown separately as `cost_completed` and `cost_all_attempts`.

## 3.1 Attempt handling policy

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
- Incomplete and failed attempts remain recorded in the ledger.
- Never sum failed attempts into successful-run quality.
- Report failed attempts and their consumed resources separately.
- Never silently select a favourable retry based on outcomes.

## 3.2 Cost measure

Each cost measure is reported in its own unit: executions, shots, runtime
(seconds), or a vector of these. Incomparable resource measures are never
collapsed into an unexplained scalar.

## 3.3 Budget-to-feasibility-filter mapping

- B256 means candidate circuit executions feasible under the 256-shots-per-circuit
  constraint.
- B512 means candidate circuit executions feasible under the 512-shots-per-circuit
  constraint.
- These are per-circuit constraints, not total execution budgets.

## 4. Two cost perspectives

Let a **unit** be `(graph, config, seed)`. In one unit:

- N0 is optimized: `E0` executions, `S0` shots.
- N1 and N2 each run once with the N0 angles: `E1 = E2 = 1`, `S1 = S2 = shots`.

### Marginal cost

The incremental cost of the noisy conditions, excluding the shared N0
optimization:

```
cost_marginal(unit) = S1 + S2
executions_marginal(unit) = E1 + E2 = 2
```

This answers: "what does adding noise evidence cost?" It is the right view for
budgeting extra noise conditions or extra seeds for N1/N2.

### Amortized cost

The N0 optimization produces angles that are reused by three conditions. Allocate
the N0 cost equally across them (one third per condition):

```
N0 allocated cost = S0 / 3
N1 allocated cost = S0 / 3 + S1
N2 allocated cost = S0 / 3 + S2
cost_total(unit) = S0 + S1 + S2
```

Check: `N0 + N1 + N2 allocated = S0 + S1 + S2 = cost_total`. No N0 cost is
counted twice. Report marginal and amortized costs separately. Do not add a
marginal figure to an amortized figure.

An alternative weighting (N0 gets one half, because it alone requires the
optimizer) is recorded as OPEN. The equal split is the default because the three
conditions are reported as separate decision cases of equal standing.

### Aggregation levels

Report costs at all four levels, labelled:

1. **Per execution** — the ledger row.
2. **Per unit** — `(graph, config, seed)`, from the run totals.
3. **Per graph** — sum over 12 configs × seeds; the scientific sampling unit.
4. **Per condition / per budget** — sum or mean over the cases used in one ML
   comparison.
5. **Aggregate** — over all graphs and seeds, always with the number of units.

Never add a marginal figure to an amortized figure. Never sum per-condition
amortized costs and also add the N0 total.

### Worked example (planning, not a measurement)

Under the ledger upper bound of 80 executions per N0 run, with 384 mean shots
per circuit:

- N0 per unit: 80 executions, 30,720 shots (S0).
- N1 per unit: 1 execution, 384 shots (S1).
- N2 per unit: 1 execution, 384 shots (S2).
- N0 allocated cost = S0 / 3 = 10,240 shots.
- N1 allocated cost = S0 / 3 + S1 = 10,624 shots.
- N2 allocated cost = S0 / 3 + S2 = 10,624 shots.
- marginal = S1 + S2 = 768 shots.
- total = S0 + S1 + S2 = 31,488 shots.
- conservation: 10,240 + 10,624 + 10,624 = 31,488 shots = total.

For 30 graphs × 12 configs × 3 seeds = 1,080 units: total upper bound 34.01 M
shots, marginal 0.83 M shots. These numbers are a planning bound. Replace them
with ledger sums after the first run.

## 5. Where the ML analysis uses cost

The ML protocol treats B256/B512 as feasibility labels. It does not treat them
as cost. A separate cost table joins the ledger to the ML decisions:

- chosen configuration per `(graph, noise, budget)`;
- its marginal and amortized shot cost;
- the feasible oracle's cost;
- the quality gain per million shots.

This join is **not** part of the primary metric. It is a secondary descriptive
table. No cost value may be used as a model feature for the target graph.

## 6. Missing fields

The committed ledger cannot yet express these quantities. They are recorded as
gaps, not worked around:

| Field | Status | Notes |
|---|---|---|
| `noise_model_hash` | IMPLEMENTED in ledger | sha256 of noise condition parameters; populated per run |
| `parent_run_id` | IMPLEMENTED in ledger | links N1/N2 rows to the N0 attempt that supplied parameters; None for N0 |
| `attempt_order` (was `attempt_ordinal`) | IMPLEMENTED in ledger | orders retries of one unit; default 1 |
| `configuration_hash` (was `experiment_config_hash`) | IMPLEMENTED in ledger | global experiment config hash per row |
| run start/end timestamps | IMPLEMENTED in ledger | ISO-8601 UTC, set at begin_run / finish_run |
| `recorded_shot_budget` (was `total_shot_budget`) | IMPLEMENTED in ledger | shot budget enforced for the run, recorded per row |
| `dataset_version` on raw CSVs | IMPLEMENTED (prospective) | Prospective raw results include `dataset_version` (`nqcomp-2027-v1`); historical CSVs keep `schema_version` only and are never rewritten. |

Until these are closed, cost reports must state which quantities are computed
from the ledger and which are joined from provenance or assumed.

## 7. Validation

`tools/verify_phase3c.py` recomputes the planning arithmetic in this document
and checks the formulas. It does not run QAOA and does not read prospective
outcomes. The ledger schema itself is checked by the committed
`validate_ledger`.
