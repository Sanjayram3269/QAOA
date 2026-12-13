# Phase 3C — Test Environment and Reproducibility

## Source revision

- Repository: `C:/Users/SANJAYRAM/QAOA-revision-2027`
- Branch: `revision/nqcomp-2027`
- HEAD: run `git rev-parse HEAD` on the checked-out revision
- Parent: `b89cc982968b3ee493612df666fdaff483f69447`
- Frozen baseline: `44c26ad` (unchanged)

After the Phase 3C.2 commit, the exact commit hash is recorded in the commit
itself and in the Git bundle. Use `git rev-parse HEAD` after cloning the bundle.

## Modified source and test files

Source:
- `src/evaluation.py`
- `src/features.py`
- `src/ledger.py`
- `src/ml_selector.py`
- `src/noise.py`
- `src/qaoa.py`
- `src/validation.py`

Tests:
- `tests/test_ml_selector.py`
- `tests/test_attempt_policy.py`
- `tests/test_complete_case_policy.py`
- `tests/test_cost_accounting.py`

Protocol package (under `docs/revision/phase3c/`): all files listed in
`CHECKSUMS.sha256`.

## Environment

- OS: Windows 11 (10.0.26300)
- Python: 3.12.10
- numpy: 2.5.3
- scipy: 1.18.1
- networkx: 3.6.1
- pandas: 3.0.5
- pytest: 9.1.1
- qiskit: 2.5.2
- qiskit-aer: 0.17.2

## Environment variables

Run tests with:

```
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
```

This avoids the qiskit_aer import segfault seen on this machine.

## Exact commands

Full unit suite:

```
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m pytest -q
```

Phase 3C verifier:

```
python docs/revision/phase3c/tools/verify_phase3c.py
```

Checksum verification:

```
cd <repo root>
sha256sum -c docs/revision/phase3c/CHECKSUMS.sha256
```

Graph manifest regeneration (not needed for verification):

```
python docs/revision/phase3c/tools/generate_graph_manifest.py
```

Checksum rebuild (after doc edits):

```
python docs/revision/phase3c/tools/build_checksums.py
```

## Expected results

- Full unit suite: 55 passed, 0 failed.
- Phase 3C verifier: 71/71 passed.
- Checksums: all entries OK.

## Notes

- No QAOA execution or prospective outcome generation was performed.
- The Git bundle `phase3c_review_bundle.bundle` contains the full history
  needed to reproduce the exact source revision. See `REPRODUCIBILITY.md`.