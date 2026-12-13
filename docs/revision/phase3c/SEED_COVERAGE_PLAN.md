# Phase 3C — Seed and Replicate Coverage Plan

Status: **PROPOSED**. Six-seed coverage is **not approved**. This document
recommends a smaller plan and shows its cost.

Source revision: `b89cc98`. Seeded hierarchy: `src/reproducibility.py`.

---

## 1. What already exists

The submitted experiment used two QAOA run seeds, 1000 and 1001. It produced
2,400 N0 rows and 4,800 noisy rows. Those rows are immutable and keep their
identities:

- they are **historical** observations, not independent replicates of a new
  run;
- they must never be relabelled as a new seed stream;
- they must never be merged into a new dataset version without a separate
  `dataset_version` value and a documented join.

The committed Phase 3B hierarchy (`derive_seed`) gives eight independent
namespace-separated streams per run:

| Namespace | Controls |
|---|---|
| `graph` | graph-level auxiliary randomness |
| `parameter_initialization` | initial QAOA angles |
| `optimizer` | optimizer-level randomness (SPSA perturbation) |
| `transpilation` | transpiler seed |
| `optimizer_simulator` | simulator seed for each optimizer objective evaluation |
| `final_sampling` | simulator seed for the final measurement of the chosen angles |
| `noisy_simulator` | simulator seed for N1/N2 fixed-parameter execution |
| `ml` | ML-side randomness (folds, model seeds, bootstrap) |

Rules already implemented and tested:

- Seeds are derived with `SeedSequence` entropy
  `(master_seed, namespace_code, replicate_index, SHA-256(label codes))`.
- There are **no arithmetic offsets** such as `seed + 1`.
- The master seed is 2027.
- A duplicate QAOA seed is rejected; a duplicate derived role seed is detected.
- N1 and N2 use separate simulator streams.
- `qaoa_seed` is the historical `run_seed` (1000, 1001), so historical rows stay
  traceable.
- `replicate_index` is the rank of the seed in sorted order
  (`seed_replicate_map`), so tuple order never changes the association. N0 and
  N1/N2 use the same rule.

Seed levels must not be confused:

| Level | Example | Purpose |
|---|---|---|
| graph generation seed | 30000–30029 | defines the graph |
| QAOA run seed | 1000–1002 | defines an observation stream |
| master seed | 2027 | parent of all derived role seeds |

## 1.1 Seed-level interpretation (fixed by this plan)

- Three seeds are replicates, not three independent graphs.
- The independent sampling unit remains the graph.
- Seed-level findings are descriptive.
- The three-seed plan is not evidence of comprehensive seed-variability
  estimation.
- Six-seed coverage remains a possible future extension, not part of the
  current approved workload.
- No additional seeds on the historical 100 graphs are proposed for this
  revision.

## 2. Proposed seed sets

| Plan | New-graph seeds | New graphs | Rows on new graphs | Extra rows on G0001–G0100 |
|---|---|---:|---:|---:|
| A | 1000–1005 (6) | 30 | 6,480 | 14,400 |
| B (recommended) | 1000–1002 (3) | 30 | 3,240 | 0 |
| C (minimum) | 1000–1001 (2) | 30 | 2,160 | 0 |

Row formula for new graphs: `30 graphs × 12 configurations × 3 conditions × S
seeds`. For S = 6: 6,480. For S = 3: 3,240. For S = 2: 2,160.

Extra rows on the old 100 graphs: `100 × 12 × 3 × (S − 2)` = 3,600 for S = 3
and 14,400 for S = 6. These rows would be new runs on old graphs, not edits of
old rows. They would need a new dataset version and could never be presented as
part of the submitted results.

## 3. Execution and shot arithmetic

Two cost views are given for each plan.

- **Ledger upper bound**: every N0 run stops at the committed cap of 80 circuit
  executions, with one seat kept for final sampling. Every N1/N2 row uses one
  execution. Shots per execution are the configuration's 256 or 512, and the
  population mean is 384 (half of the configurations use each value).
- **Empirical estimate**: mean values from the committed 100-graph data,
  N0 mean 61.4896 executions and 23,656.6 shots per row, N1/N2 mean 1 execution
  and 384 shots per row. This is a planning estimate only. Those rows were made
  before the ledger existed, under the older 200-evaluation setting, so they are
  not ledger observations and must not be quoted as new-protocol measurements.

Per graph, per seed: 12 N0 runs and 24 N1/N2 runs = 36 runs. Ledger upper bound
per graph = `12 × 80 + 24 = 984` executions and `12 × 80 × 384 + 24 × 384 =
377,856` shots.

| Plan | New raw rows | Executions, upper bound | Shots, upper bound | Executions, empirical | Shots, empirical |
|---|---:|---:|---:|---:|---:|
| A (6 seeds) | 6,480 | 177,120 | 68.01 M | 137,138 | 52.76 M |
| B (3 seeds) | 3,240 | 88,560 | 34.01 M | 68,569 | 26.38 M |
| C (2 seeds) | 2,160 | 59,040 | 22.67 M | 45,712 | 17.59 M |

Reference figures from the committed data: 2,400 N0 rows used 147,575
executions and 56,775,936 shots; 4,800 noisy rows used 4,800 executions and
1,843,200 shots. Total historical spend: 152,375 executions and 58,619,136
shots.

Plan B is about 58 % of the historical execution count and 58 % of the
historical shot count, for 30 new graphs rather than 100.

Extra seeds on the old 100 graphs, ledger upper bound:

| Seeds added | Extra rows | Extra executions | Extra shots |
|---|---:|---:|---:|
| 1 extra seed (S = 3) | 3,600 | 98,400 | 37.75 M |
| 4 extra seeds (S = 6) | 14,400 | 393,600 | 151.00 M |

One extra seed on the old population costs more than the entire new 30-graph
plan B. It also rewrites the evidence base of the paper. This is why it is not
recommended.

## 4. Storage

Raw result files grow by about 250 bytes per row (measured on the committed
CSVs: 604,240 bytes / 2,400 rows and 1,192,455 bytes / 4,800 rows).

| Plan | Raw data | Ledger (estimate, 400 B/row) | Total estimate |
|---|---:|---:|---:|
| A | 1.6 MB | 71 MB | 73 MB |
| B | 0.8 MB | 35 MB | 36 MB |
| C | 0.5 MB | 24 MB | 24 MB |

The ledger gets one row per circuit execution, so it is much larger than the
raw results. The 400 B/row figure is an estimate from the 36 ledger columns and
must be replaced by the measured size of the first frozen ledger.

Wall-clock time is not predicted here. The committed data gives 3,313.6 s of
simulator runtime for all 2,400 N0 rows (about 1.38 s per row) and 26,168.3 s
for the 4,800 noisy rows (about 5.45 s per row). These are simulator-internal
times on the machine that produced the submitted data, not a forecast for this
machine. Report measured ledger time, not this estimate.

## 5. Scientific assessment

| Criterion | 2 seeds | 3 seeds | 6 seeds |
|---|---|---|---|
| Matches historical design | yes | partly | no |
| Can estimate within-graph seed variance | no | yes, 2 degrees of freedom | yes, 5 df |
| Can separate graph variance from seed variance | weakly | adequately | well |
| Can detect a seed-specific artefact | no | weakly | yes |
| Cost relative to plan C | 1.0 | 1.5 | 3.0 |
| New rows | 2,160 | 3,240 | 6,480 |

The scientific question of Phase 3C is whether the frozen selector generalises
to **new graphs**. Seed replication protects that answer against a lucky or
unlucky run, but it does not increase the number of independent graph units.
Going from 2 to 3 seeds gives a first estimate of seed variance at 50 % extra
cost. Going from 3 to 6 seeds doubles the cost again and buys precision in a
quantity that is not the primary claim.

## 6. Recommendation

**Recommend plan B: seeds 1000, 1001 and 1002 on the 30 prospective graphs.**

Reasons:

1. It gives a within-graph variance estimate, which two seeds cannot.
2. It keeps seed 1001, so the historical two-seed subset remains directly
   comparable.
3. It adds one clearly new stream, 1002, that no submitted row uses.
4. Its cost is 58 % of the historical run, not 170 %.
5. It leaves the old 100 graphs untouched, so the submitted evidence stays
   valid and identifiable.

Limits, stated in advance:

- Three seeds give only two degrees of freedom for seed variance. Seed-level
  inference is descriptive, not a strong test.
- The primary analysis averages over seeds. Per-seed results are reported as a
  sensitivity table, never as independent graph evidence.
- If joint review finds the seed variance too large to ignore, the fallback is
  plan A on the 10 shifted graphs only, not on all 30. That option is not
  approved and is recorded as OPEN.

## 7. Seed manifest

`seeds/seed_manifest.csv` records the run-level seed design. Schema:
`schemas/seed_manifest.schema.json`.

Required content per row:

- `seed_id`, `replicate_index`, `status` (`historical` / `prospective_new`),
  `master_seed`, `used_on` (population version), `derivation_version`,
  `namespace_list`, `notes`.

Required content of the attached design block (in the protocol, hashed before
the holdout opens):

- master seed 2027;
- the eight namespace names in fixed order;
- the derivation function name and source hash;
- the graph-seed block;
- the fact that N1/N2 reuse the N0 angles of the same `(graph, config, seed)` and
  use the `noisy_simulator` stream.

## 8. Open decisions

| Item | Status |
|---|---|
| Plan B (3 seeds, 1000–1002) | PROPOSED |
| Plan A (6 seeds) | BLOCKED — not approved |
| Plan C (2 seeds) | OPEN — acceptable fallback |
| Extra seeds on G0001–G0100 | OPEN — not recommended |
| 3-seed fallback on shifted graphs only | OPEN |
