# Phase 3C.7 — Inspection before implementation

## A. Current architecture and writer flow

- Phase 3C.6 provides `src/prospective.py` (validation, retry resolution,
  aggregation, analysis) and `scripts/analyze_phase3c.py` (12-stage CLI).
- `src/ledger.py` provides `ExecutionLedger`, which records one row per
  simulator execution with run_id, parent_run_id, attempt_order, provenance.
- `src/provenance.py` provides `collect_provenance()`, canonical digests,
  git/source-tree hashing.
- `src/reproducibility.py` provides deterministic seed derivation and
  `REPLICATE_INDEX` (1000->0, 1001->1, 1002->2).
- The prospective analysis pipeline consumes `quality_attempts.csv` and
  `cost_ledger.csv` produced by execution; it never executes QAOA itself.
- There is no dedicated writer that creates prospective execution identity
  and provenance records. Execution records are ad hoc / synthetic.

## B. Existing schemas and provenance contracts

- Graph manifest: 30 graphs G0101-G0130, schema `graph_manifest.schema.json`.
- Seed manifest: 90 rows (30 graphs x 3 seeds), seeds {1000,1001,1002},
  schema `seed_manifest.schema.json`.
- Attempt columns: `ATTEMPT_COLUMNS` in `src/prospective.py`.
- Cost columns: `COST_REQUIRED_COLUMNS` in `src/prospective.py`.
- Ledger columns: `LEDGER_COLUMNS` in `src/ledger.py` (36 columns).
- Provenance schema version 2.0; `collect_provenance()` returns code_commit,
  source_tree_hash, dataset_version, package versions, etc.
- Noise lineage rule: N0 has no parent; N1/N2 parent_run_id must point to the
  matching N0 run (same graph/config/seed/attempt).
- Retry rule: first successful attempt by attempt_order; max 2 attempts.

## C. Missing Phase 3C.7 requirements

1. No writer that emits prospective execution identity records for all 30
   graphs x 12 configs x 3 noises x 3 seeds.
2. No deterministic run-id / attempt-id scheme shared by writer and validator.
3. No explicit provenance attachment per execution record in a writer.
4. No writer-level schema validation, duplicate detection, missing-provenance
   detection, invalid-seed detection, invalid parent-child detection, retry
   consistency checks.
5. No output isolation guard (writer could overwrite historical results or
   write under data/prospective).
6. No deterministic serialization helper for writer outputs.
7. No unit/integration/negative tests for the writer.

## D. Files requiring modification / creation

- Create `src/prospective_writer.py` (writer + validators + serialization).
- Create `scripts/write_prospective_execution.py` (CLI + smoke entry).
- Create `tests/test_prospective_writer.py` (unit, integration, negative).
- Create schema `docs/revision/phase3c/schemas/execution_record.schema.json`.
- Create inspection doc (this file).
- No edits to `src/prospective.py`, `src/ledger.py`, historical results, or
  PR #10. No holdout access.

## E. Test strategy and potential risks

- Unit tests: run-id uniqueness, seed validation, replicate mapping,
  parent-child lineage, retry consistency, provenance presence.
- Integration tests: build records for a small graph subset, write to a temp
  directory, read back, validate, check file hashes deterministic.
- Negative tests: malformed records (bad seed, duplicate run_id, missing
  provenance, wrong parent, non-contiguous attempt_order, >2 attempts,
  output path under protected root).
- Output isolation: assert writer refuses `data/prospective` and refuses to
  overwrite existing files unless forced.
- Risk: accidentally creating `data/prospective` trips the Phase 3C.6
  verifier. Mitigation: default output is `outputs/prospective_execution`.
- Risk: writing quality values would fabricate outcomes. Mitigation: writer
  never writes quality/approximation columns; records are "planned" only.
- Risk: non-deterministic serialization. Mitigation: fixed column order,
  sorted rows, LF line endings, canonical hashes in manifest.
