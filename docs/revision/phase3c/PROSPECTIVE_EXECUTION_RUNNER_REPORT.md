# Prospective Execution Runner Report

Date: 2026-12-14
Branch: feature/phase3c8-cell-specific-retry
HEAD: a349f15b5af3a8b8d61763624be6e1d6618a7ef7

## Architecture and data flow
- Runner module: src/prospective_runner.py
- CLI: scripts/run_prospective_execution.py
- Dry-run: uses src/prospective_writer.py to write planned identity records only.
- Authorized path: uses src/evaluation.py evaluate_graph and evaluate_noisy_graph (existing QAOA engine), converts raw results to prospective attempt schema via raw_to_attempts, validates with src/prospective.validate_attempts, writes attempts.csv, manifest, and identity records.
- N0 runs the optimizer; N1/N2 reuse N0 parameters (no optimizer).
- Checkpoint/resume: skips graphs whose cells are already present in attempts.csv.
- Authorization gate: require_authorization checks env var and non-empty authorization file.
- Output isolation: is_protected_path + ensure_output_isolation (writer).

## Files created/modified
Created:
- src/prospective_runner.py
- scripts/run_prospective_execution.py
- tests/test_prospective_runner.py
- docs/revision/phase3c/PROSPECTIVE_EXECUTION_RUNNER_REPORT.md
Modified:
- none to existing implementation.

## Test results
- tests/test_prospective_runner.py: 11 passed.
- tests/test_prospective_writer.py: 22 passed.
- tests/test_phase3c_adapter_integration.py: 9 passed.
- tests/test_phase3c_pipeline.py: 19 passed.
- Combined: 61 passed.

## Dry-run evidence
- Dry-run writes execution_records.csv, cost_ledger_skeleton.csv, provenance_report.json, execution_manifest.json.
- Dry-run does not create attempts.csv or run QAOA.
- Dry-run manifest has dry_run=true and governance_authorization=null.

## Manifest example (fields)
manifest_schema_version, generated_utc, dry_run, git_commit, source_tree_hash, dataset_version, config_registry, config_hash, graph_manifest_path, graph_manifest_sha256, graph_spec_hash, graph_count, seed_manifest_path, seed_manifest_sha256, seeds, noise_conditions, optimizer_settings, shot_settings, dependencies, backend, execution_scope, output_location, governance_authorization, retry_policy_status (PENDING_D31).

## Safety and isolation evidence
- Protected paths (data/prospective, data/ml/freeze, data/raw, data/results, results) rejected.
- Backup roundtrip verified via backup_file + verify_backup.
- Authorization required for non-dry-run; missing env or file raises AuthorizationError.
- Retry selection remains pending D31; runner uses attempt_order=1 only.

## Provenance cleanup (recommended Git treatment)
Untracked files are governance docs and one test file. None are required for execution runtime. Recommended: stage tests/test_phase3c_adapter_integration.py and new test file with code; keep governance docs untracked or commit in a separate docs commit. Do not delete. case_decisions.csv remains private/untracked.

## Remaining human approvals
- Formal GO from Neha.
- P3C-D24 witness assignment and consent.
- Resolution of 21 PROPOSED decisions.
- D31 retry-selection policy approval.

## Exact command after authorization
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python scripts/run_prospective_execution.py --execute --authorization-ref <path-to-signed-authorization> --output outputs/prospective_execution

Dry-run (no authorization needed):
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python scripts/run_prospective_execution.py --dry-run --output outputs/prospective_execution

No experiments executed. No holdout accessed. No code changed to methodology.

## Phase 3C Final Technical Closure (2026-12-14)

- Base commit: a349f15b5af3a8b8d61763624be6e1d6618a7ef7
- Final commit: a349f15b5af3a8b8d61763624be6e1d6618a7ef7
- Branch: feature/phase3c8-cell-specific-retry
- D31 retry semantics implemented: at most one retry on technical failure, first
  successful attempt by attempt_order, distinct run IDs, resume after failed
  first attempt, missing-cell handling.
- Execution ledger persisted to execution_ledger.csv with measured counts.
- Graph integrity verification before every engine invocation.
- Persistence failures now raise explicit errors.

## Incident Closure v2 test correction (2026-12-15)

- Branch: `feature/phase3c9-incident-closure-v2`
- Base commit: `a349f15b5af3a8b8d61763624be6e1d6618a7ef7`
- Final v2 commit hash: recorded in the external release metadata file after commit.
- `tests/test_real_evaluation_interface.py` was replaced with a synthetic
  non-prospective fixture (`SYN0001` in `tmp_path`) and a deterministic fake
  simulator at `src.qaoa._make_simulator`.
- The three tests still exercise the real `evaluate_graph`,
  `evaluate_noisy_graph`, circuit, ledger and runner interfaces.
- The test file no longer reads the real prospective graph or seed manifest.
- Manifest-dependent tests were migrated to synthetic fixtures or to the
  approved v2 manifests where a fixture is needed for verification.
- No QAOA execution occurred on G0131 or any prospective graph. The simulator
  double only received the synthetic `SYN0001` graph in tests.
- The old committed version of the unsafe test remains recoverable at
  `a349f15` in Git history and in the forensic audit.
- Status remains NO-GO. No prospective outcome exists.
