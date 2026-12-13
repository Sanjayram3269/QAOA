# Phase 3C — Reproducibility Instructions

## Retrieving the source from the Git bundle

A Git bundle is included in the review package as `phase3c_review_bundle.bundle`.
It contains the latest reviewable base commit, the Phase 3C correction commit,
and all required history.

To retrieve the source:

```
git clone phase3c_review_bundle.bundle nqcomp-2027-source
cd nqcomp-2027-source
git checkout revision/nqcomp-2027
```

Or, to fetch into an existing clone:

```
git fetch /path/to/phase3c_review_bundle.bundle revision/nqcomp-2027:revision/nqcomp-2027
git checkout revision/nqcomp-2027
```

## Verifying the source revision

```
git rev-parse HEAD
git log --oneline -3
```

The HEAD should match the commit hash recorded in `TEST_ENVIRONMENT.md`.

## Reproducing the checks

1. Create a Python 3.12 virtual environment and install the project requirements
   plus pytest.
2. Set `OMP_NUM_THREADS=1` and `MKL_NUM_THREADS=1`.
3. Run the full unit suite: `python -m pytest -q`.
4. Run the Phase 3C verifier: `python docs/revision/phase3c/tools/verify_phase3c.py`.
5. Verify checksums: `sha256sum -c docs/revision/phase3c/CHECKSUMS.sha256`.

Expected: 55 tests passed; 71/71 protocol checks passed; all checksums OK.