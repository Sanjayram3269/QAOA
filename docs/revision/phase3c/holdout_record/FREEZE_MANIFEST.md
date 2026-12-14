# Phase 3C - Freeze Manifest (Pre-Outcome Artifact Freeze)

Status: PRE-OUTCOME FREEZE - AWAITING JOINT SIGN-OFF. No prospective outcome exists.

Source commit: 8ae0a19f5953f50ad45da48e4e1e059bdf6f0261
Parent commit: 3841a26bc7decf6a6677d0d53b51b01c2bca7573
Frozen baseline: 44c26ad (not modified)
Branch: revision/nqcomp-2027
Dataset version: nqcomp-2027-v1
Provenance schema version: 2.0
Experiment config hash: 08324b9159ef74384a30f725ecd7d98dbbc64e7c010914f5eaa8dcf5fc06504e
Source tree hash: f44bb0fc064c74f74ae570e3259774d745e0a0ea038eafb93dab6921294790bf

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
M2 rule: 258d71c433a9f7e89a6d200e8fc956301e09bb867e967161343ad1417044ad07
M3 nearest neighbor: 54d5e69a10d20ade307a063ddeafcea896721721d628092039259610ff7ed553
M4 extra trees: 46c6bef3c1a564dd5228b92fd9e564d610269476ec668c6c4a9e38e7c8eb3a80
M5 pairwise logistic: fabb1bf144a2ec09f9d9b6af5051f04b20880e51e0fe5df69b016035f8445050

## 4. Prediction artifacts (GENERATED_AND_HASHED)

M1 selections: 0559f8859a63adf2fb77a96d1bbfad3d57b99bf08a5f976483e4bc279e497f57
M2 selections: ff998b88bc3b693575fb35f99e56577f7cf80a6b319c98e1c829563a35be3d52
M3 predictions: 5eddf6bad76e2b4c5a36d011e8f6a0b26c8dafc9092a1864c0dd6e9d04d16806
M3 selections: 401838d0a7038a72f7e881a9b9de931ac9b2746479fa16867fa1f714091188fa
M4 predictions: 8410c661f11cc79996414647634f878b6a5a4055e0c0d18268571e3669993800
M4 selections: 4bcb7b7e670cdeb85d160900ac852c6bf486563b715edec69577c1612502a964
M5 predictions: 560961bcf7bcf7f64683d213efbe0de00a9947c5834df0d0d71de29876afd622
M5 selections: a1c49331eb6f244af3f7ffc76757281561d7ac02b356192b6fdd6b33816de061

## 5. Historical training provenance

Training corpus: all 100 historical graphs G0001-G0100.
Training data file: data/ml/splits/ml_performance_common.csv
Training data sha256: d3ca3cceac8e30539e127039ce863aab90dc8cee46a667c3c66c50ca2341361b
Historical graph IDs sha256: 70cf4954c5f25c869855cc36458cc8b06a5e5a8c23e7a7b21229cdf0f1769f00
Historical graph count: 100
Old historical train/validation/test partitions were used for the original
historical evaluation. For the new prospective evaluation, the complete
historical dataset is the training corpus. Prospective graphs G0101-G0130 are
separate and have no prospective outcomes available during fitting. No
prospective outcomes, labels or case-level decisions enter training, model
selection or prediction. The approved model-fitting procedure (protocol
section 7) permits this final refit on all historical graphs.

## 6. Source commit and environment (VERIFIED_EXISTING)

Source commit: 8ae0a19f5953f50ad45da48e4e1e059bdf6f0261
Source tree hash: f44bb0fc064c74f74ae570e3259774d745e0a0ea038eafb93dab6921294790bf
Parent commit: 3841a26bc7decf6a6677d0d53b51b01c2bca7573

No prospective outcome has been generated. The holdout remains closed.
PR #10 remains unchanged.
