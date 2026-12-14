# Phase 3C.6 — Test Environment and Reproducibility

## Source revision

- Repository: `C:/Users/SANJAYRAM/QAOA-revision-2027`
- Branch: `revision/nqcomp-2027`
- Model-generation source commit: `d47d78f0649b1c09228c2c014654c0ce34dc22a4`
- Delivered HEAD and parent: recorded in the external
  `phase3c_release_metadata.json` (a committed file cannot contain its own hash)
- Frozen baseline: `44c26ad` (unchanged)

## Environment

- OS: Windows 11
- Python: 3.12.10
- numpy: 2.5.5
- pandas: 3.0.5
- scipy: 1.17.1
- networkx: 3.6.1
- scikit-learn: 1.9.1
- pytest: 8.4.2
- qiskit: 2.5.2
- qiskit-aer: 0.17.2

Pinned install:

```
python -m pip install -r requirements-phase3c.txt
```

## Environment variables

Always run with:

```
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
```

Without these values, `qiskit_aer` can segfault on import on this machine.

## Exact commands

Full unit suite:

```
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m pytest -q
```

Protocol verifier:

```
python docs/revision/phase3c/tools/verify_phase3c.py
```

Canonical checksum verifier:

```
python docs/revision/phase3c/tools/verify_checksums.py
```

Synthetic end-to-end analysis:

```
python scripts/analyze_phase3c.py --synthetic-demo \
  --output /tmp/phase3c_synthetic \
  --bootstrap-reps 200 --signflip-reps 2000
```

Rebuild the checksum manifest after any package edit:

```
python docs/revision/phase3c/tools/verify_phase3c.py
python docs/revision/phase3c/tools/build_checksums.py
```

Regenerate the freeze manifest and artifact manifest (only when the recorded
source revision changes):

```
python scripts/write_freeze_manifest.py --source-commit <sha>
python scripts/build_artifact_manifest.py --model-generation-commit <sha>
```

## Expected results

- Full unit suite: 90 passed, 0 failed.
- Phase 3C verifier: all checks pass (count recorded in
  `verification/verification_results.json`).
- Canonical checksum verifier: every package entry and every artifact matches.
- Synthetic analysis: 30/30 complete graphs, known paired differences
  0.02 / 0.04 / 0.06 / 0.08.

## Notes

- No QAOA execution, prospective outcome generation, or holdout access was
  performed by this package.
- Model and prediction artifacts are unchanged. Their existing hashes are
  verified and preserved; Phase 3C.6 reconciles the recorded hashes with the
  delivered bytes.
- The Git bundle contains the full history. The ZIP also contains
  `data/ml/freeze/`, which is not tracked in Git because of size.
