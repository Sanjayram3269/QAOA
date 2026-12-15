# Phase 3C Incident Closure v2 — Implementation Plan

Date: 2026-12-15  
Status: **PLAN ONLY — NO-GO. Holdout closed. No prospective outcomes authorized.**  
Scope: Implementation plan for the incident-closure protocol proposed by Neha.  
This document does not approve the protocol, generate graphs, regenerate predictions, run tests, execute QAOA, or alter any freeze artifact.

## 0. Repository inspection snapshot

Read-only inspection was done in `C:\Users\SANJAYRAM\QAOA-revision-2027`.

- Branch: `feature/phase3c8-cell-specific-retry`
- HEAD: `a349f15b5af3a8b8d61763624be6e1d6618a7ef7`
- Working tree has four modified report files and one untracked forensic audit report. They were not changed by this inspection.
- Current prospective graph manifest: `docs/revision/phase3c/graphs/prospective_graph_manifest.csv`
  - 30 rows: `G0101`–`G0130`.
  - 20 familiar graphs and 10 shifted graphs.
  - `G0101` is the first familiar Erdős–Rényi graph, 10 nodes, p = 0.35, graph seed 30000.
  - Manifest SHA-256: `95e29cddaff28f52b509f869244190aff300015609843851fa0625a3028aac79`.
- Current seed manifest: `docs/revision/phase3c/seeds/seed_manifest.csv`
  - 90 rows: 30 graphs × seeds 1000, 1001, 1002.
  - SHA-256: `18117171a3e74f31a3a319010bcfea894b3a2ee42e8e28daa4d4999c4f93c68b`.
- Current frozen prediction files under `data/ml/freeze/predictions/`:
  - `M1_selections.csv`–`M5_selections.csv`: 180 rows each (30 graphs × 3 noises × 2 budgets).
  - `M3_predictions.csv`–`M5_predictions.csv`: 1,080 rows each (30 graphs × 12 configs × 3 noises).
- Current frozen models under `data/ml/freeze/models/`: M1–M5 artifacts and `M2_rule_prospective_choices.csv`.
- Current schemas restrict `graph_id` to `G0101`–`G0130` and `population_version` to `phase3c-prospective-30-v1`. A v2 schema is required.
- Unsafe test identified: `tests/test_real_evaluation_interface.py::test_real_evaluation_interface_no_allowed_seeds`.
  - It reads the real prospective manifest (`head(1)`, which is `G0101`).
  - It calls the real `src.evaluation.evaluate_graph` and `evaluate_noisy_graph` functions.
  - It does not mock the QAOA simulator.
  - The same file has two other tests that also use the real manifest row, although they monkeypatch the evaluation functions. The replacement fixture should cover all three tests.
- Other tests that read the prospective manifest either use mocked engines or synthetic data. They still depend on `G0101` in assertions or fixture shape and must be reviewed before the next full-suite run.
- Existing freeze records that list v1 hashes:
  - `docs/revision/phase3c/ARTIFACT_MANIFEST.json`
  - `docs/revision/phase3c/CHECKSUMS.sha256`
  - `docs/revision/phase3c/holdout_record/FREEZE_MANIFEST.md`
  - `data/ml/freeze/freeze_metadata.json`

## 1. File-by-file implementation plan

Nothing in this section is performed until the required joint approval is recorded. Paths marked **NEW** do not exist now. Paths marked **KEEP** must stay unchanged.

### 1.1 Task 1 — Preserve incident evidence

| Path | Action | Purpose |
|---|---|---|
| `C:\Users\SANJAYRAM\AppData\Local\Temp\pytest-of-SANJAYRAM\pytest-105\test_real_evaluation_interface0\` | **KEEP** in place | First incident test output. Do not delete, move, rewrite, or copy quality CSVs into the repository. |
| `C:\Users\SANJAYRAM\AppData\Local\Temp\pytest-of-SANJAYRAM\pytest-107\test_real_evaluation_interface0\` | **KEEP** in place | Second incident test output. Same rule. |
| `C:\Users\SANJAYRAM\AppData\Local\Temp\tmp0x_shs1o\` | **KEEP** in place | Separate earlier 108-attempt run on G0101. Preserve separately. |
| `docs/revision/phase3c/graphs/prospective_graph_manifest.csv` | **KEEP** | Original v1 manifest. |
| `docs/revision/phase3c/graphs/prospective_graph_manifest.sha256` | **KEEP** | Original v1 manifest hash. |
| `docs/revision/phase3c/seeds/seed_manifest.csv` | **KEEP** | Original v1 seed manifest. |
| `docs/revision/phase3c/FULL_PYTEST_TRANSCRIPT.txt` | **KEEP** | Stale 121-pass transcript. Preserve as evidence. |
| `docs/revision/phase3c/HOLDOUT_INCIDENT_FORENSIC_AUDIT.md` | **KEEP** | Existing forensic audit. It must not be rewritten by this work. |
| `docs/revision/phase3c/incident_closure/evidence_preservation_record.json` (**NEW**) | Create only after approval | Machine-readable list of evidence paths, sizes, hashes, and preservation status. Metadata and hashes only. No quality values. |
| `docs/revision/phase3c/incident_closure/G0101_EXCLUSION_RECORD.md` (**NEW**) | Create only after approval | Permanent exclusion statement for G0101 and reference to the incident evidence. |
| `docs/revision/phase3c/incident_closure/G0101_EXCLUSION_RECORD.json` (**NEW**) | Create only after approval | Machine-readable exclusion record for analysis checks. |

Preservation rules:

1. Record the evidence hashes before any other closure work.
2. Do not copy the temporary quality-result CSVs into Git, a ZIP, or a report.
3. Do not open or summarize quality values during preservation checks.
4. Keep the two incident runs and the earlier 108-attempt run as separate records.
5. Keep G0101 excluded from all confirmatory analyses. G0131 is a replacement graph, not a rename of G0101.

### 1.2 Task 2 — Manifest v2

New files:

| Path | Action | Purpose |
|---|---|---|
| `docs/revision/phase3c/tools/generate_graph_manifest_v2.py` (**NEW**) | Create after approval | Generate the candidate replacement graph for G0131. Read historical and v1 manifests only. Never write to v1 paths. |
| `docs/revision/phase3c/graphs/prospective_graph_manifest_v2_rejections.csv` (**NEW**) | Generate after approval | Record every tested seed for G0131 and its acceptance or rejection reason. |
| `docs/revision/phase3c/graphs/prospective_graph_manifest_v2.csv` (**NEW**) | Generate after approval; finalize only after approval | 30-row manifest with G0131 in place of G0101. |
| `docs/revision/phase3c/graphs/prospective_graph_manifest_v2.sha256` (**NEW**) | Generate after manifest is final | Canonical SHA-256 of the v2 manifest. |
| `docs/revision/phase3c/seeds/seed_manifest_v2.csv` (**NEW**) | Generate after approval | 90-row seed manifest for the 30 v2 graphs. Replace G0101 rows with G0131 rows. |
| `docs/revision/phase3c/seeds/seed_manifest_v2.sha256` (**NEW**) | Generate after manifest is final | Canonical SHA-256 of the v2 seed manifest. |
| `docs/revision/phase3c/schemas/graph_manifest_v2.schema.json` (**NEW**) | Create after approval | Schema for v2. Allow the v2 ID set and v2 population version. |
| `docs/revision/phase3c/schemas/seed_manifest_v2.schema.json` (**NEW**) | Create after approval | Schema for v2 seed manifest. Allow G0131 and the v2 population version. |
| `docs/revision/phase3c/tools/verify_manifest_v2.py` (**NEW**) | Create after approval | Verify connectivity, duplicates, edge list, hash, seed rule, counts, and exclusion of G0101. |
| `docs/revision/phase3c/INCIDENT_CLOSURE_PROTOCOL_V2.md` (**NEW**) | Create after approval | Record the approved protocol version and decision references. |

Proposed v2 content:

- Retained graphs: G0102–G0130 unchanged.
- Replacement graph: G0131, in the first manifest row where G0101 was.
- Stratum for G0131: familiar Erdős–Rényi, 10 nodes, p = 0.35.
- Generation seed rule for G0131:
  1. Start at seed 31000.
  2. Generate the graph with the frozen generator and settings.
  3. Reject and record the seed if the graph is disconnected.
  4. Reject and record the seed if its structural hash matches any historical graph in `data/graphs/master_graph_manifest.csv`.
  5. Reject and record the seed if its structural hash matches any graph in the v1 prospective manifest, including G0101, or any earlier accepted graph in v2.
  6. Accept the first admissible seed. Stop and fail loudly after 1,000 attempts.
- Rejection record columns: `graph_id`, `attempt_index`, `graph_seed`, `family`, `num_nodes`, `probability`, `is_connected`, `graph_hash`, `duplicate_of_graph_id`, `decision`, `rejection_reason`.
- Required v2 manifest fields for G0131: full 21-column v1 schema, exact sorted edge list, exact generation settings, graph seed, generator version, hash scheme, graph hash, degree statistics, density, population version, and status.
- Proposed `population_version`: `phase3c-prospective-30-v2`.
- Proposed `manifest_status`: `PROPOSED` while under review; `APPROVED` only after the signed joint approval record exists. If the status changes, recompute and record the final manifest SHA-256 after approval.
- G0101 must not appear in the v2 manifest. The v2 verifier must reject any manifest that contains G0101.
- G0131 must not duplicate any historical graph or any v1/v2 prospective graph. The comparison must use the hash scheme `nqcomp2027-maxcut-graph-v1`.

Seed manifest v2 proposal:

- 90 rows: G0131 and G0102–G0130, seeds 1000, 1001, 1002.
- Replicate mapping stays 1000 → 0, 1001 → 1, 1002 → 2.
- Replace the G0101 rows with three G0131 rows.
- Update G0131 `graph_hash` to the v2 graph hash.
- Set G0131 `graph_seed_block` to `31000-<accepted_seed>` so the search range is visible. Keep retained graph seed block information unchanged where applicable.
- Keep `population_version` consistent with the v2 manifest.
- Keep status `planned`.

### 1.3 Task 3 — Prediction replacement

Do not modify `data/ml/freeze/`. Create a parallel v2 freeze area so the original freeze artifacts and hashes stay intact.

New files:

| Path | Action | Purpose |
|---|---|---|
| `scripts/generate_manifest_v2_predictions.py` (**NEW**) | Create after protocol approval | Load frozen M1–M5 artifacts, compute features for G0131 from the v2 edge list, and build replacement prediction files. No model fitting or tuning. |
| `data/ml/freeze_v2/prospective_enhanced_features.csv` (**NEW**) | Generate after approval | 30 feature rows: G0131 replaces G0101. |
| `data/ml/freeze_v2/predictions/M1_selections.csv` (**NEW**) | Generate after approval | 180 rows. G0101 rows replaced by G0131 rows. |
| `data/ml/freeze_v2/predictions/M2_selections.csv` (**NEW**) | Generate after approval | 180 rows. Recompute the frozen family/size rule for G0131. |
| `data/ml/freeze_v2/predictions/M3_selections.csv` (**NEW**) | Generate after approval | 180 rows. Recompute the frozen 5-neighbour rule for G0131. |
| `data/ml/freeze_v2/predictions/M4_selections.csv` (**NEW**) | Generate after approval | 180 rows. Recompute frozen Extra Trees predictions for G0131. |
| `data/ml/freeze_v2/predictions/M5_selections.csv` (**NEW**) | Generate after approval | 180 rows. Recompute frozen pairwise ranker predictions for G0131. |
| `data/ml/freeze_v2/predictions/M3_predictions.csv` (**NEW**) | Generate after approval | 1,080 rows: 36 G0131 rows replace 36 G0101 rows. |
| `data/ml/freeze_v2/predictions/M4_predictions.csv` (**NEW**) | Generate after approval | 1,080 rows: 36 G0131 rows replace 36 G0101 rows. |
| `data/ml/freeze_v2/predictions/M5_predictions.csv` (**NEW**) | Generate after approval | 1,080 rows: 36 G0131 rows replace 36 G0101 rows. |
| `data/ml/freeze_v2/models/M2_rule_prospective_choices.csv` (**NEW**) | Generate after approval | Copy of the M2 v2 prospective choices (180 rows) for parity with the v1 freeze layout. |
| `data/ml/freeze_v2/freeze_metadata.json` (**NEW**) | Generate after approval | Record unchanged v1 model hashes, v2 input hashes, prediction hashes, and provenance. |
| `data/ml/freeze_v2/prediction_verification_report.json` (**NEW**) | Generate after approval | Coverage, schema, row-count, determinism, and immutability checks. |
| `scripts/verify_manifest_v2_predictions.py` (**NEW**) | Create after approval | Independent verifier for the v2 prediction replacement. |

Prediction rules:

1. Load the v1 models and choices read-only. Check their hashes against the preserved v1 `ARTIFACT_MANIFEST.json`.
2. Do not refit, retune, or select any model.
3. Do not read any QAOA outcome for G0131 or any prospective graph.
4. Compute G0131 features from the v2 manifest edge list, using the existing edge-list feature path. Assert the recomputed structural hash matches the manifest hash.
5. For M1, copy the fixed per-`(noise, budget)` choice to G0131.
6. For M2, apply the same historical-only family/size rule used for the frozen rule. G0131 uses the familiar ER, 10-node cell. Use M1 fallback only under the existing rule.
7. For M3, use the frozen scaler and training graph features from the M3 artifact. Use the frozen 5-neighbour and deterministic tie-break rule.
8. For M4 and M5, use the frozen model artifacts and their frozen feature/preprocessing specifications to score the 36 G0131 candidate rows.
9. Build v2 selection files by replacing only the G0101 rows with G0131 rows. Keep all G0102–G0130 rows equal to v1.
10. Build v2 prediction files by replacing only the 36 G0101 rows with the 36 G0131 rows. Keep all G0102–G0130 rows equal to v1.
11. Verify 30 unique graph IDs: G0131 plus G0102–G0130. Verify G0101 is absent. Verify 180 rows per selection file, 1,080 rows per prediction file, 36 candidate rows per graph for M3–M5, 6 decisions per graph for every method, no duplicate keys, no NaN predictions, and valid configurations/budgets/noise conditions.
12. Verify that M3–M5 selections agree with the argmax of their prediction files under the budget filter.
13. Verify that no forbidden outcome column appears in any v2 prediction file.

Required hashes and freeze dependencies for Task 3:

- V1 model hashes: `M1_fixed.pkl`, `M1_fixed_choices.csv`, `M2_rule.pkl`, `M2_rule_choices.csv`, `M3_nearest_neighbor.pkl`, `M4_extra_trees.pkl`, `M5_pairwise_logistic.pkl`.
- Historical training data hash: `data/ml/splits/ml_performance_common.csv`.
- Feature and model source hashes: `src/features.py`, `src/ml_selector.py`, `src/ml_selector.py`, `src/revision_ml.py`, `src/revision_ranker.py`, `src/configurations.py`.
- V2 graph manifest hash, v2 rejection record hash, v2 seed manifest hash.
- V2 enhanced feature file hash and every v2 prediction/selection file hash.
- Prediction-generation script hash and verifier script hash.
- V2 freeze metadata hash and v2 artifact manifest hash.
- V1 freeze manifest, v1 artifact manifest, and v1 checksum manifest hashes as preserved inputs.

### 1.4 Task 4 — Unsafe test replacement

Only after evidence preservation and written authorization:

| Path | Action | Purpose |
|---|---|---|
| `tests/test_real_evaluation_interface.py` | Replace the test fixture and the unsafe test body; keep or adapt the two related interface tests | Remove all reads of the real prospective manifest and all real-simulator invocation from this test file. |
| `tests/test_synthetic_evaluation_fixture.py` (**NEW, optional if tests are split**) | Create if review prefers a separate file | Hold shared synthetic manifest/fake-simulator helpers. |
| `tests/test_prospective_writer.py` | Review and update manifest-dependent assertions | It currently asserts `G0101` is first and `G0130` is last. Use an explicit synthetic fixture or v2-aware assertions. |
| `tests/test_prospective_runner.py` | Review and update manifest-dependent assertions | It reads the real manifest for mocked tests. Move those tests to a synthetic fixture so future tests cannot read the holdout manifest by default. |
| `tests/test_cell_specific_retry_resume.py` | Review and update manifest-dependent assertions | It uses the real manifest `head(1)` with a fake engine. Move it to a synthetic fixture. |
| `tests/test_phase3c_pipeline.py` | Review | It uses synthetic data built from the manifest. Update the expected first graph after v2 is approved, or build an explicit fixture. |
| `tests/test_freeze.py` | Review | It checks v1 predictions and counts. Keep v1 immutability checks and add v2 checks separately. |
| `docs/revision/phase3c/FULL_PYTEST_TRANSCRIPT.txt` | **KEEP** old file; create a new transcript only after test review | Do not overwrite the old 121-pass evidence file. Use a new closure transcript path. |
| `docs/revision/phase3c/transcripts/INCIDENT_CLOSURE_V2_FULL_PYTEST_TRANSCRIPT.txt` (**NEW**) | Create after final test run | New full-suite transcript for the corrected commit. |

Replacement test design:

1. Build a synthetic graph manifest in `tmp_path`. Use a non-prospective graph ID such as `SYN0001`, not any ID in G0101–G0131.
2. Include all required manifest fields and a valid structural hash for a tiny deterministic test graph.
3. Build a synthetic seed manifest in `tmp_path` for `SYN0001` and seeds 1000–1002. Do not pass the repository seed manifest.
4. Keep wrappers around the real `src.evaluation.evaluate_graph` and `evaluate_noisy_graph` interfaces. Assert that `allowed_seeds` is not passed to either function.
5. Mock the QAOA simulator at `src.qaoa._make_simulator`, not the public evaluation functions. Use a small deterministic fake simulator that implements the same `run` result interface and returns deterministic bit-string counts. This exercises the real circuit/evaluation/ledger interfaces without Aer.
6. If simulator mocking at that level is not stable, add a narrowly scoped fixture double for the simulator boundary and document the exact boundary in the test.
7. Call `run_prospective` with `dry_run=False` and an authorization file in `tmp_path`.
8. Assert that all output graph IDs equal `SYN0001`. Assert that no ID from the real prospective manifest appears in `attempts.csv`, `execution_ledger.csv`, or `execution_manifest.json`.
9. Assert that the test file does not reference `docs/revision/phase3c/graphs/prospective_graph_manifest.csv` or `docs/revision/phase3c/seeds/seed_manifest.csv`.
10. Preserve all existing pytest temporary directories. Set pytest temp handling so the closure test run does not delete earlier incident evidence. Review pytest's `--basetemp` behavior before running the full suite, or run with a fresh explicit temp root and leave the old pytest root untouched.

The `test_programming_error_propagates_visibly` and `test_technical_failure_status_is_not_programming_error` tests should use the same synthetic fixture. They do not invoke the real simulator, but removing the real manifest dependency closes the same unsafe path.

Do not run the full suite until the test change is implemented and reviewed. After review, run the focused interface test first, then the full suite once, and save the new transcript and hash.

### 1.5 Task 5 — Freeze evidence and documentation

New or updated files after approval:

| Path | Action | Purpose |
|---|---|---|
| `docs/revision/phase3c/ARTIFACT_MANIFEST_V2.json` (**NEW**) | Create after all v2 artifacts are final | Record v2 graph/seed/prediction/model/input hashes. Keep v1 manifest unchanged. |
| `docs/revision/phase3c/CHECKSUMS_V2.sha256` (**NEW**) | Create last | Checksum manifest for closure v2 package files. Do not overwrite v1 `CHECKSUMS.sha256`. |
| `docs/revision/phase3c/holdout_record/FREEZE_MANIFEST_V2.md` (**NEW**) | Create after v2 artifacts are reviewed | Updated freeze record with v2 graph manifest, seed manifest, models, predictions, analysis code, and incident exclusion. Keep v1 freeze manifest unchanged. |
| `docs/revision/phase3c/INCIDENT_CLOSURE_DISCLOSURE.md` (**NEW**) | Create after approval | Plain-language incident disclosure, affected scope, G0101 exclusion, replacement rule, and evidence references. No quality values. |
| `docs/revision/phase3c/DECISION_REGISTER.md` | Update only after approved decision record | Add v2 incident-closure decisions and their approved status. |
| `docs/revision/phase3c/EXECUTION_PREPARATION_REPORT.md` | Correct only under approved documentation process | Replace stale test count/time and commit references with the reviewed closure transcript and final commit. |
| `docs/revision/phase3c/FREEZE_EVIDENCE_REGISTER.md` | Correct only under approved documentation process | Point to v2 freeze evidence and incident disclosure. |
| `docs/revision/phase3c/PHASE3C_FINAL_TECHNICAL_CLOSURE_REPORT.md` | Correct only under approved documentation process | Update final commit references and closure status. |
| `docs/revision/phase3c/PROSPECTIVE_EXECUTION_RUNNER_REPORT.md` | Correct only under approved documentation process | Update commit references and reference the safe test replacement. |
| `docs/revision/phase3c/EXECUTION_PREPARATION_REPORT.md` and related reports | Preserve old values in a changelog section | Do not erase the discrepancy history. Record old and new values with the reason. |
| `docs/revision/phase3c/verification/verification_results_v2.json` (**NEW**) | Create after verification | Save v2 protocol-verification results. Keep v1 results unchanged. |
| `docs/revision/phase3c/phase3c_incident_closure_v2_release_metadata.json` (external to repo, **NEW**) | Create after commit and package are final | Record final commit hash, parent, bunch/ZIP hashes, and freeze manifest hash. |
| Signed freeze record (external, **NEW**) | Human action | Must contain the final commit hash and the signed joint approval. |

Freeze checklist:

- [ ] V1 evidence preservation record is complete and verified.
- [ ] G0101 exclusion record exists and is referenced by v2 manifest validation.
- [ ] V2 manifest has exactly 30 graphs: G0131 plus G0102–G0130.
- [ ] G0131 is familiar Erdős–Rényi, 10 nodes, p = 0.35.
- [ ] G0131 seed search starts at 31000. Every rejected seed and reason is recorded.
- [ ] G0131 is connected and has a unique structural hash against historical and v1 prospective graphs.
- [ ] G0131 edge list, generation settings, seed, and structural hash are recorded.
- [ ] V1 manifest, v1 seed manifest, v1 models, v1 predictions, and v1 freeze files are unchanged.
- [ ] V2 seed manifest has 90 rows and matches the v2 graph hashes.
- [ ] M1–M5 model files are unchanged; model hashes match the v1 artifact manifest.
- [ ] V2 predictions use only pre-execution features and historical training data.
- [ ] 30-graph coverage is verified for every v2 selection and prediction file.
- [ ] Analysis input hashes are recorded for v2 manifest, v2 seed manifest, and v2 predictions.
- [ ] Unsafe G0101 test is removed or replaced. The new fixture uses no prospective graph ID.
- [ ] The focused interface test runs without Aer. No prospect manifest file is read by the test.
- [ ] New full-suite transcript exists for the corrected final commit and has a recorded SHA-256.
- [ ] Test count and duration in reports match the new transcript. Old discrepancy is documented, not hidden.
- [ ] Reports reference the correct final commit and distinguish v1 and v2 artifacts.
- [ ] Incident disclosure and G0101 exclusion are included in the closure package.
- [ ] External signed freeze record contains the final commit hash and approval signatures.
- [ ] NO-GO remains until the signed approval and separate execution authorization exist.

## 2. Protocol decisions still requiring joint approval

| ID | Decision needed | Proposed default | Why approval is needed |
|---|---|---|---|
| IC2-01 | Approve the incident-closure v2 protocol direction and decision record. | Adopt Neha's direction in full. | This plan must not become protocol by itself. |
| IC2-02 | Confirm permanent exclusion of G0101 from confirmatory analysis. | Exclude G0101 permanently. Do not relabel G0101 as G0131. | Changes the confirmatory population. |
| IC2-03 | Approve the v2 population labels and file paths. | `phase3c-prospective-30-v2`; v2 filenames beside v1 files; v1 files unchanged. | Schema and freeze records depend on these names. |
| IC2-04 | Approve G0131 placement and ID. | Place G0131 in the first manifest row where G0101 was; retain G0102–G0130 order. | Preserves stratum counts and graph order. |
| IC2-05 | Approve the G0131 seed rule and recording format. | Start at 31000; first connected, non-duplicate seed; record every rejected seed and reason; fail after 1,000 tries. | Defines the replacement graph deterministically. |
| IC2-06 | Approve duplicate comparison scope. | Compare G0131 with all 100 historical graphs and all 30 v1 prospective graphs, including G0101. | Prevents accidental reuse of an exposed graph. |
| IC2-07 | Approve v2 schema and population version values. | Separate v2 schemas; v2 population version; G0101 disallowed. | v1 schemas hardcode G0101–G0130 and v1 population version. |
| IC2-08 | Approve v2 seed manifest treatment of G0131 and retained graphs. | 90 rows; G0131 rows replace G0101 rows; G0131 seed block `31000-<accepted_seed>`; retained graph hashes unchanged. | Seed record must match the new manifest. |
| IC2-09 | Approve v2 freeze isolation. | Create `data/ml/freeze_v2/` and v2 manifest/checksum files; never overwrite v1 freeze files. | Protects the original freeze and incident evidence. |
| IC2-10 | Approve model reuse and prediction replacement method. | Reuse M1–M5 unchanged; compute only G0131 feature-only rows; replace G0101 rows in v2 copies; no retraining or tuning. | Affects freeze dependencies and confirmatory integrity. |
| IC2-11 | Approve the exact M1–M5 recomputation path for G0131. | Use the same frozen code paths as v1 (M1 fixed choices, M2 rule, M3 scaler/neighbours, M4 model, M5 model); record script and code hashes. | Ensures the replacement rows match the frozen definitions. |
| IC2-12 | Approve prediction coverage and equality checks. | Require exact 30-graph set, 180/1,080 row counts, no G0101, no forbidden outcome columns, and unchanged G0102–G0130 rows. | Defines acceptance criteria. |
| IC2-13 | Approve full replacement of the unsafe test file fixture. | Move all three tests in `tests/test_real_evaluation_interface.py` to a synthetic non-prospective fixture. | Removes the manifest dependency from the whole test file, not only one test. |
| IC2-14 | Approve the simulator mocking boundary. | Mock `src.qaoa._make_simulator` with a deterministic fake simulator while keeping real evaluation functions and ledger calls. | Satisfies interface testing without implementing a second fake evaluation API. |
| IC2-15 | Approve manifest-dependent test migration. | Update tests that currently read the real manifest or assert G0101 first, using synthetic or v2 fixtures as appropriate. | Prevents another test from selecting a prospective graph later. |
| IC2-16 | Approve the new final-HEAD test transcript policy. | Preserve old transcripts; create a new closure transcript after reviewed test correction; do not overwrite old files. | Resolves the 121-pass vs 148-pass and duration discrepancy without erasing evidence. |
| IC2-17 | Approve report corrections and commit-reference cleanup. | Update reports under a documented change record after the new commit and transcript exist. | Reports currently contain stale counts and commit references. |
| IC2-18 | Approve independent witness and signed freeze record. | Name the witness, obtain consent, and sign the closure freeze record with the final commit hash. | Required by holdout governance before any execution can be authorized. |
| IC2-19 | Reconfirm NO-GO and separate execution authorization gate. | No QAOA execution remains authorized by this protocol. A later separate GO is required. | Prevents protocol approval from being treated as execution approval. |
| IC2-20 | Approve whether any new dataset version label is needed for v2 analysis outputs. | Keep `dataset_version` as `nqcomp-2027-v1` unless joint review requires a new value; use v2 population and file labels for the graph replacement. | `dataset_version` is embedded in schemas and provenance. |

## 3. Existing files that must remain immutable

Do not delete, overwrite, rewrite, relocate, or regenerate these files during closure v2 work.

- All incident evidence directories:
  - `C:\Users\SANJAYRAM\AppData\Local\Temp\pytest-of-SANJAYRAM\` (all existing pytest temp directories)
  - `C:\Users\SANJAYRAM\AppData\Local\Temp\pytest-of-SANJAYRAM\pytest-105\test_real_evaluation_interface0\`
  - `C:\Users\SANJAYRAM\AppData\Local\Temp\pytest-of-SANJAYRAM\pytest-107\test_real_evaluation_interface0\`
  - `C:\Users\SANJAYRAM\AppData\Local\Temp\tmp0x_shs1o\`
- Original v1 graph and seed records:
  - `docs/revision/phase3c/graphs/prospective_graph_manifest.csv`
  - `docs/revision/phase3c/graphs/prospective_graph_manifest.sha256`
  - `docs/revision/phase3c/schemas/graph_manifest.schema.json`
  - `docs/revision/phase3c/seeds/seed_manifest.csv`
  - `docs/revision/phase3c/schemas/seed_manifest.schema.json`
  - `docs/revision/phase3c/schemas/execution_record.schema.json`
- Original freeze artifacts:
  - All files under `data/ml/freeze/` (models, predictions, metadata, enhanced features).
  - `docs/revision/phase3c/ARTIFACT_MANIFEST.json`
  - `docs/revision/phase3c/CHECKSUMS.sha256`
  - `docs/revision/phase3c/holdout_record/FREEZE_MANIFEST.md`
  - `docs/revision/phase3c/verification/verification_results.json`
- Historical and submitted results:
  - `data/results/n0_results.csv`
  - `data/results/noisy_results.csv`
  - `data/graphs/master_graph_manifest.csv`
  - `data/ml/splits/ml_performance_common.csv` (read-only input)
  - All PR #10 and historical baseline artifacts.
- Incident evidence documents:
  - `docs/revision/phase3c/HOLDOUT_INCIDENT_FORENSIC_AUDIT.md`
  - `docs/revision/phase3c/FULL_PYTEST_TRANSCRIPT.txt`
  - The v3 package folder and ZIP outside the repository, including `NQComp_Phase3C_Final_Review_Package_v3.zip`, its transcripts, and its bundle.
- Current source implementation and evaluation interface:
  - `src/evaluation.py`
  - `src/prospective_runner.py`
  - `src/prospective.py`
  - `src/prospective_writer.py`
  - `src/features.py`
  - `src/ml_selector.py`
  - `src/revision_ml.py`
  - `src/revision_ranker.py`
  - `src/configurations.py`
  - `src/provenance.py`
  - `src/ledger.py`
  - `src/qaoa.py`
  - `src/noise.py`
  - `src/maxcut.py`
  - `src/reproducibility.py`
- Original unsafe test as committed history:
  - `tests/test_real_evaluation_interface.py` at HEAD `a349f15` in Git history. A future commit may replace its working-tree contents, but the old version and hash must stay recoverable from Git history and the forensic audit.
- Current working-tree report modifications and forensic audit:
  - Keep the four modified report files and untracked forensic report exactly as found until the approved documentation correction step.

## 4. Dependency-ordered execution checklist

### Phase A — Evidence seal (no graph or model work)

1. Re-hash all incident evidence and the earlier 108-attempt run. Compare with the forensic audit table.
2. Write `evidence_preservation_record.json` and `G0101_EXCLUSION_RECORD` files. No quality values.
3. Confirm all original manifests, logs, and transcripts are unchanged.
4. Get written joint approval of the closure v2 protocol and decisions IC2-01 through IC2-20.

### Phase B — Manifest v2 (only after Phase A approval)

5. Create v2 schemas and the v2 manifest generator.
6. Generate G0131 from seed 31000 upward. Record every rejected seed.
7. Verify connectivity, historical duplication, v1 prospective duplication, edge list, structural hash, and stratum.
8. Build the 30-row candidate v2 manifest and 90-row v2 seed manifest.
9. Run the v2 verifier. Confirm G0101 is absent and G0102–G0130 are unchanged.
10. Record the candidate hashes. Do not finalize the manifest until the signed approval record exists.
11. After signed approval, set the manifest status to approved, write the final hash files, and freeze the v2 manifest/seed records.

### Phase C — Prediction replacement (only after approval and frozen manifest v2)

12. Verify v1 model and prediction hashes against v1 `ARTIFACT_MANIFEST.json`.
13. Create the v2 prediction generator and verifier.
14. Compute G0131 features from the v2 edge list.
15. Generate G0131 rows for M1–M5.
16. Build v2 copies by replacing only G0101 rows.
17. Run coverage, schema, equality, no-leakage, and no-NaN checks.
18. Write v2 freeze metadata and prediction verification report.
19. Record all v2 hashes in `ARTIFACT_MANIFEST_V2.json`.

### Phase D — Safe test replacement (only after evidence preservation and authorization)

20. Create the synthetic graph and seed fixtures in `tmp_path`.
21. Implement the deterministic fake simulator boundary and wrappers around the real evaluation interfaces.
22. Replace the unsafe test and migrate the two related tests in the same file.
23. Review manifest-dependent tests. Update them so no default test reads a prospective manifest.
24. Run only the focused interface test first. Confirm no Aer call and no prospective graph ID.
25. After review, run the full suite once. Save the new transcript in a new file with SHA-256.
26. Confirm old pytest temporary directories were not deleted or modified.

### Phase E — Documentation and freeze evidence

27. Write incident disclosure and G0101 exclusion references.
28. Correct stale report counts, durations, and commit references under the approved process. Keep old values in history.
29. Create `FREEZE_MANIFEST_V2.md`, `ARTIFACT_MANIFEST_V2.json`, and `CHECKSUMS_V2.sha256` in dependency order.
30. Verify all v2 hashes and old v1 hashes.
31. Commit the reviewed changes only after approval. Do not rewrite history.
32. Build the closure package and external release metadata.
33. Obtain the signed freeze record containing the final commit hash.
34. Keep NO-GO until a separate written execution authorization and opening authorization are recorded.

## 5. Estimated implementation scope

| Area | Expected files | Expected effort |
|---|---:|---:|
| Evidence preservation and exclusion records | 3 new | Small |
| Manifest v2 schemas, generator, rejection record, verifier, v2 manifests | 9 new | Medium |
| Prediction replacement script, v2 freeze artifacts, verifier | 14 new | Medium to large |
| Safe test fixture and manifest-dependent test migration | 1 modified test file plus 4–5 reviewed tests | Medium |
| Documentation, freeze manifests, checksums, disclosure, transcript | 8–10 new or corrected docs | Medium |
| Total | About 35–40 file outputs, with most generated data small CSV/JSON files | About 1–2 focused implementation days plus joint review and sign-off time |

No QAOA execution is part of this scope. No graph generation, prediction regeneration, or test run is authorized by this plan.

## 6. Current status and stop point

- This document is a plan only.
- No source file, existing test, manifest, seed file, prediction file, model, freeze artifact, or report was modified.
- No graph was generated for G0131.
- No prediction was regenerated.
- No test was run.
- No QAOA was executed.
- No commit was created.
- Existing incident evidence remains in place and unchanged.
- Current authorization remains **NO-GO. Holdout closed.**
