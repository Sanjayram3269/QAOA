# Execution Preparation Report (Phase 3C)

Date: 2026-12-14
Branch: feature/phase3c8-cell-specific-retry
HEAD: a349f15b5af3a8b8d61763624be6e1d6618a7ef7
Mode: verification only. No experiments executed. No holdout accessed.

## Verification performed
- Full pytest suite (all tests).
- Integration tests: writer -> Phase 3C.6 adapter -> analysis interface.
- Regression tests: prospective writer + pipeline.
- Branch, HEAD, working-tree, diff integrity.
- Config registry, graph manifest, seed manifest, noise conditions, seeds, retry semantics, provenance.
- Output isolation / protected-path rejection.
- Historical results, baseline tag, PR #10, case_decisions.csv status.

## Exact commands executed
- OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m pytest -q
- OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m pytest tests/test_phase3c_adapter_integration.py -q
- OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m pytest tests/test_prospective_writer.py tests/test_phase3c_pipeline.py -q
- git branch --show-current ; git rev-parse HEAD ; git status --short
- git diff --stat HEAD
- python config/manifest/seed/provenance verification snippets
- git rev-parse baseline/nqcomp-2027-submitted ; git ls-files | grep case_decisions

## Test results
- Full suite: 148 passed, 10 warnings, 0 failures (328.02s).
- Integration: 9 passed.
- Writer + pipeline regression: 41 passed.

## Commit and branch information
- Branch: feature/phase3c8-cell-specific-retry
- HEAD: a349f15b5af3a8b8d61763624be6e1d6618a7ef7
- Base (merge-base with revision/nqcomp-2027): 63875eb2b05603d90436011c4618f8e659486ba6
- Working tree: no tracked-file changes (only untracked new docs/tests).
- Baseline tag: baseline/nqcomp-2027-submitted -> 85dff43d4a5a093accbfae537d2cec4da1018c65 (unchanged).

## Configuration and provenance validation
- Configs: 12 (C01..C12) in src/configurations.py and writer.
- Graphs: 30 (G0101..G0130) in prospective_graph_manifest.csv.
- Seeds: 1000/1001/1002, 90 seed-manifest rows (30 graphs x 3).
- Noise: N0, N1, N2; N0 parent empty; N1/N2 parent = matching N0.
- Retry: MAX_ATTEMPTS=2; attempt_order contiguous 1..n; first success by attempt_order.
- Provenance: dataset_version=nqcomp-2027-v1; code_commit and source_tree_hash non-empty.

## Output isolation
- Writer rejects data/prospective, data/ml/freeze, data/raw, data/results, results.
- Default output: outputs/prospective_execution (not under data/).
- Phase 3C.6 verifier requires data/prospective absent: satisfied.

## Historical / PR #10 status
- 44c26ad baseline untouched.
- PR #10 not modified (P3C-D27 BLOCKED).
- case_decisions.csv not tracked.
- revision/nqcomp-2027 HEAD unchanged (63875eb).

## Remaining technical blockers
- None technical. All tests pass.

## Checks requiring human approval (governance)
- P3C-D24 witness assignment and consent (OPEN).
- 21 PROPOSED decisions awaiting joint sign-off.
- Prospective execution authorization (separate).
- Holdout opening authorization (separate).
- D31 retry-policy wording (OPEN/PENDING).

## Proposed execution command (NOT executed)
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python scripts/write_prospective_execution.py --output outputs/prospective_execution

## Expected output directory structure
outputs/prospective_execution/
  execution_records.csv          (3240 rows: 30 graphs x 12 configs x 3 noises x 3 seeds x 1 attempt)
  cost_ledger_skeleton.csv       (3240 rows, measured fields zero)
  provenance_report.json
  execution_manifest.json

## Explicit confirmation
No prospective QAOA experiment was executed. No holdout data was accessed.
No historical result or PR #10 change occurred. Technical verification only;
no scientific or governance approval is claimed.

## Phase 3C Final Technical Closure (2026-12-14)

- Base commit: 2200fe2cb970ad2a1e5a3fb1c085a2490d9c9739
- Final commit: a349f15b5af3a8b8d61763624be6e1d6618a7ef7
- Branch: feature/phase3c8-cell-specific-retry
- Four blockers resolved in code and tests.

## Incident Closure v2 correction record (2026-12-15)

This section corrects stale transcript and report references without erasing
the old values (IC2-16, IC2-17).

Old values preserved:
- Repository `docs/revision/phase3c/FULL_PYTEST_TRANSCRIPT.txt` reports
  `121 passed, 10 warnings in 152.55s`. Raw SHA-256:
  `dcba5bfacb3ca4266c3c3a86cb521750ba6fcacae3424e01d58d68cd53ee0523`.
  The file is preserved unchanged.
- The earlier report text said `148 passed, 10 warnings, 0 failures (328.02s)`.
  The actual 148-pass transcript for historical final HEAD `a349f15` reports
  `148 passed, 10 warnings in 283.81s` (0:04:43). Raw SHA-256:
  `1775501cdddae398d48420f15f68a27b7e789252e150447b762883811ec721a7`.
  It is now stored in the repository as
  `docs/revision/phase3c/transcripts/HISTORICAL_FINAL_HEAD_a349f15_FULL_PYTEST_TRANSCRIPT.txt`.
  The 328.02s value is not supported by the available transcript.
- The committed tree at `a349f15` contains report references to `2cda5c0`;
  the working-tree updates reference `a349f15`. The forensic audit records this
  discrepancy. Both values are kept in history.

Closure v2 result:
- New full-suite transcript for the corrected test tree:
  `docs/revision/phase3c/transcripts/INCIDENT_CLOSURE_V2_FULL_PYTEST_TRANSCRIPT.txt`.
- Result: `154 passed, 10 warnings in 148.43s`.
- Raw SHA-256: `dfb7c0a49da66836eeb1e4c13b6ed2a3905df3b971d2740b46da04f1e7d89a72`.
- The full suite ran with a fresh explicit pytest base temp directory so the
  existing incident pytest temporary directories were not touched.
- Final v2 commit hash is recorded in the external release metadata file
  generated after the commit.
- No QAOA execution, holdout access, retraining, tuning, historical result
  change, or PR #10 change occurred. Status remains NO-GO.
