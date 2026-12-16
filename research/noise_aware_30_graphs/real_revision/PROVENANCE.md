# Noise-aware 30-graph measured release provenance

Release date: 16 December 2026 (India time). This independent analysis uses
historical-family graph IDs. It is not the sealed Phase 3C prospective holdout.

## Frozen experimental inputs

- Design: `real_revision/outputs/design.json`, SHA-256
  `08713edf6ad9260c4f073be1a1f76823ed9251e608f53fc7b891cc31bb4ec930`.
- Raw measured records: `real_revision/outputs/measured_runs.jsonl`, SHA-256
  `0bec439fd5751a7f2ea90c5eaf174c962bc1357f1a58cfa3b5a98b2b242afcb7`.
- QAOA source baseline: `c09c5deceae4967a5915b6602148135d8ee58c6c`.
- Graph-grouped selector source baseline:
  `f0deeacdbb68f398514b518881b5cc4d5b10e35c`.
- The design records the exact hashes of `src/qaoa.py`, `src/noise.py`, and
  `data/graphs/master_graph_manifest.csv`; the final audit verifies them.

## Recorded environment and commands

Python 3.12; qiskit 2.6.3; qiskit-aer 0.18.4; scipy 1.17.0;
scikit-learn 1.8.0; pandas 2.2.3; numpy 2.3.5; networkx 3.7; pytest 9.2.0.
`qaoa-revision/requirements.txt` lists compatible lower bounds. Install
the recorded versions for closer reproduction. From the unpacked handoff
root run:

```sh
python3 real_revision/audit_final.py
python3 real_revision/analyze_measured.py
python3 -m pytest -q qaoa-pairwise/tests
python3 -m pytest -q qaoa-revision/tests
```

The matrix execution itself was performed by `real_revision/run_noise_aware.py`.
It is resumable and skips recorded successful logical keys. **Do not rerun**
the physical cells in an already complete dataset. The analysis only needs
the recorded JSONL, design, source, and graph manifest.

## Validation

The final read-only audit passed for 3,240 unique in-design successful cells,
30 complete graphs, correct shot/circuit accounting, matching frozen source
hashes, and 15 graph-disjoint folds. The grouped-ML test suite passed 30/30;
the QAOA-repository test suite passed 21/21. The generated analysis records
input hashes and all fold assignments/provenance.

## Limitations and exclusions

The 30 graph IDs are from a previously studied population. Repeated
graph-grouped CV is retrospective; its fold outcomes are not independent
prospective confirmation. These data must not be pooled with the separate
submitted 100-graph/two-seed results or the prospective Phase 3C study.
No hardware was used. Selection costs report executed circuits and shots
for the chosen run and exclude the offline cost of generating the training
corpus. No serialized model is supplied: the five selectors are refit from
training graphs within each fold. Case-level historical decisions remain
private and are not in this release. Main and PR #10 are not modified.
