# Phase 3C Incident Closure v2 — Implementation Report

Date: 2026-12-15  
Branch: `feature/phase3c9-incident-closure-v2`  
Base commit: `a349f15b5af3a8b8d61763624be6e1d6618a7ef7`  
Final v2 commit: recorded in external release metadata after the commit.  
Status: **IMPLEMENTATION COMPLETE; PROSPECTIVE EXECUTION NO-GO; HOLDOUT CLOSED**

## 1. Approval record

Neha and the user (custodian) approved the incident-closure v2 plan and all 20
decisions IC2-01 to IC2-20 as written on 2026-12-15. The exact wording and
approval evidence are in `JOINT_APPROVAL_RECORD_V2.md`. `DECISION_REGISTER.md`
has a v2 addendum without changing old register rows.

## 2. Preserved evidence

- `incident_closure/evidence_preservation_record.json` records metadata and
  raw-byte SHA-256 for 66 files/adjustments. It records no quality values.
- All three incident temporary output directories were preserved and were not
  used by the closure test run. The full suite used a fresh explicit pytest
  base temp directory.
- v1 manifest SHA-256 unchanged:
  `95e29cddaff28f52b509f869244190aff300015609843851fa0625a3028aac79`.
- v1 seed manifest SHA-256 unchanged:
  `18117171a3e74f31a3a319010bcfea894b3a2ee42e8e28daa4d4999c4f93c68b`.
- Old `FULL_PYTEST_TRANSCRIPT.txt` unchanged:
  `dcba5bfacb3ca4266c3c3a86cb521750ba6fcacae3424e01d58d68cd53ee0523`.
- v1 freeze models and predictions unchanged; hashes match
  `ARTIFACT_MANIFEST.json`.
- `HOLDOUT_INCIDENT_FORENSIC_AUDIT.md` and the approved plan are committed
  unchanged.

## 3. Manifest v2 and G0131

- G0101 is permanently excluded (`incident_closure/G0101_EXCLUSION_RECORD.*`).
- G0131 is the new replacement graph in the first manifest row.
- Search started at seed 31000. Seed 31000 was accepted on attempt 1. No seed
  was rejected. The rejection record contains the accepted attempt row with an
  empty rejection reason.
- G0131: familiar Erdős–Rényi, 10 nodes, p = 0.35, seed 31000.
- G0131 edge list:
  `0-3;0-7;1-2;1-8;2-7;2-9;3-7;3-8;3-9;4-5;4-6;5-8;5-9;7-9;8-9`.
- G0131 structural hash:
  `3522cce60b6818dd905a9d4e892dcf681c51961ae7c6fd7d1896cf4994af90aa`.
- v2 manifest SHA-256:
  `516c4e2bd836d8df40621d28c02b42ee056448f904e3577ba25aab972d5a9ca9`.
- v2 seed manifest SHA-256:
  `b29ae1b610b30c32a3d80c6090e6b46283e280abb2bf96b16d34695cc8d24726`.
- Rejection record SHA-256:
  `7662b1099d3a6443ac7fb0c08e2a77256cbd031ad925924f561868bf12196afc`.
- G0102–G0130 structural fields are equal to v1. The v2 population label is
  `phase3c-prospective-30-v2`; `dataset_version` remains `nqcomp-2027-v1`.
- `tools/verify_manifest_v2.py` reports zero failures.

## 4. Prediction replacement

- Files are in parallel `data/ml/freeze_v2/`. v1 `data/ml/freeze/` is unchanged.
- All five models were loaded from unchanged v1 artifacts. No retraining or
  tuning occurred. No QAOA outcome was read.
- G0131 features were computed from the v2 edge list. The manifest hash scheme
  check was done with the authoritative v1 manifest scheme.
- v2 selections: 180 rows each for M1–M5. v2 predictions: 1,080 rows each for
  M3–M5. Coverage is exactly G0131 plus G0102–G0130. G0101 is absent.
- G0102–G0130 rows equal v1 exactly in every v2 file.
- `scripts/verify_manifest_v2_predictions.py`: **106/106 checks passed**.
- Prediction verification report SHA-256:
  `ef2e0e6cc92dd7ca9514ed86a6ca4269bec9e011a2b8cbcb9c6d62342b0a9d62`.

## 5. Safe test replacement

- `tests/test_real_evaluation_interface.py` now uses synthetic graph `SYN0001`
  in `tmp_path` and the fake simulator at `src.qaoa._make_simulator`.
- The real `evaluate_graph`, `evaluate_noisy_graph`, circuit, ledger and runner
  interfaces are still exercised.
- The test file no longer reads the real prospective graph or seed manifest and
  does not instantiate Aer.
- Manifest-dependent writer, runner, retry and pipeline tests were migrated to
  `tests/synthetic_helpers.py` or to the approved v2 manifest.
- No source module under `src/` was changed.

## 6. Transcripts and report corrections

- Historical final-HEAD `a349f15` transcript:
  `transcripts/HISTORICAL_FINAL_HEAD_a349f15_FULL_PYTEST_TRANSCRIPT.txt`.
  Result `148 passed, 10 warnings in 283.81s`. Raw SHA-256:
  `1775501cdddae398d48420f15f68a27b7e789252e150447b762883811ec721a7`.
- Closure v2 transcript:
  `transcripts/INCIDENT_CLOSURE_V2_FULL_PYTEST_TRANSCRIPT.txt`.
  Result `154 passed, 10 warnings in 148.43s`. Raw SHA-256:
  `dfb7c0a49da66836eeb1e4c13b6ed2a3905df3b971d2740b46da04f1e7d89a72`.
- The four reports keep old values in correction sections. The old 121-pass
  transcript and old files are preserved.

## 7. Restrictions observed

- No QAOA execution, including G0131.
- No prospective outcome generation or inspection.
- No holdout opening or access.
- No model retraining or tuning.
- No alteration of historical results or PR #10.
- No execution GO is implied. Independent witness consent and the signed
  freeze record remain human actions.

## 8. Pre-existing v1 manifest discrepancy observed (not introduced by v2)

The v1 `ARTIFACT_MANIFEST.json` records source hashes for `src/prospective.py`,
`src/evaluation.py`, and `src/qaoa.py` that do not match the current files.
The current files are unchanged from base commit `a349f15`; no source under
`src/` was changed in closure v2. The discrepancy is recorded in
`verification/verification_results_v2.json` under
`pre_existing_source_manifest_discrepancies` with recorded, current, and base
hashes. It is disclosed rather than hidden or overwritten. The v1 freeze model,
selection, prediction, manifest, seed, and protocol-data hashes all match.

## 9. Freeze and review artifacts

- `INCIDENT_CLOSURE_V2_FREEZE_AUDIT.md`
- `holdout_record/FREEZE_MANIFEST_V2.md`
- `ARTIFACT_MANIFEST_V2.json`
- `CHECKSUMS_V2.sha256`
- `verification/verification_results_v2.json`
- `INCIDENT_CLOSURE_V2_INDEPENDENT_REVIEW_PACKAGE.md`
