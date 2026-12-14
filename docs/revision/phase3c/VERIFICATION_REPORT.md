# Phase 3C — Verification Report

## Phase 3C.6 update (canonical package and seed-level pipeline)

- Canonical digest rule: SHA-256 of LF-normalised bytes; original bytes are
  preserved. See `REPRODUCIBILITY.md`.
- Checksum manifest: 25 package entries, no self-referential entry, plus 42
  artifacts in `ARTIFACT_MANIFEST.json`.
- Protocol verifier: 94/94 checks pass.
- Full unit suite: 90 passed, 0 failed.
- Model-generation source commit: `d47d78f`; delivered HEAD and parent are in
  the external release metadata.
- No prospective outcome, holdout access or QAOA execution occurred.

## Phase 3C.1 update (Neha review corrections)

- Unit test suite: 43 passed, 0 failed (with `OMP_NUM_THREADS=1`).
- Graph feature tests: updated to use manifest edge lists; shifted-graph case added.
- Ledger schema tests: 36 columns; all ledger tests pass.
- Seed-plan arithmetic: verified by `verify_phase3c.py` (60/60).
- Statistical configuration validation: Monte Carlo settings documented as PROPOSED.
- Manifest schema checks: 30 rows, IDs G0101–G0130, unique hashes.
- Checksum verification: 20/20 OK.
- Package-content audit: ZIP contains 22 files; no private case-level or prospective outcome files.
- Review ZIP: `phase3c_review_package.zip`, SHA-256 `c717be2b41a4fd5ebf2b9ce6c6933d8490343d17f0eb15a0699dae021d16725e`.

Date: 2026-12-14
Repository: `C:/Users/SANJAYRAM/QAOA-revision-2027`
Branch: `revision/nqcomp-2027`
Source revision: `127b0f5`
Frozen baseline: `44c26ad` (not modified)
Python: `3.12.10` (project venv), networkx `3.6.1`, pandas `3.0.5`

Scope: protocol-level checks only. No QAOA run, no historical data change, no
prospective outcome.

---

## 1. Result

**94 of 94 checks pass.** Full machine-readable output:
`verification/verification_results.json`.

Command:

```bash
python docs/revision/phase3c/tools/verify_phase3c.py
```

The verifier is dependency-free. It contains a small JSON Schema subset
validator and applies the two committed schema files to the two manifests.

## 2. Checks by group

| Group | Checks | Result |
|---|---:|---|
| Manifest schema validity (graph, seed) | 2 | pass |
| Population arithmetic | 6 | pass |
| Graph IDs, hashes, seeds, edges, connectivity, degrees, duplicates | 9 | pass |
| Seed plan arithmetic and replicate indexing | 12 | pass |
| Resource formulas and ledger columns | 4 | pass |
| ML consistency with committed code | 7 | pass |
| Holdout separation and governance content | 5 | pass |
| Document cross-references | 13 | pass |
| Checksums | 2 | pass |
| Canonical digest documentation | 2 | pass |
| Artifact manifest and hashes | 4 | pass |
| Seed-level quality pipeline contract | 8 | pass |
| Analysis entry-point stages | 6 | pass |
| Manifest self-reference and coverage | 3 | pass |
| **total** | **94** | **pass** |

## 3. Key computed values

| Quantity | Value |
|---|---:|
| Graphs in manifest | 30 |
| Familiar / shifted | 20 / 10 |
| Graphs per size | 6 |
| Unique graph hashes | 30 |
| Duplicate hashes against G0001–G0100 | 0 |
| Disconnected graphs | 0 |
| Rows, plan B (3 seeds) | 3,240 |
| Executions upper bound, plan B | 88,560 |
| Shots upper bound, plan B | 34,007,040 |
| Executions upper bound, plan A | 177,120 |
| Shots upper bound, plan A | 68,014,080 |
| Executions upper bound, plan C | 59,040 |
| Shots upper bound, plan C | 22,671,360 |
| Extra executions, 1 seed on old 100 | 98,400 |
| Extra executions, 4 seeds on old 100 | 393,600 |
| Empirical executions, plan B | 68,569 |
| Empirical executions, plan A | 137,138 |
| Historical executions | 152,375 |
| Historical shots | 58,619,136 |
| Mean N0 executions per historical row | 61.4896 |
| Mean N0 shots per historical row | 23,656.6 |
| N0 allocated cost per unit (upper bound) | 10,240 shots |
| N1 allocated cost per unit (upper bound) | 10,624 shots |
| N2 allocated cost per unit (upper bound) | 10,624 shots |
| Total cost per unit (upper bound) | 31,488 shots |
| Marginal cost per unit (upper bound) | 768 shots |

## 4. Manifest checksums

| File | SHA-256 |
|---|---|
| `graphs/prospective_graph_manifest.csv` | `95e29cddaff28f52b509f869244190aff300015609843851fa0625a3028aac79` |
| `graphs/prospective_graph_manifest.sha256` | matches the value above |

`CHECKSUMS.sha256` lists the canonical SHA-256 of every package file except
itself. It does list `verification/verification_results.json`; that file is
deterministic once the protocol checks stabilise.

Verify all entries with the canonical (LF-normalised) verifier. Do not use a
raw-byte `sha256sum -c` on a Windows checkout:

```bash
python docs/revision/phase3c/tools/verify_checksums.py
```

## 5. Graph population evidence

- 30 rows; IDs G0101–G0130 in order, no gaps, no duplicates.
- 20 familiar: 2 per family–size cell, 10 cells.
- 10 shifted: 1 per family–size cell, 10 cells.
- 6 graphs at each of 10, 12, 15, 18, 20 nodes.
- Every edge list parses, has no duplicate edges, and matches `num_edges`.
- Every `graph_hash` recomputes from the edge list.
- Every graph is connected.
- Every random-regular graph has the declared degree.
- No hash matches any of the 100 frozen graphs, which were rebuilt from
  `data/graphs/master_graph_manifest.csv` (read only).

Seed skips: none. All 30 graphs use the first candidate seed from the plan, so
`graph_seed = 30000 + offset` for every row. This is checked directly.

## 6. Seed plan evidence

- Seed manifest has 90 assignments: 30 prospective graphs × seeds 1000, 1001,
  1002. These are planned assignments, not executed experiments.
- Replicate mapping: 1000 → 0, 1001 → 1, 1002 → 2.
- Replicate index equals the rank of the seed in sorted order for every row.
- Master seed is 2027 everywhere.
- The eight namespaces are recorded and match `src/reproducibility.py`.
- Plan B rows, executions and shots match the formulas in
  `SEED_COVERAGE_PLAN.md`.
- The empirical estimate is reproduced from the committed CSVs.

## 7. Resource and ML consistency

- Amortized cost allocation (S0 = 30,720; S1 = 384; S2 = 384):
  N0 = 10,240, N1 = 10,624, N2 = 10,624; total = 31,488.
- Conservation check: 10,240 + 10,624 + 10,624 = 31,488 = S0 + S1 + S2.
  No N0 cost is counted twice.
- Marginal cost is smaller than total cost.
- All 36 ledger columns named in `RESOURCE_ACCOUNTING_CONTRACT.md` exist in
  `src/ledger.py`.
- The configuration registry still has 3 depths × 2 optimizers × 2 shot values.
- The ML protocol names the four implemented helper methods
  (`fixed_choices`, `rule_choices`, `nearest_choices`, `make_model`).
- Both documents state that B256/B512 are per-circuit limits.
- The protocol keeps retrospective and prospective work separate.

## 8. Holdout separation

- `data/prospective/` does not exist. No prospective file was created.
- `data/results/` was not opened for writing. The verifier only read the two
  raw CSVs to compute planning means.
- The governance document covers the freeze list, one-time opening, access
  roles and the compromise procedure.

## 9. What was not checked

| Item | Reason |
|---|---|
| `validate_ledger` and `validate_provenance` on real new data | No new ledger exists; running them needs an execution |
| Full JSON Schema semantics | No `jsonschema` package in the venv; the verifier implements the subset the two schemas use (type, enum, const, pattern, bounds, required, additionalProperties, items, count) |
| Reconstruction of each graph from its seed under a different networkx version | Only networkx 3.6.1 is installed; the manifest stays authoritative |
| Prospective outcome correctness | No outcome exists, by design |
| PR #10 execution | Only static reading of the branch; PR tests were not run |
| Paper table consistency | Out of scope for Phase 3C |

## 10. PR #10 audit summary

Verified against head `5d55c99`:

| Earlier finding | State |
|---|---|
| Missing `case_decisions.csv` | PARTIAL — manifest still lists it; file still withheld |
| Line-ending-sensitive digest | PARTIAL — LF hash is sound and verified; the raw field is not portable |
| No 100-graph assertion | FIXED at the entry point; library validator still weak |
| Negative regret clipped | FIXED |
| Fold/seed provenance incomplete | FIXED |
| 200 vs 500 trees unrecorded | FIXED |

Five further inconsistencies are listed in `ML_EVALUATION_PROTOCOL.md` §11.

## 11. Files in this package

```
docs/revision/phase3c/
  PHASE3C_JOINT_PROTOCOL.md
  GRAPH_POPULATION_SPEC.md
  SEED_COVERAGE_PLAN.md
  RESOURCE_ACCOUNTING_CONTRACT.md
  ML_EVALUATION_PROTOCOL.md
  HOLDOUT_GOVERNANCE.md
  DECISION_REGISTER.md
  NEHA_RESPONSE.md
  VERIFICATION_REPORT.md
  CHECKSUMS.sha256
  schemas/graph_manifest.schema.json
  schemas/seed_manifest.schema.json
  graphs/prospective_graph_manifest.csv
  graphs/prospective_graph_manifest.sha256
  seeds/seed_manifest.csv
  verification/verification_results.json
  tools/generate_graph_manifest.py
  tools/verify_phase3c.py
  tools/build_checksums.py
```
