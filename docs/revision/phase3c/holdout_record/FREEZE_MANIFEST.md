# Phase 3C - Freeze Manifest (Pre-Outcome Artifact Freeze)

Status: PRE-OUTCOME FREEZE - AWAITING JOINT SIGN-OFF. No prospective outcome exists.

Source commit: 3841a26bc7decf6a6677d0d53b51b01c2bca7573
Parent commit: 127b0f564e3217f0583bb318b246d91751d35f0b
Frozen baseline: 44c26ad (not modified)
Branch: revision/nqcomp-2027
Dataset version: nqcomp-2027-v1
Provenance schema version: 2.0
Experiment config hash: 08324b9159ef74384a30f725ecd7d98dbbc64e7c010914f5eaa8dcf5fc06504e
Source tree hash: b5170e02371f7da6063877edfff67de64369d27804fe5d2ea98169555aa05a55

Environment:
- Python 3.12.10
- networkx 3.6.1, pandas 3.0.5, numpy 2.5.3, scipy 1.18.1
- qiskit 2.5.2, qiskit-aer 0.17.2
- OMP_NUM_THREADS=1 MKL_NUM_THREADS=1

Digest policy: LF-normalised digest is canonical. Worktree-byte digests are non-portable.

## 1. Graph and seed manifests (VERIFIED_EXISTING)

Prospective graph manifest sha256: 95e29cddaff28f52b509f869244190aff300015609843851fa0625a3028aac79
Seed manifest sha256: 18117171a3e74f31a3a319010bcfea894b3a2ee42e8e28daa4d4999c4f93c68b

## 2. Feature schema and feature-generation code (VERIFIED_EXISTING)

src/features.py sha256: 615369128ed647e07134265b76554e64ad802b52a200e45405b8eac53753e440
src/ml_selector.py sha256: aec23ffdce7c2cf7d39537bc22558b31a54968ddc1bbb4f178057f9d3cffaa46
src/ml_dataset.py sha256: 26b3dc8fd34a13674f0c26fec0e44b53dbbfa90aab5d77972c4e447f2ac75550
src/revision_ml.py sha256: b2cd5eec29783be95f419e6ea2c98ca73b9b0d8d174cfe748d6195fbc77ea801
src/revision_ranker.py sha256: 5453223482d3d234e205ac7c7abba5d64e4745c96a658682e282cf368a325fda

## 3. Trained model artifacts (GENERATED_AND_HASHED)

M1 fixed: b0f32c74a89c8c96a80575ee6e78fd0a2d5ecda036c798a4449f25de39dd71fc
M2 rule: cfb98c60643c01463368de8bc668426594f8c820a4e2e68d86ec59b43be39b9c
M3 nearest neighbor: 54d5e69a10d20ade307a063ddeafcea896721721d628092039259610ff7ed553
M4 extra trees: 46c6bef3c1a564dd5228b92fd9e564d610269476ec668c6c4a9e38e7c8eb3a80
M5 pairwise logistic: bbdcc60029d2c03f88ea5c4b1949077272b688d6d8ca24fe9b2212eca395c256

## 4. Prediction artifacts (GENERATED_AND_HASHED)

M4 predictions: 8410c661f11cc79996414647634f878b6a5a4055e0c0d18268571e3669993800
M5 predictions: 560961bcf7bcf7f64683d213efbe0de00a9947c5834df0d0d71de29876afd622

## 5. Source commit and environment (VERIFIED_EXISTING)

Source commit: 3841a26bc7decf6a6677d0d53b51b01c2bca7573
Source tree hash: b5170e02371f7da6063877edfff67de64369d27804fe5d2ea98169555aa05a55

No prospective outcome has been generated. The holdout remains closed.
PR #10 remains unchanged.
