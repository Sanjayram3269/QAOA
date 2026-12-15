# Phase 3C Incident Closure v2 — Joint Decision Approval Record

Date: 2026-12-15  
Branch: `feature/phase3c9-incident-closure-v2`  
Plan approved: `docs/revision/phase3c/INCIDENT_CLOSURE_V2_IMPLEMENTATION_PLAN.md`  
Plan SHA-256 (LF-normalised): `076035f2ce54cd60ca36cdfb1552b23026c635a8175523ecf14fcea4eb07bb94` (recorded plan hash)

## Approval evidence

| Party | Approval evidence | Date |
|---|---|---|
| Neha | "Neha has formally approved the Phase 3C incident-closure v2 implementation plan and all 20 proposed decisions as written." (relayed in the task instruction) | 2026-12-15 |
| User (custodian) | "Proceed with the controlled implementation using: `docs/revision/phase3c/INCIDENT_CLOSURE_V2_IMPLEMENTATION_PLAN.md`". The instruction also set the required work and restrictions. | 2026-12-15 |

These are electronic approvals recorded in the project task record. No handwritten signature is claimed or fabricated. The external signed freeze record remains a separate human action (IC2-18).

## Approved decisions (exact wording preserved from the plan)

| ID | Decision needed | Proposed default | Status |
|---|---|---|---|
| IC2-01 | Approve the incident-closure v2 protocol direction and decision record. | Adopt Neha's direction in full. | APPROVED |
| IC2-02 | Confirm permanent exclusion of G0101 from confirmatory analysis. | Exclude G0101 permanently. Do not relabel G0101 as G0131. | APPROVED |
| IC2-03 | Approve the v2 population labels and file paths. | `phase3c-prospective-30-v2`; v2 filenames beside v1 files; v1 files unchanged. | APPROVED |
| IC2-04 | Approve G0131 placement and ID. | Place G0131 in the first manifest row where G0101 was; retain G0102–G0130 order. | APPROVED |
| IC2-05 | Approve the G0131 seed rule and recording format. | Start at 31000; first connected, non-duplicate seed; record every rejected seed and reason; fail after 1,000 tries. | APPROVED |
| IC2-06 | Approve duplicate comparison scope. | Compare G0131 with all 100 historical graphs and all 30 v1 prospective graphs, including G0101. | APPROVED |
| IC2-07 | Approve v2 schema and population version values. | Separate v2 schemas; v2 population version; G0101 disallowed. | APPROVED |
| IC2-08 | Approve v2 seed manifest treatment of G0131 and retained graphs. | 90 rows; G0131 rows replace G0101 rows; G0131 seed block `31000-<accepted_seed>`; retained graph hashes unchanged. | APPROVED |
| IC2-09 | Approve v2 freeze isolation. | Create `data/ml/freeze_v2/` and v2 manifest/checksum files; never overwrite v1 freeze files. | APPROVED |
| IC2-10 | Approve model reuse and prediction replacement method. | Reuse M1–M5 unchanged; compute only G0131 feature-only rows; replace G0101 rows in v2 copies; no retraining or tuning. | APPROVED |
| IC2-11 | Approve the exact M1–M5 recomputation path for G0131. | Use the same frozen code paths as v1 (M1 fixed choices, M2 rule, M3 scaler/neighbours, M4 model, M5 model); record script and code hashes. | APPROVED |
| IC2-12 | Approve prediction coverage and equality checks. | Require exact 30-graph set, 180/1,080 row counts, no G0101, no forbidden outcome columns, and unchanged G0102–G0130 rows. | APPROVED |
| IC2-13 | Approve full replacement of the unsafe test file fixture. | Move all three tests in `tests/test_real_evaluation_interface.py` to a synthetic non-prospective fixture. | APPROVED |
| IC2-14 | Approve the simulator mocking boundary. | Mock `src.qaoa._make_simulator` with a deterministic fake simulator while keeping real evaluation functions and ledger calls. | APPROVED |
| IC2-15 | Approve manifest-dependent test migration. | Update tests that currently read the real manifest or assert G0101 first, using synthetic or v2 fixtures as appropriate. | APPROVED |
| IC2-16 | Approve the new final-HEAD test transcript policy. | Preserve old transcripts; create a new closure transcript after reviewed test correction; do not overwrite old files. | APPROVED |
| IC2-17 | Approve report corrections and commit-reference cleanup. | Update reports under a documented change record after the new commit and transcript exist. | APPROVED |
| IC2-18 | Approve independent witness and signed freeze record. | Name the witness, obtain consent, and sign the closure freeze record with the final commit hash. | APPROVED |
| IC2-19 | Reconfirm NO-GO and separate execution authorization gate. | No QAOA execution remains authorized by this protocol. A later separate GO is required. | APPROVED |
| IC2-20 | Approve whether any new dataset version label is needed for v2 analysis outputs. | Keep `dataset_version` as `nqcomp-2027-v1` unless joint review requires a new value; use v2 population and file labels for the graph replacement. | APPROVED |

## Limits recorded with approval

- Approval of the protocol is not execution authorization. Prospective execution remains **NO-GO**. The holdout remains closed.
- IC2-18 approves the requirement for an independent witness and signed freeze record; it does not name a witness or create a signature.
- No QAOA execution, including G0131, was authorized or performed.
- No prospective outcome was generated or inspected.
- No model was retrained or tuned.
- Historical results and PR #10 were not altered.
