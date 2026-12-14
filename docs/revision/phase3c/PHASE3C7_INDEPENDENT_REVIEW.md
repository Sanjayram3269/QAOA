# Phase 3C.7 Independent Review Guide (Neha)

## How to verify writer correctness
- Read src/prospective_writer.py: run_id_for, parent_run_id_for, build_execution_records, validate_execution_records.
- Run: OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m pytest tests/test_prospective_writer.py -q
- Expected: 22 passed.

## Retry identities
- Test: test_retry_consistency_non_contiguous, test_retry_consistency_too_many, test_build_records_retry_slot.
- Evidence: retry_and_lineage_tests.txt (9 passed).

## N0 parent linkage
- N0 rows have empty parent_run_id. N1/N2 parent_run_id points to matching N0 (same graph/config/seed/attempt).
- Evidence: record_validation_report.txt (bad lineage rows: 0).

## Phase 3C.6 adapter compatibility
- Graph IDs G0101..G0130 match prospective_graph_manifest.csv.
- Seeds 1000/1001/1002 match seed_manifest.csv.
- Config IDs from src/configurations.py.
- No forbidden outcome columns.

## Analysis interface compatibility
- Records exclude outcome columns; cost skeleton has planned status.
- Compatible with src/prospective.py validate_attempts / run_pipeline input shape (identity fields align).

## Separate output paths
- Writer refuses data/prospective and data/ml/freeze and other protected roots.
- Default output: outputs/prospective_execution (not under data/).
- Evidence: isolation_and_determinism_tests.txt (5 passed).