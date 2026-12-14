# Phase 3C Governance Closure Package

Date: 2026-12-14
Branch: feature/phase3c7-prospective-execution-writer
Commit: 62fbd4ce0b8ad8da1b7978283e0f766868b4b067

This package consolidates governance state. It does not execute experiments,
open holdouts, modify PR #10, or modify historical results. No decision is
closed without evidence. Unresolved conflicts are documented, not resolved.

## 1. Decision register (complete)

Source: docs/revision/phase3c/DECISION_REGISTER.md (IDs D01-D33, 33 decisions).

| ID | Scientific question | Proposed decision (summary) | Evidence | Owner | Status | Missing evidence | Dependencies |
|---|---|---|---|---|---|---|---|
| P3C-D01 | Immutable historical results | Keep 44c26ad baseline immutable | DECISIONS.md D11; branch history | Sanjay | APPROVED | none | none |
| P3C-D02 | Prospective population size | 30 graphs (20 familiar + 10 shifted) | Sanjay proposal; PR #10 section 1 | Joint | PROPOSED | joint sign-off | P3C-D04 |
| P3C-D03 | Third graph family | No third family in this revision | PR #10 section 1; GRAPH_POPULATION_SPEC section 2 | Joint | PROPOSED | joint sign-off | none |
| P3C-D04 | Shifted settings | ER p=0.50, RR degree 6 | GRAPH_POPULATION_SPEC section 2 | Joint | PROPOSED | outcome evidence on shift | P3C-D02 |
| P3C-D05 | Graph IDs | G0101-G0130 fixed order | prospective_graph_manifest.csv | Sanjay | PROPOSED | joint sign-off | none |
| P3C-D06 | Graph/QAOA seed ranges | Graph seeds 30000+, QAOA seeds 1000+ | GRAPH_POPULATION_SPEC section 6 | Sanjay | PROPOSED | joint sign-off | none |
| P3C-D07 | Graph hash scheme | sha256 over node count + sorted edge list, v1 | generate_graph_manifest.py; 30/30 recomputed | Joint | PROPOSED | joint sign-off | none |
| P3C-D08 | Reject disconnected/duplicate graphs | Reject disconnected and structural duplicates of G0001-G0100 | generator + verifier | Sanjay | PROPOSED | joint sign-off | none |
| P3C-D09 | Feature extraction | Read actual edge list, not generator settings | src/ml_selector.py; PR #10 handoff | Neha | PROPOSED | Neha review | P3C-D10 |
| P3C-D10 | Shifted indicator in features | Omit where possible; exactly 0 if retained | PR #10 section 3; GRAPH_POPULATION_SPEC section 8 | Joint | PROPOSED | joint sign-off | P3C-D09 |
| P3C-D11 | Seed plan B | 3 seeds (1000,1001,1002) on 30 graphs | SEED_COVERAGE_PLAN section 3,6 | Joint | PROPOSED | joint sign-off | none |
| P3C-D12 | Six-seed coverage | 6 seeds on all 30 graphs | SEED_COVERAGE_PLAN section 3 | Joint | BLOCKED | blocked by cost/precision rationale | P3C-D11 |
| P3C-D13 | No extra seeds on historical 100 | No additional seeds on G0001-G0100 | SEED_COVERAGE_PLAN section 3; Phase 3C.3 decision 1 | Joint | APPROVED | none | none |
| P3C-D14 | Historical rows labelled historical | New run is new observation, never relabelled | DECISIONS.md D08; dataset_version, run_id | Sanjay | APPROVED | none | none |
| P3C-D15 | B256/B512 as feasibility labels | Per-circuit shot feasibility, not total cost | DECISIONS.md D22; ML_SELECTOR_METHOD | Joint | APPROVED | none | none |

| P3C-D16 | Cost = marginal and amortized | N0 split equally over 3 conditions | RESOURCE_ACCOUNTING_CONTRACT section 4 | Joint | PROPOSED | joint sign-off | none |
| P3C-D17 | Add ledger columns | noise_model_hash, parent_run_id, attempt_order, etc. | RESOURCE_ACCOUNTING_CONTRACT section 3.1,6; src/ledger.py | Sanjay | PROPOSED | joint sign-off | none |
| P3C-D18 | Five candidate methods frozen | fixed, rule, nearest, ExtraTrees, pairwise C=1 | PR #10 src/revision_ml.py, revision_ranker.py | Joint | PROPOSED | joint sign-off | none |
| P3C-D19 | Pairwise C=1 no tuning | Approved baseline; no tuning | PR #10 PAIRWISE_DRY_RUN.md; Sanjay approval | Joint | APPROVED | none | none |
| P3C-D20 | Primary metric = mean selected quality | One pre-declared decision metric | ML_EVALUATION_PROTOCOL section 5 | Joint | PROPOSED | joint sign-off | none |
| P3C-D21 | Graph-clustered inference | Cases/folds not independent | ML_EVALUATION_PROTOCOL section 6; PR #10 manifest | Joint | PROPOSED | joint sign-off | none |
| P3C-D22 | Retrospective = exploratory only | Never presented as confirmation | PR #10 manifest; ML_SELECTOR_METHOD | Joint | APPROVED | none | none |
| P3C-D23 | Holdout freeze and opening | Freeze list, one-time opening, compromise replacement | HOLDOUT_GOVERNANCE.md | Joint | PROPOSED | joint sign-off | P3C-D24 |
| P3C-D24 | Prospective access roles | Sanjay custodian, Neha analyst, independent witness | HOLDOUT_GOVERNANCE.md section 4 | Joint | OPEN_PENDING_EXPLICIT_CONSENT | witness assignment | P3C-D23 |
| P3C-D25 | Withhold PR #10 case_decisions.csv | File stays private; described as withheld output | ML_EVALUATION_PROTOCOL section 11; Phase 3C.3 decision 2 | Neha | APPROVED | none | none |
| P3C-D26 | LF-normalised digest canonical | Raw-byte digest differs by checkout; LF matches | verified raw vs LF; Phase 3C.3 decision 3 | Neha | APPROVED | none | none |
| P3C-D27 | Merge PR #10 | Not allowed in this phase; stays draft | task constraints; PR status | Joint | BLOCKED | blocked by phase constraint | none |
| P3C-D28 | Sign-flip settings | 1,000,000 permutations, seed 20271213, two-sided, plus-one, Holm | ML_EVALUATION_PROTOCOL section 6 | Joint | PROPOSED | joint sign-off | none |
| P3C-D29 | dataset_version in prospective raw results | Historical CSVs never rewritten; new runs need version | RESOURCE_ACCOUNTING_CONTRACT section 6; Phase 3C.3 decision 4 | Sanjay | APPROVED | none | none |
| P3C-D30 | Canonical package digest policy | LF-normalised SHA-256; checksums no self-entry; external metadata | Phase 3C.6 addendum | Joint | PROPOSED | joint sign-off | none |
| P3C-D31 | Raw quality input one row per attempt | First successful attempt by attempt_order; retry never chosen for quality | Phase 3C.6 addendum | Joint | PROPOSED | joint sign-off | none |
| P3C-D32 | Quality aggregation and cost separation | Arithmetic mean over 3 seeds only when all 3 exist; cost validates N1/N2 parent-N0 | Phase 3C.6 addendum | Joint | PROPOSED | joint sign-off | none |
| P3C-D33 | Graph completeness rule | All 108 quality cells + 30 decisions; <24 graphs = descriptive only | Phase 3C.6 addendum | Joint | PROPOSED | joint sign-off | none |

Counts: APPROVED 9, PROPOSED 21, BLOCKED 2, OPEN 1. TOTAL 33.

## 2. Witness governance (P3C-D24)

Status: OPEN_PENDING_EXPLICIT_CONSENT. Not closed by this package.

Requirements (from HOLDOUT_GOVERNANCE.md section 4):
- Role: Reviewer / witness.
- Rights before opening: may verify hashes and the opening record.
- Rights after opening: same.
- Required to sign opening_record.json (custodian + independent witness) before
  any outcome value is read.

Required qualifications and independence (documented):
- Independent of data custodian (Sanjay) and ML analyst (Neha).
- Must be able to verify hashes and opening record.
- Must not be a party to outcome generation.

Consent requirements:
- Explicit consent to serve as witness.
- Signed opening record with date/time UTC, operator, witness, all freeze hashes,
  code commit, source_tree_hash, prospective file/ledger hash, and
  freeze-unchanged statement.

Missing evidence:
- No witness assigned (HOLDOUT_GOVERNANCE.md lists "not assigned (OPEN)").
- No consent record exists.
- No signed opening record exists.

Dependencies:
- P3C-D23 (holdout freeze and opening) must be approved first.

No witness identity is invented or assigned by this package.

## 3. Approval matrix

### Before prospective execution
- Approval of prospective execution authorization (separate from this package).
- P3C-D11 (seed plan B) approval (currently PROPOSED).
- P3C-D02, D04, D05, D06, D07, D08 (population and graph spec) approval.
- P3C-D16, D17 (cost and ledger) approval.
- P3C-D18, D20, D21 (methods and inference) approval.
- P3C-D28 (sign-flip settings) approval.
- P3C-D30-D33 (package and pipeline) approval.
- Freeze list completion (HOLDOUT_GOVERNANCE.md section 2, 16 items).

### Before holdout opening
- All items in "before prospective execution".
- P3C-D23 approval.
- P3C-D24 resolution (witness assigned with consent).
- Signed opening record.
- Hash verification before and after opening.

### Before final evaluation
- All items in "before holdout opening".
- P3C-D20 (primary metric) approval.
- P3C-D21 (graph-clustered inference) approval.
- P3C-D22 (retrospective exploratory only) already APPROVED.
- Confirmatory threshold check (>=24 complete graphs).

## 4. Freeze audit preparation

Git commit requirements:
- Implementation commit recorded: 62fbd4ce0b8ad8da1b7978283e0f766868b4b067.
- Model-generation commit: d47d78f0649b1c09228c2c014654c0ce34dc22a4.
- Frozen baseline: 44c26ad (baseline tag 85dff43).
- Delivery HEAD: 63875eb2b05603d90436011c4618f8e659486ba6 (Phase 3C.6).
- Source tree hash recorded in provenance.

SHA-256 evidence:
- Canonical digest = SHA-256 of LF-normalised bytes.
- Raw SHA-256 for binary files (ZIP, bundle).
- Artifact manifest: 42 artifacts.
- Checksum manifest: 25 entries, no self-entry.
- Phase 3C.7 review package: SHA256SUMS.txt (28 entries).

Dataset and configuration freeze:
- Graph manifest: 30 graphs G0101-G0130, hashed.
- Seed manifest: 90 rows, seeds 1000/1001/1002.
- Experiment config hash from src/provenance.py.
- 12 canonical configurations (src/configurations.py).
- 80 executions per N0 run, 256/512 shots per circuit.

Model and prediction freeze:
- 5 models (M1-M5), predictions M1-M5 selections, M3/M4/M5 predictions.
- Hashes recorded in ARTIFACT_MANIFEST.json.

Analysis reproducibility:
- src/prospective.py 12-stage pipeline.
- src/prospective_writer.py (Phase 3C.7).
- Deterministic serialization verified (identical bytes on repeat write).
- Python 3.12.10, pinned package versions.

Historical artifact preservation:
- 44c26ad baseline untouched.
- PR #10 not modified (P3C-D27 BLOCKED).
- case_decisions.csv not tracked or published.
- Historical raw CSVs read-only.

## 5. Current status

- Implementation complete (Phase 3C.6 + 3C.7).
- Tests: 112 passed.
- NO-GO for prospective execution and holdout opening (witness unassigned, 17 decisions PROPOSED).
- This package documents governance state only; it does not resolve any decision.

## 6. D31 retry semantics (pending policy clarification)

Current D31 wording (Phase 3C.6 addendum): "Raw quality input one row per
attempt; First successful attempt by attempt_order; retry never chosen for
quality."

Inspected implementation (src/prospective.py::resolve_attempts):
- Execution success = run_status == "success" (derived_success must agree
  with the success flag).
- Attempts are ordered by attempt_order (1 = initial, 2 = retry), ascending.
- Retry is represented by attempt_order == 2 within the same candidate cell
  (graph, config, noise, seed). MAX_ATTEMPTS = 2.
- The quality value supplied is the quality of the first successful attempt
  by attempt_order. A retry that is the first (or only) successful attempt
  DOES supply the quality value.
- Later attempts cannot replace an earlier successful attempt. Only the first
  success by attempt_order is used; retries are never selected for higher
  quality.

Contradiction identified:
"first successful attempt" implies a retry can be the selected attempt when
attempt 1 fails. "retry is never chosen for quality" implies no retry ever
supplies quality. These two statements conflict when attempt 1 fails and
attempt 2 succeeds.

Proposed precise replacement wording (NOT approved; policy decision OPEN):
"Raw quality input: one row per attempt. The resolved attempt for a cell is
the first successful attempt in ascending attempt_order. A later attempt is
never selected because it has a better quality value. If attempt 1 succeeds,
its quality is used and any retry is ignored. If attempt 1 fails and attempt 2
succeeds, attempt 2 is the resolved attempt and supplies the quality value.
If no attempt succeeds, the cell is missing."

Unresolved policy decision: OPEN/PENDING (D31). No approval granted here.

## 7. Witness sequencing (P3C-D24)

Separate authorizations:
A. Prospective execution authorization: permits generating and storing
   prospective outcomes under the freeze and storage rules.
B. Holdout-opening authorization: permits reading outcome values for analysis.

Witness consent requirement:
- Witness consent is required before holdout opening (signed
  opening_record.json by custodian + independent witness).
- Witness consent is NOT required before prospective execution, but
  execution still requires its own authorization and freeze completion.
- P3C-D24 remains OPEN_PENDING_EXPLICIT_CONSENT until explicit consent and
  signed evidence exist. No witness identity is invented or assigned.
