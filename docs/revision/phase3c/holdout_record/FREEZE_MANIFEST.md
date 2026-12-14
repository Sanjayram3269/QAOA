# Phase 3C — Freeze Manifest (Prospective Holdout)

Status: **PREPARED, NOT FROZEN**. No prospective outcome exists. No model or
prediction artifact has been generated. This manifest lists what must be frozen
before the first prospective outcome is generated. Items marked AVAILABLE are
already in the repository and hashed below. Items marked PROSPECTIVE-ONLY can
only be created during the authorised prospective workflow and must be added to
this manifest with their SHA-256 hashes before opening.

Source commit: `127b0f564e3217f0583bb318b246d91751d35f0b`
Parent commit: `b89cc982968b3ee493612df666fdaff483f69447`
Frozen baseline: `44c26ad` (not modified)
Branch: `revision/nqcomp-2027`
Dataset version: `nqcomp-2027-v1`
Provenance schema version: `2.0`
Experiment config hash: `08324b9159ef74384a30f725ecd7d98dbbc64e7c010914f5eaa8dcf5fc06504e`
Source tree hash: `442ce4dc914d2bf1e2cc123e37b6cf3d21ac380a26f989833e40567e370ba5fb`

Environment (from `TEST_ENVIRONMENT.md`):
- Python 3.12.10
- networkx 3.6.1
- pandas 3.0.5
- numpy 2.5.3
- scipy 1.18.1
- qiskit 2.5.2
- qiskit-aer 0.17.2
- Environment variables: `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`

---

## 1. Graph and seed manifests (AVAILABLE)

| Item | File | SHA-256 |
|---|---|---|
| Prospective graph manifest | `docs/revision/phase3c/graphs/prospective_graph_manifest.csv` | `95e29cddaff28f52b509f869244190aff300015609843851fa0625a3028aac79` |
| Graph manifest hash file | `docs/revision/phase3c/graphs/prospective_graph_manifest.sha256` | `fa6304d7249be212baf9bcb8ffeda42b553063d06e39ca5c8cf5fd2bd503e8db` |
| Seed assignment manifest (90 rows) | `docs/revision/phase3c/seeds/seed_manifest.csv` | `18117171a3e74f31a3a319010bcfea894b3a2ee42e8e28daa4d4999c4f93c68b` |
| Graph manifest schema | `docs/revision/phase3c/schemas/graph_manifest.schema.json` | `478d7c76c56f30c3ad3dcd153628424fcbe42f4d9088844f77b58719d40dd521` |
| Seed manifest schema | `docs/revision/phase3c/schemas/seed_manifest.schema.json` | `0abbd3a1109842b2cc89b91c793978bd862fa272e59bf436350a9e33a7caf5de` |

Graph IDs: G0101-G0130. Seeds: 1000, 1001, 1002. Replicate mapping:
1000 -> 0, 1001 -> 1, 1002 -> 2. Master seed: 2027.

## 2. Feature schema and feature-generation code (AVAILABLE)

Feature schema (frozen feature set from `GRAPH_POPULATION_SPEC.md` section 8
and `ML_EVALUATION_PROTOCOL.md` section 4):
- Structural features computed from the actual edge list.
- The shifted indicator is omitted from predictive features.
- `graph_seed` and `graph_id` are not features.

| Item | File | SHA-256 |
|---|---|---|
| Feature extraction code | `src/features.py` | `615369128ed647e07134265b76554e64ad802b52a200e45405b8eac53753e440` |
| ML selector helpers | `src/ml_selector.py` | `aec23ffdce7c2cf7d39537bc22558b31a54968ddc1bbb4f178057f9d3cffaa46` |
| ML dataset builder | `src/ml_dataset.py` | `26b3dc8fd34a13674f0c26fec0e44b53dbbfa90aab5d77972c4e447f2ac75550` |

## 3. Frozen model hyperparameters and selection procedure (AVAILABLE, definitions)

Candidate methods M1-M5 and their hyperparameters are fixed in
`ML_EVALUATION_PROTOCOL.md` section 2 and section 7. No model is chosen
using prospective results. Model artifacts themselves do not yet exist.

- Extra Trees: 500 trees, frozen feature set.
- Pairwise ranker: L2 logistic, C = 1, no intercept, 1,000 iterations,
  reverse-pair augmentation.
- Cross-validation: 5 folds, 3 repeats, RepeatedStratifiedKFold, seed 2027.

## 4. Trained model artifacts (PROSPECTIVE-ONLY)

Must be generated during the authorised prospective workflow, refit on all
historical graphs available at freeze, with fixed seeds and fixed
hyperparameters. No fitting on the 30 prospective graphs.

| Artifact | Status | SHA-256 |
|---|---|---|
| M1 fixed choices | PROSPECTIVE-ONLY | TBD |
| M2 rule choices | PROSPECTIVE-ONLY | TBD |
| M3 nearest neighbour choices | PROSPECTIVE-ONLY | TBD |
| M4 Extra Trees model | PROSPECTIVE-ONLY | TBD |
| M5 pairwise ranker model | PROSPECTIVE-ONLY | TBD |

## 5. Prediction-generation code and prediction artifact hashes (PROSPECTIVE-ONLY)

Prediction-generation code is available; prediction artifacts are not.

| Item | File / Artifact | SHA-256 |
|---|---|---|
| Prediction-generation code | `src/ml_selector.py`, `src/ml_dataset.py` | see section 2 |
| Prediction artifacts (per case) | PROSPECTIVE-ONLY | TBD |

## 6. Analysis scripts and hashes (AVAILABLE)

| Script | SHA-256 |
|---|---|
| `scripts/statistical_analysis.py` | `30eb4b1dd25981b4dc952c3ad350d6e4f91e5deec332e5129014fbea92326c19` |
| `scripts/analyze_ml_results.py` | `94287b46c818ee11b28533bc6c4f716d888ac453a51e16cf4687934055d25f70` |
| `scripts/analyze_ml_vs_fixed_paired.py` | `9bb59ba467dbb4c86842bdd6a55115f81dac83abc32a99085726b5699d700c1f` |
| `scripts/build_ml_dataset.py` | `7141b78bfe3a9b2896325570434655824081f9c23bdafca3cb8102d0722b3a5a` |
| `scripts/compare_ml_models.py` | `03f76e302a6b1aa2910436ee304519746258f2a6747bcdbd03d65e93218a9192` |
| `scripts/train_ml_selector.py` | `ed7a28b938d4cfa0ffbaa2a243de8bf64689e6ae9abd759fa1a5882275e84d6f` |
| `scripts/finalize_ml_selector.py` | `6bd6d0929f9a84e88524eb2cf7ab5cbf7c4c9f3abdc1916adc387601ca113a24` |
| `scripts/create_ml_splits.py` | `3bfb4e84e9641de6a965b4cd0e897419d88075a563120135b8b76d0138646747` |
| `scripts/train_baselines.py` | `def9e2ba3a0ecd1dcab64435c4b746f1d8a7e5ac38242ed7619706b47802c243` |
| `scripts/run_experiment.py` | `d3565330f15483292d78c15003efac23bb37f0852a7573bd53574d4085a6f01f` |
| `scripts/validate_ml_data.py` | `e9568fa8c22a33da0b80a8395ff1479c34ccee92e29ac8b46e2671b89b3fd300` |

## 7. Statistical test configuration and random seeds (AVAILABLE, definitions)

From `ML_EVALUATION_PROTOCOL.md` section 6:
- Paired differences per graph.
- Primary comparisons: M2, M3, M4, M5 each against M1, Holm across four.
- Graph-clustered bootstrap: 2,000 repetitions, seed 2027.
- Monte Carlo paired sign-flip: 1,000,000 permutations, seed 20271213,
  two-sided, plus-one correction, Holm.
- Complete-case paired graph analysis; no imputation.

Master seed: 2027. QAOA run seeds (prospective): 1000, 1001, 1002.

## 8. Experiment configuration and configuration hash (AVAILABLE)

| Item | File | SHA-256 / Hash |
|---|---|---|
| Experiment config | `config/experiment.yaml` | `821c1eb273d711157cc90ebce13a783324b6e05ec0a1f85a9a75eb0d9a1f07c2` |
| Configuration hash (code) | `src/provenance.py` `experiment_config_hash()` | `08324b9159ef74384a30f725ecd7d98dbbc64e7c010914f5eaa8dcf5fc06504e` |
| Configurations code | `src/configurations.py` | `306321e90de0b4a8fc8912441d94f8223b565a77f3e0b25fe5b1073b20fe9682` |
| QAOA implementation | `src/qaoa.py` | `d31efd52da2b083bcb67b160cc232df9010450a5cd1a118ef924200d0158c4fa` |
| Evaluation/serialization | `src/evaluation.py` | `eb5229f94144b56405b7b82e064416d4ffd5155674d9ce822c11415a31278931` |

## 9. Source commit and environment versions (AVAILABLE)

- Source commit: `127b0f564e3217f0583bb318b246d91751d35f0b`
- Source tree hash: `442ce4dc914d2bf1e2cc123e37b6cf3d21ac380a26f989833e40567e370ba5fb`
- Python: 3.12.10
- networkx 3.6.1, pandas 3.0.5, numpy 2.5.3, scipy 1.18.1
- qiskit 2.5.2, qiskit-aer 0.17.2
- Environment: `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`

## 10. Dataset and graph manifest identifiers (AVAILABLE)

- Dataset version: `nqcomp-2027-v1`
- Graph manifest: 30 graphs, G0101-G0130, sha256
  `95e29cddaff28f52b509f869244190aff300015609843851fa0625a3028aac79`
- Seed manifest: 90 assignments, sha256
  `18117171a3e74f31a3a319010bcfea894b3a2ee42e8e28daa4d4999c4f93c68b`
- Historical dataset identifiers are never changed.

## 11. Cost-accounting contract (AVAILABLE)

- `docs/revision/phase3c/RESOURCE_ACCOUNTING_CONTRACT.md`
  sha256 `7359f37f8649775537a99661f1950c6e76cdf9627033f45497760abed4a89534`
- Amortized allocation: N0 = 10,240; N1 = 10,624; N2 = 10,624; total = 31,488.
- Marginal cost = 768 shots per unit.

## 12. Ledger, provenance, and validation code (AVAILABLE)

| Item | File | SHA-256 |
|---|---|---|
| Ledger | `src/ledger.py` | `43be00a5cb3d65f86e1899f25fcee50656ad269ae1d767fd02c2113fbf247e03` |
| Provenance | `src/provenance.py` | `6070a9ded5b68fb0387ba6518b9e62383ec3be8ed164871c3073a7ae606fffd7` |
| Reproducibility | `src/reproducibility.py` | `2754d615704e8e2398bc3dcb537e9802b94057166eb7529e8cec1a8f2935857a` |
| Noise | `src/noise.py` | `3a4c7a28ef621bd6702b570350cf64f11b5d27a9caaf4e36aadc97ec53378373` |
| MaxCut | `src/maxcut.py` | `1661a43897a64a18ea5306451db7d4b6c902c70da330ecff93b7424875aae9e1` |

## 13. Protocol and governance documents (AVAILABLE)

| Document | SHA-256 |
|---|---|
| `ML_EVALUATION_PROTOCOL.md` | `e67a20ee3e4243fe448d41c3d9fe47860a0423078b2a9bb12a7a194621e0e370` |
| `HOLDOUT_GOVERNANCE.md` | `cbcee45c5f63566f67191795f3eab0cc54e1924926591e47e2f7abb1ab1c0e88` |

## 14. Provenance and reproducibility instructions

1. Verify every hash in this manifest against the repository files.
2. Record the source commit and source tree hash in the holdout record.
3. Record package versions and Python version.
4. Generate prospective outcomes only during the authorised workflow, writing to
   `data/prospective/raw/` and `data/prospective/ledger/`, with
   `dataset_version = nqcomp-2027-v1`.
5. Do not write prospective files into `data/results/`.
6. After generation, compute and publish the dataset hash before any analysis.
7. The first analysis run that reads an outcome value is the opening event.

## 15. Missing artifacts before freeze can be signed

The following are not yet available and must be created during the authorised
prospective workflow before the freeze is signed:
- Trained model artifacts (M1-M5).
- Prediction artifacts.
- Prospective raw results and ledger.
- Dataset hash for prospective outcomes.
- Signed opening record with witness.

No prospective outcome has been generated. The holdout remains closed.