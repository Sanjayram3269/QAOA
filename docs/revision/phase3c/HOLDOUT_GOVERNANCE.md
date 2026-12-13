# Phase 3C — Prospective Holdout Governance

Status: **PROPOSED**. No prospective outcome exists. This document defines the
rules that must be in force before the first prospective outcome is generated.

---

## 1. Scope

The holdout is the 30 graphs G0101–G0130 defined in
`GRAPH_POPULATION_SPEC.md`, together with every outcome produced from them.

"Outcome" means any executed QAOA result: expected cut, sampled cut,
approximation ratio, parameters, execution counts, shots, runtime, or any
derived table containing them.

The holdout does **not** include the historical graphs G0001–G0100 or the
retrospective derived tables. Those are already inspected and stay
retrospective.

## 2. Freeze list

All items below must be frozen, hashed and recorded in the holdout record
before any prospective outcome is generated:

| # | Item | Source of truth |
|---|---|---|
| 1 | Graph manifest | `graphs/prospective_graph_manifest.csv` + `.sha256` |
| 2 | Seed manifest and seed design | `seeds/seed_manifest.csv` + this protocol |
| 3 | Feature schema and preprocessing | `src/features.py`, `src/ml_selector.py`, frozen list in `GRAPH_POPULATION_SPEC.md` §8 |
| 4 | Trained model artifacts | model files and their hashes |
| 5 | Model predictions or prediction-generation artifacts | prediction files and their hashes |
| 6 | Fixed baselines | baseline definitions in `ML_EVALUATION_PROTOCOL.md` §2 |
| 7 | Analysis code | analysis scripts and their hashes |
| 8 | Statistical test configuration | settings in `ML_EVALUATION_PROTOCOL.md` §6 |
| 9 | Resource accounting contract | `RESOURCE_ACCOUNTING_CONTRACT.md` |
| 10 | Experiment configuration | `experiment_config_hash` from `src/provenance.py` |
| 11 | Source tree and environment provenance | `source_tree_hash`, package versions, Python version |
| 12 | Candidate models and baseline definitions | `ML_EVALUATION_PROTOCOL.md` §2 |
| 13 | Metrics and statistical analysis code | `ML_EVALUATION_PROTOCOL.md` §5–§6 |
| 14 | Execution budget and shot limits | 80 executions per N0 run, 256/512 shots per circuit |
| 15 | Ledger schema and provenance schema versions | `2.0` provenance, committed ledger columns |
| 16 | QAOA implementation and configuration registry | `src/qaoa.py`, `src/configurations.py` |

Freeze means: the hash is recorded and any later change invalidates the run.
A frozen item may not be edited while the holdout is closed. Corrections require
a new protocol version and a new holdout population.

## 3. Storage separation

| Data | Path | Access |
|---|---|---|
| Historical raw results | `data/results/n0_results.csv`, `noisy_results.csv` | read-only for everyone |
| Retrospective derived tables | `data/ml/` | read-only, labelled exploratory |
| Prospective raw results | `data/prospective/raw/` (new, not created) | custodian only until opening |
| Prospective ledger | `data/prospective/ledger/` (new, not created) | custodian only until opening |
| Holdout record | `docs/revision/phase3c/holdout_record/` | public metadata, hashes only |

Prospective files must never be written into `data/results/`. The directory
names above are proposed and must be created only at execution time, with a new
`dataset_version`.

## 4. Access

| Role | Person | Rights before opening | Rights after opening |
|---|---|---|---|
| Data custodian | Sanjay | generate and store outcomes; run the freeze checks; hold the opening authority | publish the opened dataset and the opening record |
| ML analyst | Neha | no access to prospective outcomes; may review the frozen protocol and code | full access after the opening record is signed |
| Reviewer / witness | not assigned (OPEN) | may verify hashes and the opening record | same |

Rules:

- The custodian generates the outcomes and does not inspect them beyond run
  status, row counts and ledger totals needed to confirm that the run worked.
- Reading any outcome value before the opening record is a breach, even by the
  custodian.
- If the run log itself prints a value, the log is part of the holdout and is
  restricted with the data.
- No third party receives the prospective data before the opening record.

A run-status check is allowed because the protocol must know whether the run
completed. It must be limited to `run_status`, `failure_reason`, row counts,
execution counts and total shots. It must not print quality metrics.

## 5. Single authorised opening procedure

1. Confirm the freeze list: every hash in the holdout record matches the files.
2. Confirm the dataset is complete: 30 graphs, all planned cells, no failed run
   left unreported.
3. Fill the opening record (`opening_record.json`) with: date and time in UTC,
   operator, witness, all freeze hashes, the code commit and `source_tree_hash`,
   the hash of the prospective raw files and ledger, and a statement that the
   freeze list was unchanged.
4. Compute and publish the dataset hash before any analysis.
5. Open the data once. The first analysis run that reads an outcome value is the
   opening event.
6. Publish the opening record with the results.

Exactly one opening is allowed. Re-running the same frozen analysis is allowed
and must use the same data hash. Re-running with changed code is a protocol
change and must be reported as such.

### Signed opening record

The opening record (`opening_record.json`) must be signed by the data custodian
and the independent witness before any outcome value is read. It contains: date
and time in UTC, operator, witness, all freeze hashes, the code commit and
`source_tree_hash`, the hash of the prospective raw files and ledger, and a
statement that the freeze list was unchanged.

### Hash verification before and after opening

All freeze hashes must be verified before opening and again immediately after
the first analysis run. Any mismatch voids the opening.

### Breach and compromise procedure

Any exposure of a prospective outcome value before opening, or any broken freeze,
is a compromise. Stop, record the event, disclose it, void the affected graphs,
and replace them under a new manifest version and holdout record. Partial
compromise is treated as compromise of every graph whose outcome was exposed.

## 6. After opening

Not allowed:

- tuning any model, threshold, feature set or budget definition;
- changing the primary metric, the case definition or the statistics;
- dropping a graph, a seed or a case because it looks bad;
- changing the seed plan;
- presenting a post-opening variant as the pre-registered analysis.

Allowed:

- reporting a pre-declared sensitivity analysis, labelled as such;
- fixing a genuine software bug, with the bug, the diff and the effect on the
  results reported in full;
- reporting a negative or inconclusive result.

Every deviation goes into the results document, not into a private note.

## 7. Compromise procedure

The holdout is compromised if any prospective outcome value reaches a person
outside the custodian role before opening, or if the freeze is broken.

Response:

1. Stop. Do not continue the run and do not analyse.
2. Record the event: what was exposed, to whom, when, and which files.
3. Disclose it in the paper and in the repository, in plain terms.
4. Void the affected graphs. A graph whose outcome was seen before opening can
   never be confirmatory evidence.
5. Replace the voided graphs with a new block generated under the same frozen
   generator settings and a new seed block (for example 31000+), recorded in a
   new manifest version and a new holdout record.
6. Mark the compromised block as exploratory in any use.

Partial compromise is treated as a compromise of every graph whose outcome was
exposed. Unaffected graphs may stay in the holdout only if the exposure is
clearly bounded and recorded before opening.

## 7.1 Retry and missing-cell policy (frozen)

The attempt, retry and missing-cell policy is defined in
`ML_EVALUATION_PROTOCOL.md` section 6.1 and `RESOURCE_ACCOUNTING_CONTRACT.md`
section 3.1. Summary:

- At most one retry per technical failure, same graph/config/seed/noise/RNG.
- First successful attempt by `attempt_order` is primary; no best-quality retry.
- A graph is complete only if all 12 configs x 3 seeds x N0/N1/N2 cells succeed.
- Incomplete graphs are excluded from all four primary comparisons; report IDs
  and reasons; no imputation; no replacement.
- Fewer than 24 complete graphs makes the primary analysis descriptive only.

## 8. What Phase 3C does not do

- It does not create `data/prospective/`.
- It does not generate outcomes, not even one graph.
- It does not inspect any prospective value.
- It does not sign off the freeze.

The holdout record directory exists only as a documented target. Creating the
first outcome is Phase 4 work and needs the sign-off in
`PHASE3C_JOINT_PROTOCOL.md`.
