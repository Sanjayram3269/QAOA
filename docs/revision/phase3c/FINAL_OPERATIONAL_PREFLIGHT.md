# Final Operational Pre-Flight Audit (Phase 3C)

Date: 2026-12-14
Branch: feature/phase3c7-prospective-execution-writer
HEAD: 62fbd4ce0b8ad8da1b7978283e0f766868b4b067
Mode: audit only. No experiments. No holdout access. No code changes.

Classification key:
- VERIFIED: checked and confirmed.
- ALREADY IMPLEMENTED: exists in repo.
- NEEDS HUMAN APPROVAL: governance decision required.
- TECHNICAL GAP: missing or incomplete; reported, not fixed.

## 1. Execution freeze

- Branch and HEAD: VERIFIED (feature/phase3c7-prospective-execution-writer, 62fbd4ce).
- 12 canonical configurations (C01-C12): VERIFIED in src/configurations.py and prospective writer (CONFIG_IDS).
- Graph families: VERIFIED (erdos_renyi 15, random_regular 15; 30 total G0101-G0130).
- Node counts: VERIFIED (10,12,15,18,20).
- Instance counts: VERIFIED (20 familiar, 10 shifted).
- Seed assignments: VERIFIED (1000/1001/1002; 90 seed-manifest rows).
- Deterministic generation: VERIFIED (graph_seed 30000+, generator networkx-3.6.1, hash scheme nqcomp2027-maxcut-graph-v1).
- Noise conditions N0/N1/N2: VERIFIED (writer NOISE_CONDITIONS; N0 empty parent, N1/N2 parent = matching N0).
- Source/config hashes: VERIFIED (experiment_config_hash 08324b9159ef...; source_tree_hash 97dd0df75821...).
- Execution manifest already exists: TECHNICAL GAP (none exists yet; writer creates it at run time: execution_manifest.json).
- Working tree clean: TECHNICAL GAP (untracked docs/tests present; working_tree_clean=false in provenance). Commit or stash before execution for clean provenance.

## 2. Backup and recovery

- Existing backup procedures: ALREADY IMPLEMENTED (run_experiment.py saves after every graph; merge_results dedup; --graph-ids recovery).
- Backup integrity verification: TECHNICAL GAP (no automated backup verification script; manual CSV read/check).
- Recovery procedure: ALREADY IMPLEMENTED (--graph-ids for explicit recovery; skip completed rows).
- Experiment output isolation: ALREADY IMPLEMENTED (writer _is_protected rejects protected roots; default outputs/prospective_execution).
- Protected historical/holdout paths cannot be overwritten: ALREADY IMPLEMENTED (PROTECTED_PATH_SEGMENTS and PROTECTED_ROOTS; Phase 3C.6 verifier requires data/prospective absent).

## 3. Resource planning

- Total workload: 30 graphs x 12 configs x 3 noises x 3 seeds = 3240 execution records; N0 optimizer runs 1080 (with up to 80 circuit evals each); N1/N2 evaluations 2160.
- CPU: single-thread recommended (OMP_NUM_THREADS=1, MKL_NUM_THREADS=1) for reproducibility.
- Memory: statevector for 20 qubits ~16 MB per simulation; well within typical RAM.
- Storage: small (CSV records + ledger); < 100 MB.
- Runtime bottleneck: N0 optimizer (COBYLA/SPSA) with up to 80 circuit evaluations per run; estimated 2-4 hours on CPU. Mitigation: run in background, persist after each graph.
- Safe execution settings: ALREADY IMPLEMENTED (thread env vars in docs; no methodology change).

## 4. Checkpoint and resume

- Checkpointing mechanism: ALREADY IMPLEMENTED (historical run_experiment.py saves after every graph).
- Prospective execution runner checkpointing: TECHNICAL GAP (prospective_writer only writes planned identity records; no prospective QAOA execution runner exists yet).
- Interruption handling: ALREADY IMPLEMENTED (historical runner skips completed rows).
- Duplicate prevention: ALREADY IMPLEMENTED (detect_duplicate_runs; run_id uniqueness validation).
- Deterministic run identities: ALREADY IMPLEMENTED (run_id_for scheme PEX-...-A{attempt}).
- Partial-run resume: ALREADY IMPLEMENTED (historical runner); TECHNICAL GAP for prospective path (no runner).
- Resume safety gap reported, not fixed.

## 5. Result validation

Existing validation scripts/functions:
- src/prospective_writer.py: validate_execution_records, validate_seeds, validate_graphs, detect_duplicate_runs, validate_provenance_records, validate_noise_lineage, validate_retry_consistency.
- src/prospective.py: validate_attempts, resolve_attempts, aggregate_quality, validate_cost_ledger, run_pipeline.
- scripts/analyze_phase3c.py: end-to-end pipeline.

Checks defined:
- Completeness: graph_completeness, COMPLETE_CASE_THRESHOLD (>=24).
- Duplicate run IDs: detect_duplicate_runs.
- Missing evaluations: missing_attempts/missing_aggregate.
- Failed attempts: run_status in {success, failed}; derived_success check.
- Invalid numerical values: numeric coercion checks in validate_attempts and validate_cost_ledger.
- Provenance: validate_provenance_records (dataset_version, code_commit, source_tree_hash non-empty, no "unknown").
- Graph/config coverage: validate_graphs, expected_graphs, CONFIG_IDS.

Missing essential validation:
- TECHNICAL GAP: no automated post-execution holdout-access audit.
- TECHNICAL GAP: no automated backup integrity verification.
- TECHNICAL GAP: no prospective execution runner to validate end-to-end.

## 6. Execution procedure (runbook)

1. Pre-execution authorization check (NEEDS HUMAN APPROVAL):
   - Confirm formal GO from Neha.
   - Confirm P3C-D24 witness consent and signed opening record (if holdout opening required).
   - Confirm all 21 PROPOSED decisions resolved or explicitly deferred.
2. Freeze verification (VERIFIED):
   - git rev-parse HEAD == 62fbd4ce...; branch matches.
   - Re-run full pytest; confirm 121 passed.
3. Approved execution command (NOT executed here):
   OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python scripts/write_prospective_execution.py --output outputs/prospective_execution
   (Writes planned identity records only; no QAOA outcomes.)
4. Expected output files:
   - outputs/prospective_execution/execution_records.csv (3240 rows)
   - outputs/prospective_execution/cost_ledger_skeleton.csv
   - outputs/prospective_execution/provenance_report.json
   - outputs/prospective_execution/execution_manifest.json
5. Logging and progress monitoring:
   - CLI prints record count and paths. Run in background; capture stdout to log file.
6. Checkpoint handling:
   - Writer writes atomically per invocation; re-running overwrites only if --force. Avoid overwriting completed outputs.
7. Post-execution validation:
   - Run validate_execution_records on output CSV.
   - Re-run full pytest.
   - Verify protected paths untouched.
8. Backup and freeze of completed results:
   - Copy outputs to backup location; compute SHA-256; record in checksum manifest.
   - Do not modify historical results or PR #10.

## Genuine remaining blockers
- NEEDS HUMAN APPROVAL: formal GO from Neha.
- NEEDS HUMAN APPROVAL: P3C-D24 witness assignment and consent.
- NEEDS HUMAN APPROVAL: resolution of 21 PROPOSED decisions.
- TECHNICAL GAP: prospective QAOA execution runner not yet implemented (writer produces planned records only).
- TECHNICAL GAP: working tree has untracked files (affects working_tree_clean provenance flag).
- TECHNICAL GAP: no automated backup integrity verification or holdout-access audit.

No experiments executed. No holdout accessed. No code changed.
