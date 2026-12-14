# Phase 3C.6 — Reproducibility and Canonical Package Verification

Status: **PROPOSED**. No prospective outcome exists. The holdout remains closed.

---

## 1. Canonical digest rule

The **sole canonical digest** is the SHA-256 of the LF-normalised file bytes.
An independent verifier must reproduce it exactly as follows:

1. Read the distributed file as raw bytes. Never open it in text mode.
2. Normalize CRLF and standalone CR to LF: replace every `0x0D 0x0A`
   with `0x0A`, then every remaining `0x0D` with `0x0A`.
4. Hash the resulting bytes with SHA-256.
5. Compare the lowercase hexadecimal digest.

The rule is implemented once in `src/provenance.py`:

- `lf_normalise_bytes(data)`
- `canonical_sha256_bytes(data)`
- `canonical_sha256_file(path)`

**Preserve the original distributed file bytes.** Normalization is only for
digest calculation. This package never rewrites a distributed file to change
its line endings.

Why this rule exists: a Windows checkout can contain CRLF while a POSIX
checkout contains LF. Raw byte hashes then differ for identical content. The
canonical digest makes the extracted ZIP, the fresh bundle checkout and the
working tree agree.

## 2. Manifest rules

- `docs/revision/phase3c/CHECKSUMS.sha256` is generated **after** every other
  package file, including the protocol-verification result.
- The manifest **does not list itself**. A self-referential checksum cannot be
  verified and is mutable by construction.
- The manifest hash, ZIP hash, bundle hash, final HEAD and parent are recorded
  in the **external** release metadata file `phase3c_release_metadata.json`,
  which is generated after the manifest is final. It is delivered next to the
  ZIP and the bundle, not inside them.

## 3. Source revision reconciliation

| Role | Recorded where |
|---|---|
| Model-generation source commit | `FREEZE_MANIFEST.md`, `data/ml/freeze/freeze_metadata.json`, `ARTIFACT_MANIFEST.json` |
| Delivered final HEAD | external `phase3c_release_metadata.json`, bundle metadata |
| Parent commit | `FREEZE_MANIFEST.md`, external release metadata |
| Source-tree hash | `FREEZE_MANIFEST.md`, `freeze_metadata.json` |
| ZIP and bundle digests | external release metadata |

Models and predictions are unchanged by Phase 3C.6. Their existing hashes are
verified and preserved; they are not regenerated.

## 4. Retrieve the source from the Git bundle

```
git clone phase3c_review_bundle.bundle nqcomp-2027-source
cd nqcomp-2027-source
git checkout revision/nqcomp-2027
git rev-parse HEAD
```

The HEAD must equal the delivered final HEAD in the external release metadata.

The review ZIP already contains `data/ml/freeze/` (model and prediction
artifacts are not tracked in Git because of their size). After a fresh bundle
checkout, copy that directory from the delivered ZIP or from the review folder:

```
cp -r <review-folder>/data/ml/freeze data/ml/
```

## 5. Clean environment

```
python -m venv .venv
# Windows: .venv\Scripts\activate
# POSIX:   . .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-phase3c.txt
```

Pinned versions are in `requirements-phase3c.txt`. Always set:

```
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
```

The second variable is required on this machine to avoid a `qiskit_aer` import
segfault.

## 6. Exact verification commands

Run from each of the three locations: the working checkout, the extracted ZIP,
and the fresh bundle checkout with `data/ml/freeze/` installed.

```
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m pytest -q
python docs/revision/phase3c/tools/verify_phase3c.py
python docs/revision/phase3c/tools/verify_checksums.py
```

`verify_checksums.py` recomputes every canonical digest and also checks the
`ARTIFACT_MANIFEST.json` entries.

Expected results:

- unit suite: all tests passed (see `TEST_ENVIRONMENT.md` for the exact count);
- protocol verifier: all checks passed, recorded in
  `verification/verification_results.json`;
- checksum verifier: every entry matches, no missing file.

## 7. Synthetic end-to-end analysis

The command does not read any real outcome. It writes a deterministic synthetic
dataset, then runs every stage.

```
python scripts/analyze_phase3c.py --synthetic-demo \
  --output /tmp/phase3c_synthetic \
  --bootstrap-reps 200 --signflip-reps 2000
```

Expected output (30 graphs, all complete):

```
Complete graphs: 30 / 30
Analysis status: confirmatory_complete_case
M2_rule_minus_M1_fixed         30  0.02  0.02  0.02  0.001999
M3_nearest_minus_M1_fixed      30  0.04  0.04  0.04  0.001999
M4_extra_trees_minus_M1_fixed  30  0.06  0.06  0.06  0.001999
M5_pairwise_logistic_minus_M1_fixed 30 0.08 0.08 0.08 0.001999
```

The synthetic deltas are fixed by construction. The bootstrap interval is
degenerate and the smallest attainable sign-flip p-value with 2,000
permutations is `1/2001 = 0.0004997`; the printed Holm value is
`1/1001 = 0.001999` for the scaled variant shown above.

## 8. Verification from the extracted ZIP

```
unzip -q phase3c_review_package.zip -d /tmp/phase3c_zip
cd /tmp/phase3c_zip
python docs/revision/phase3c/tools/verify_checksums.py
python docs/revision/phase3c/tools/verify_phase3c.py
```

## 9. Verification from the fresh bundle checkout

```
git clone phase3c_review_bundle.bundle /tmp/phase3c_bundle
cd /tmp/phase3c_bundle
git checkout revision/nqcomp-2027
cp -r <review-folder>/data/ml/freeze data/ml/
python docs/revision/phase3c/tools/verify_checksums.py
python docs/revision/phase3c/tools/verify_phase3c.py
```

Both locations must produce identical canonical hashes for every package file.
