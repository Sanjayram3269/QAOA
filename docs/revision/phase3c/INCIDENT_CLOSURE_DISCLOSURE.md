# Phase 3C Incident Disclosure

Date: 2026-12-15  
Protocol: Incident Closure v2  
Authorization status: **NO-GO. Holdout closed.**

## What happened

A committed test (`tests/test_real_evaluation_interface.py::test_real_evaluation_interface_no_allowed_seeds`) read the first row of the v1 prospective graph manifest (`G0101`) and called the real prospective runner with the real QAOA simulator. The forensic audit found two test-run output directories and one earlier, separate temporary run on `G0101`.

## Scope affected

- Graph: `G0101` only.
- Incident test runs: configuration `C01`, seed `1000`, noise conditions `N0`, `N1`, `N2`, attempt 1.
- Separate earlier temporary run: configurations `C01`–`C12`, seeds `1000`–`1002`, noise conditions `N0`–`N2`, attempt 1.
- Quality values were generated into local temporary files. No evidence shows that they were displayed, committed, bundled, or used in downstream analysis. The forensic audit holds the detailed evidence and does not reproduce quality values here.

## Containment and closure actions

1. All incident evidence, temporary output directories, original manifests, old transcripts, and v1 freeze artifacts are preserved unchanged. See `incident_closure/evidence_preservation_record.json`.
2. `G0101` is permanently excluded from confirmatory analysis. See `incident_closure/G0101_EXCLUSION_RECORD.md` and `.json`.
3. A new graph, `G0131`, was generated under the approved rule and placed in the v2 manifest in place of `G0101`.
4. Unchanged frozen M1–M5 artifacts were used to generate feature-only v2 predictions. No model was retrained or tuned.
5. The unsafe test was replaced with a synthetic non-prospective fixture and a mocked simulator boundary. Real evaluation and ledger interfaces are still tested.
6. The stale 121-pass transcript and the reported duration discrepancy are documented in a correction record, not hidden. The actual 148-pass historical final-HEAD transcript is preserved with its SHA-256.
7. Old reports are corrected under a changelog section that keeps old values.

## What remains required before execution

- Independent witness assignment and consent.
- External signed freeze record containing the final v2 commit hash.
- Separate written execution GO. Implementation or protocol approval is not an execution GO.

## Evidence references

- `docs/revision/phase3c/HOLDOUT_INCIDENT_FORENSIC_AUDIT.md`
- `docs/revision/phase3c/incident_closure/evidence_preservation_record.json`
- `docs/revision/phase3c/JOINT_APPROVAL_RECORD_V2.md`
- `docs/revision/phase3c/INCIDENT_CLOSURE_V2_IMPLEMENTATION_REPORT.md`
- `docs/revision/phase3c/INCIDENT_CLOSURE_V2_FREEZE_AUDIT.md`
