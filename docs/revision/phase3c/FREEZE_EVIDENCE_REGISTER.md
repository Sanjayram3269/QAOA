# 16-Item Freeze Evidence Register

Date: 2026-12-14
Branch: feature/phase3c8-cell-specific-retry
Final commit: a349f15b5af3a8b8d61763624be6e1d6618a7ef7

| # | Item | Path | Status | Approval |
|---|---|---|---|---|
| 1 | Graph manifest | docs/revision/phase3c/graphs/prospective_graph_manifest.csv | VERIFIED | PROPOSED |
| 2 | Seed manifest | docs/revision/phase3c/seeds/seed_manifest.csv | VERIFIED | PROPOSED |
| 3 | Feature schema | src/features.py, src/ml_selector.py | VERIFIED | PROPOSED |
| 4 | Trained models | data/ml/freeze (15 artifacts) | VERIFIED | PROPOSED |
| 5 | Predictions | data/ml/freeze (15 artifacts) | VERIFIED | PROPOSED |
| 6 | Fixed baselines | ML_EVALUATION_PROTOCOL.md sec 2 | VERIFIED | PROPOSED |
| 7 | Analysis code | scripts/analyze_phase3c.py | VERIFIED | PROPOSED |
| 8 | Statistical config | ML_EVALUATION_PROTOCOL.md sec 6 | VERIFIED | PROPOSED |
| 9 | Resource contract | RESOURCE_ACCOUNTING_CONTRACT.md | VERIFIED | PROPOSED |
| 10 | Experiment config | src/provenance.py | VERIFIED | PROPOSED |
| 11 | Source tree/env | provenance_report.json | VERIFIED | PROPOSED |
| 12 | Candidate models | ML_EVALUATION_PROTOCOL.md sec 2 | VERIFIED | PROPOSED |
| 13 | Metrics/stat code | ML_EVALUATION_PROTOCOL.md sec 5-6 | VERIFIED | PROPOSED |
| 14 | Execution budget | 80 execs, 256/512 shots | VERIFIED | PROPOSED |
| 15 | Ledger schema | src/ledger.py (36 cols) | VERIFIED | PROPOSED |
| 16 | QAOA impl/config | src/qaoa.py, src/configurations.py | VERIFIED | PROPOSED |

No approvals invented. VERIFIED != APPROVED.

## Incident Closure v2 freeze evidence (2026-12-15)

Protocol approval: `JOINT_APPROVAL_RECORD_V2.md` (IC2-01 to IC2-20 APPROVED).
Prospective execution remains NO-GO; the holdout remains closed. The v1 items
above remain preserved and unchanged.

| Item | Path | Status | Approval |
|---|---|---|---|
| v1 incident evidence preservation | `incident_closure/evidence_preservation_record.json` | VERIFIED | Protocol approved |
| G0101 permanent exclusion | `incident_closure/G0101_EXCLUSION_RECORD.md` and `.json` | VERIFIED | IC2-02 APPROVED |
| v2 graph manifest | `graphs/prospective_graph_manifest_v2.csv` | VERIFIED | IC2-04/05/06 APPROVED |
| v2 seed manifest | `seeds/seed_manifest_v2.csv` | VERIFIED | IC2-08 APPROVED |
| v2 G0131 seed rejections | `graphs/prospective_graph_manifest_v2_rejections.csv` | VERIFIED | IC2-05 APPROVED |
| v2 schemas | `schemas/graph_manifest_v2.schema.json`, `schemas/seed_manifest_v2.schema.json` | VERIFIED | IC2-07 APPROVED |
| v2 frozen predictions | `data/ml/freeze_v2/` | VERIFIED | IC2-09/10/11/12 APPROVED |
| v1 models reused unchanged | `data/ml/freeze/models/` | VERIFIED unchanged | IC2-10 APPROVED |
| v2 freeze manifest | `holdout_record/FREEZE_MANIFEST_V2.md` | GENERATED | Awaiting independent verification |
| v2 artifact manifest | `ARTIFACT_MANIFEST_V2.json` | GENERATED | Awaiting independent verification |
| v2 package checksums | `CHECKSUMS_V2.sha256` | GENERATED | Awaiting independent verification |
| v2 closure disclosure | `INCIDENT_CLOSURE_DISCLOSURE.md` | VERIFIED | Protocol approved |
| historical 148-pass transcript | `transcripts/HISTORICAL_FINAL_HEAD_a349f15_FULL_PYTEST_TRANSCRIPT.txt` | VERIFIED | IC2-16 APPROVED |
| closure v2 test transcript | `transcripts/INCIDENT_CLOSURE_V2_FULL_PYTEST_TRANSCRIPT.txt` | VERIFIED | IC2-16 APPROVED |
| independent witness + signed freeze | external signed record | PENDING HUMAN ACTION | IC2-18 APPROVED requirement |

No QAOA execution, including G0131, occurred. No prospective outcome exists.
