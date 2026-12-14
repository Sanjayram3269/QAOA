# Phase 3C — Decision Register

Status values: **APPROVED** (explicit agreement or committed evidence),
**PROPOSED** (recommended, awaiting joint sign-off), **OPEN** (no decision can
be made from the available evidence), **BLOCKED** (explicitly not allowed).

A proposal is never labelled APPROVED because it looks reasonable. Evidence is
named in every row.

| ID | Decision | Rationale | Evidence | Status | Responsible |
|---|---|---|---|---|---|
| P3C-D01 | The submitted experiment, its raw CSVs, paper outputs and baseline worktree at `44c26ad` stay immutable. | Historical results must stay traceable. | `DECISIONS.md` D11; branch history; no baseline change in this worktree | APPROVED | Sanjay |
| P3C-D02 | Prospective population = 30 graphs: 20 familiar + 10 shifted. | New graphs are needed for confirmation; 20 familiar test generalisation, 10 shifted test a controlled shift. | Sanjay's proposal; PR #10 protocol proposal §1; this package | PROPOSED | Joint |
| P3C-D03 | No third graph family in this revision. | A new generator, feature handling and feasibility question would arrive at the same time as the shift. | PR #10 §1; `GRAPH_POPULATION_SPEC.md` §2 | PROPOSED | Joint |
| P3C-D04 | Shifted settings: ER p = 0.50 and RR degree 6, one-sided density increase. | Keeps both families, changes density, stays valid for all five sizes. | `GRAPH_POPULATION_SPEC.md` §2 | PROPOSED | Joint |
| P3C-D05 | IDs G0101–G0130, in the fixed order in the spec. | Continues the series without reuse; allows one-to-one joins. | `graphs/prospective_graph_manifest.csv` | PROPOSED | Sanjay |
| P3C-D06 | Graph seeds come from block 30000+; QAOA seeds stay 1000+. | Prevents cross-level seed confusion and collision with 10000–10099. | `GRAPH_POPULATION_SPEC.md` §6 | PROPOSED | Sanjay |
| P3C-D07 | Graph hash = sha256 over node count and sorted edge list, scheme v1. | Structure-only hash, independent of family labels, seeds and line endings. | `tools/generate_graph_manifest.py`; 30/30 hashes recomputed | PROPOSED | Joint |
| P3C-D08 | Reject disconnected graphs and structural duplicates of G0001–G0100. | A disconnected graph changes the MaxCut instance and may hide a broken generator. | generator + verifier checks | PROPOSED | Sanjay |
| P3C-D09 | Feature extraction must read the actual edge list and must not reconstruct from generator settings. | The current Extractor hardcodes p = 0.35 / d = 4 and is wrong for shifted graphs. | `src/ml_selector.py`; PR #10 §1 handoff warning | PROPOSED | Neha |
| P3C-D10 | The shifted indicator is omitted from predictive features where possible; if retained it is exactly 0 in training and prediction. Familiar/shifted classification is kept for reporting. | No shifted outcomes may inform encoding; avoids an untrained category and unnecessary schema complexity. | PR #10 §3 unknown-category rule; `GRAPH_POPULATION_SPEC.md` §8 | PROPOSED | Joint |
| P3C-D11 | Seed plan B: 3 seeds (1000, 1001, 1002) on the 30 prospective graphs. | Gives a first seed-variance estimate; costs 58 % of the historical run. | `SEED_COVERAGE_PLAN.md` §3, §6 | PROPOSED | Joint |
| P3C-D12 | Six-seed coverage on all 30 graphs. | 3× the rows and 2× the cost of plan B, for precision that is not the primary claim. | `SEED_COVERAGE_PLAN.md` §3 | BLOCKED | Joint |
| P3C-D13 | No additional seeds on the historical 100 graphs. | One extra seed on the old 100 costs 98,400 executions, more than plan B, and would rewrite the paper's evidence base. Jointly accepted 2026-12-14. | `SEED_COVERAGE_PLAN.md` §3; Phase 3C.3 joint decision 1 | APPROVED | Joint |
| P3C-D14 | Historical rows stay labelled historical; a new run is a new observation, never a relabelled stream. | Keeps submitted evidence identifiable. | `DECISIONS.md` D08; committed `dataset_version` and `run_id` | APPROVED | Sanjay |
| P3C-D15 | B256/B512 are per-circuit shot feasibility labels, not total cost. | N1/N2 reuse N0 angles, so total shots are not comparable across conditions. | `DECISIONS.md` D22; `ML_SELECTOR_METHOD.md` | APPROVED | Joint |
| P3C-D16 | Cost = marginal and amortized (N0 split equally over 3 conditions). | Reports shared optimizer cost without double counting. | `RESOURCE_ACCOUNTING_CONTRACT.md` §4 | PROPOSED | Joint |
| P3C-D17 | Add `noise_model_hash`, `parent_run_id`, `attempt_order`, `configuration_hash`, run timestamps and a recorded shot budget to the ledger. | Cost and provenance cannot be fully reconstructed from the earlier 29 columns. The 36-column ledger is now implemented in `src/ledger.py`. | `RESOURCE_ACCOUNTING_CONTRACT.md` §3.1, §6 | PROPOSED | Sanjay |
| P3C-D18 | Five candidate methods are frozen: fixed, rule, nearest neighbour, ExtraTrees, pairwise C=1. | Pre-registered comparison; no post-hoc method added after seeing results. | PR #10 `src/revision_ml.py`, `src/revision_ranker.py`; this package §2 | PROPOSED | Joint |
| P3C-D19 | Pairwise ranker uses C = 1 with no tuning. | Approved baseline; tuning would use outer-fold outcomes. | PR #10 `PAIRWISE_DRY_RUN.md`; Sanjay's approval | APPROVED | Joint |
| P3C-D20 | Primary metric = mean selected quality; regret, gain, accuracy, top-3, stability and seed sensitivity are secondary. | One pre-declared decision metric. | `ML_EVALUATION_PROTOCOL.md` §5 | PROPOSED | Joint |
| P3C-D21 | Inference is graph-clustered; cases and folds are not independent. | Repeated cases share graphs. | `ML_EVALUATION_PROTOCOL.md` §6; PR #10 manifest | PROPOSED | Joint |
| P3C-D22 | Retrospective results are exploratory only and are never presented as confirmation. | Test graphs were already inspected. | PR #10 manifest status; `ML_SELECTOR_METHOD.md` | APPROVED | Joint |
| P3C-D23 | Holdout freeze list, one-time opening and compromise replacement. | A single clean confirmatory shot. | `HOLDOUT_GOVERNANCE.md` | PROPOSED | Joint |
| P3C-D24 | Prospective access: Sanjay custodian, Neha analyst after opening, independent witness. | Separates data generation from analysis. Witness remains unassigned. | `HOLDOUT_GOVERNANCE.md` §4 | OPEN_PENDING_EXPLICIT_CONSENT | Joint |
| P3C-D25 | Officially withhold PR #10 `case_decisions.csv` and describe it as a withheld output in the manifest. | Disclosure risk; the file stays private. Jointly accepted 2026-12-14. | `ML_EVALUATION_PROTOCOL.md` §11 row 1; Phase 3C.3 joint decision 2 | APPROVED | Neha |
| P3C-D26 | Treat the LF-normalised digest as canonical; rename or drop `input_sha256_raw_bytes`. | The raw-byte digest differs by checkout on Windows. Jointly accepted 2026-12-14. | verified: raw `d3ca3cce…` vs recorded `615c1e0a…`, LF matches; Phase 3C.3 joint decision 3 | APPROVED | Neha |
| P3C-D27 | Merge PR #10. | Not allowed in this phase; it stays draft. | task constraints; PR status | BLOCKED | Joint |
| P3C-D28 | Monte Carlo paired sign-flip settings: 1,000,000 permutations, seed 20271213, two-sided, plus-one correction, Holm across four primary comparisons. | Tractable replacement for exhaustive 2^30 enumeration; proposed analysis settings. | `ML_EVALUATION_PROTOCOL.md` §6 | PROPOSED | Joint |
| P3C-D29 | Prospective raw results include `dataset_version`; historical CSVs are never rewritten. | Historical rows keep `schema_version` only; new runs need an explicit version. Jointly accepted 2026-12-14. | `RESOURCE_ACCOUNTING_CONTRACT.md` §6; Phase 3C.3 joint decision 4 | APPROVED | Sanjay |

## Open scientific questions

1. Is one-sided densification the right shift, or should the shift also include
   a sparser setting? No outcome evidence exists to decide this. (P3C-D04)
2. Is 3 seeds enough to separate seed variance from graph variance for the
   planned claim? Without a pilot, this cannot be answered now. (P3C-D11)
3. Are the 10 shifted graphs enough to support any subgroup statement? No. The
   protocol therefore treats that subgroup as descriptive. (P3C-D21)
4. (Resolved) The old 100 graphs receive no extra seeds. (P3C-D13 APPROVED)
5. Who is the independent witness for the holdout opening? (P3C-D24)

## Decision counts

| Status | Count |
|---|---:|
| APPROVED | 9 |
| PROPOSED | 15 |
| OPEN | 1 |
| BLOCKED | 2 |
| **total** | **27** |

## Phase 3C.6 addendum (2026-12-14)

These items respond to Neha's Phase 3C.5 review. They do not change any
scientific definition; they make the package internally consistent.

| ID | Decision | Status | Requires |
|---|---|---|---|
| P3C-D30 | The sole canonical package digest is the SHA-256 of LF-normalised bytes (CRLF and standalone CR become LF). Original distributed bytes are preserved. The checksum manifest does not list itself; its hash is recorded in an external release metadata file. | PROPOSED | Joint |
| P3C-D31 | Raw prospective quality input keeps one row per attempt with the full seed and attempt identity. A candidate cell is graph × config × seed × noise. The primary result is the first successful attempt by `attempt_order`; a retry is never chosen for better quality. | PROPOSED | Joint |
| P3C-D32 | Quality is aggregated as the arithmetic mean over the three prescribed seeds, and only when all three successful seed cells exist. Cost accounting stays separate and validates the N1/N2 parent-N0 association. | PROPOSED | Joint |
| P3C-D33 | A graph is complete only with all 108 quality cells and all 30 frozen decisions per graph. An incomplete graph is excluded from all four comparisons with a machine-readable reason. Fewer than 24 complete graphs means descriptive-only status. | PROPOSED | Joint |

Status summary for this addendum: 4 PROPOSED, 0 APPROVED. The earlier counts in
this register do not include these four items.
