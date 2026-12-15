# Phase 3C Incident Closure v2 — Approved Protocol

Date: 2026-12-15  
Status: **IMPLEMENTATION APPROVED; PROSPECTIVE EXECUTION NO-GO; HOLDOUT CLOSED**  
Approval record: `docs/revision/phase3c/JOINT_APPROVAL_RECORD_V2.md`  
Implementation plan: `docs/revision/phase3c/INCIDENT_CLOSURE_V2_IMPLEMENTATION_PLAN.md`

## 1. Purpose

Close the G0101 holdout incident without deleting evidence, without reusing the exposed graph, and without authorizing prospective execution.

## 2. Incident disposition

- The incident test and the earlier separate `tmp0x_shs1o` run are preserved as evidence.
- `G0101` is permanently excluded from confirmatory analysis (IC2-02).
- `G0131` is a new replacement graph in the same stratum: familiar Erdős–Rényi, 10 nodes, p = 0.35 (IC2-04, IC2-05).
- `G0131` replaces `G0101` in the first v2 manifest row. `G0102`–`G0130` remain in the same order and retain their structural fields.

## 3. v2 population and seed rules

- Population label: `phase3c-prospective-30-v2`.
- Manifest: `docs/revision/phase3c/graphs/prospective_graph_manifest_v2.csv`.
- Seed manifest: `docs/revision/phase3c/seeds/seed_manifest_v2.csv` (90 rows).
- G0131 seed search starts at 31000. Every tested seed is recorded in `prospective_graph_manifest_v2_rejections.csv`.
- Rejection rules: disconnected graph; structural hash duplicate against the 100 historical graphs, all 30 v1 prospective graphs (including G0101), or earlier v2 graphs.
- Search fails after 1,000 attempts.
- `dataset_version` remains `nqcomp-2027-v1` (IC2-20).

## 4. Prediction replacement

- `data/ml/freeze/` stays unchanged.
- `data/ml/freeze_v2/` contains M1–M5 feature-only predictions for the v2 population.
- Frozen M1–M5 model artifacts are reused unchanged.
- Only G0101 rows are replaced by G0131 rows. G0102–G0130 prediction rows must equal v1 exactly.
- No retraining, tuning, or QAOA outcome access is allowed (IC2-09 to IC2-12).

## 5. Test correction

- `tests/test_real_evaluation_interface.py` uses a synthetic non-prospective graph ID and a deterministic fake simulator at `src.qaoa._make_simulator`.
- The real evaluation and ledger interfaces are still exercised.
- No test may read the real prospective manifest and run the real simulator.
- Existing pytest temporary directories are preserved. The closure test run uses a fresh explicit base temp directory (IC2-13 to IC2-16).

## 6. Documentation and transcript policy

- Old transcripts and old report values remain in history or a changelog section.
- The actual 148-pass transcript for historical final HEAD `a349f15b5af3a8b8d61763624be6e1d6618a7ef7` is stored as historical evidence.
- A new closure transcript is recorded for the corrected test suite (IC2-16, IC2-17).

## 7. Status limits

- This protocol does not authorize QAOA execution, including for G0131.
- No prospective outcome may be generated or inspected.
- The holdout remains closed.
- The independent witness and signed freeze record remain pending human action (IC2-18).
- Execution requires a separate written GO (IC2-19).
