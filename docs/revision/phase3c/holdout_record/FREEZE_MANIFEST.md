# Phase 3C - Freeze Manifest (Pre-Outcome Artifact Freeze)

Status: PRE-OUTCOME FREEZE - AWAITING JOINT SIGN-OFF. No prospective outcome exists.

Source commit: d10e51473dc4bea9b7961e6a64397ce53472a1a9
Source parent commit: 58b74dc7e43f1a74e0addf3bdc2959448a911417
Model-generation source commit: d47d78f0649b1c09228c2c014654c0ce34dc22a4
Delivery HEAD: recorded in external phase3c_release_metadata.json
Delivery parent: recorded in external phase3c_release_metadata.json
Frozen baseline: 44c26ad (not modified)
Branch: revision/nqcomp-2027
Dataset version: nqcomp-2027-v1
Provenance schema version: 2.0
Experiment config hash: 08324b9159ef74384a30f725ecd7d98dbbc64e7c010914f5eaa8dcf5fc06504e
Model-generation source tree hash: 2f6f27f04291e5bdd30a5cf2641fdb39ed4391b9a2ec8c18f40bdb3f0a1270e2
Delivery source tree hash: 23e86ae9dbbd3d10137c0dd796afc5a7ebcac93ab614c03d4657f3faf662c367

Environment:
- numpy 2.5.5
- pandas 3.0.5
- scipy 1.17.1
- networkx 3.6.1
- qiskit 2.5.2
- qiskit-aer 0.17.2
- Python 3.12.10
- OMP_NUM_THREADS=1 MKL_NUM_THREADS=1

Digest policy: the sole canonical digest is the SHA-256 of LF-normalised bytes. CRLF and standalone CR are normalised to LF before hashing. Distributed file bytes are preserved. See REPRODUCIBILITY.md.

## 1. Graph and seed manifests (VERIFIED_EXISTING)

Prospective graph manifest sha256: 95e29cddaff28f52b509f869244190aff300015609843851fa0625a3028aac79
Graph manifest .sha256 file sha256: fa6304d7249be212baf9bcb8ffeda42b553063d06e39ca5c8cf5fd2bd503e8db
Seed manifest sha256: 18117171a3e74f31a3a319010bcfea894b3a2ee42e8e28daa4d4999c4f93c68b
Graph IDs: G0101-G0130. Seeds: 1000, 1001, 1002.
Replicate mapping: 1000 -> 0, 1001 -> 1, 1002 -> 2. Master seed: 2027.

## 2. Feature schema and code hashes (VERIFIED_EXISTING)

Features are computed from the manifest edge list. graph_id, graph_seed and the shifted indicator are not predictive features.

src/features.py sha256: 68e6edddd0e9ceb09769aeee4a25c454c1089f4f28152c5178b954f8d91deabb
src/ml_selector.py sha256: c3a20b8d128d18f38e349dd3e213772d74bb0f09aa3703ccf18b112d51767eca
src/ml_dataset.py sha256: 3f873d597cb07ae7e505eec728181fed2682b9e12d06c5d89a24b6ccfc1411fb
src/revision_ml.py sha256: b2cd5eec29783be95f419e6ea2c98ca73b9b0d8d174cfe748d6195fbc77ea801
src/revision_ranker.py sha256: 5453223482d3d234e205ac7c7abba5d64e4745c96a658682e282cf368a325fda
src/prospective.py sha256: 54d8a027df920bccecb8482a491f00848bb51c97216bc562b42d107768dde106
src/configurations.py sha256: b73fdadb9f9b5a641b5135e3377973a5454e555cdbf8c1548b439012bd9585a9
src/provenance.py sha256: aa124a40e51d294a386e8b836f92d32034766825118201a1f857c21086478813
src/validation.py sha256: 7279baa15214344011a854a3d0d405c9cadbbffc7959ffaf16d1280e914194b5
src/ledger.py sha256: 43be00a5cb3d65f86e1899f25fcee50656ad269ae1d767fd02c2113fbf247e03
src/evaluation.py sha256: df803bc09f2eca68ad285ff582bbfea4618ff09f0e69a27f996a16a5f839ccf5
src/qaoa.py sha256: afd5318da6ec71cfe026429f1a22665b80923cf453baf2a2b2b5401e86b5cc5f
src/noise.py sha256: c55a565042f6ac881e590b33529d33152e1c7206c8880f76f374f9df4b59473c
src/maxcut.py sha256: ed7fb09c9e73b4e7c6936a26d500952f5c323a1af05dc1c6300d6c0faab2e633
src/reproducibility.py sha256: 2754d615704e8e2398bc3dcb537e9802b94057166eb7529e8cec1a8f2935857a

## 3. Trained model artifacts (GENERATED_AND_HASHED)

Refit on all 100 historical graphs G0001-G0100. No prospective outcome, label or case decision enters training.

M1_fixed.pkl: e0372b69674344875b876bd347001021e713b6fd668bea0fabb9a30dd2a9a23f
M1_fixed_choices.csv: ebefea3a293675a90b56ffa9178e3783f1a5cdef9fe21cb3634340d9ea4a4cf8
M2_rule.pkl: 668e88b5c04395cff50a59e5f8e3f5dbea6c61409851bb6c2e40bd05e7365a3c
M2_rule_choices.csv: 3a8f7e3028d49a4940e671c2b440cdcf40bc6e82605c4b06fa0a6f5337867ba4
M3_nearest_neighbor.pkl: ab405cdf54a0dac9564cfd6439a97739111577bdf0545f4ff4e54e6c3f308173
M4_extra_trees.pkl: 8f21eb3fc6b05d45d4bfc9fd1d128336bb0c72af2316cc27ef5b4d0c19f29432
M5_pairwise_logistic.pkl: 4620930ad1f5d1fdd3f5900135db68de2b4564b83ccbd14f1c875ede1e089218

## 4. Prediction artifacts (GENERATED_AND_HASHED)

M1_selections.csv: 0b93527d76b6d870c9f34aba3f6dab14552efc750353b7436c848644c9cd2050
M2_selections.csv: 27bafe7e68831347f62beaab408a582e255f4519cabaf0b26dad6f0a56ec08c1
M3_selections.csv: ef3cb66d8f7560faa9de06f4e1e45967a1a7467aaebbdd1d9a64f135445b298b
M4_selections.csv: f8f009d0ab54564c4b28b2a6a693de8313c98b8299d1a2bda535f9df79fe3741
M5_selections.csv: 0e061c3c1d3486621374339e956b690a60d68aa866f876bc29472557e3f967d6
M3_predictions.csv: 72c23a68f2d9c89410f89ce9b92fa78f6b09dbaf6025c600f0b2e9a51aab07cc
M4_predictions.csv: 486c4f2192fd263d3086b5ae3e29ba0e53032a459c4450c6ae04dc386633ef61
M5_predictions.csv: 0b942015259a5688be228f832ef8cffc03b1ff77cfd88a227dba612d6a04da33

## 5. Historical training provenance

Training corpus: all 100 historical graphs G0001-G0100.
Training data file: data/ml/splits/ml_performance_common.csv sha256: 615c1e0a77d1df6e4b48637bb4852927166f21eae7a6dacd6ec15db1ff48639b
Historical graph count: 100
The old historical partitions were used only for the original historical evaluation. The new prospective evaluation refits on the full historical corpus described in protocol section 7.

## 6. Phase 3C.6 canonical package (VERIFIED_EXISTING)

Canonical digest: LF-normalised SHA-256 (sole rule).
Canonical digest implementation: src/provenance.py (lf_normalise_bytes, canonical_sha256_bytes, canonical_sha256_file).
Machine-readable artifact manifest: docs/revision/phase3c/ARTIFACT_MANIFEST.json
Checksum manifest: docs/revision/phase3c/CHECKSUMS.sha256 (no self-referential entry).
Checksum verifier: docs/revision/phase3c/tools/verify_checksums.py
Protocol verifier: docs/revision/phase3c/tools/verify_phase3c.py
Seed-level quality contract: docs/revision/phase3c/QUALITY_PIPELINE.md sha256: 97249beb6eb1f2741e1444ea57c9aee059b33909a8f18a4be615e8a5a72f0008
Exclusion report schema: docs/revision/phase3c/EXCLUSION_REPORT_SCHEMA.json sha256: 47f660e2144ee6ec1fbd751a33e36de33bc8ada5b0b8290ee82cdba7b8b0eb5f
Analysis entry point: scripts/analyze_phase3c.py sha256: c293e91db92fed3c3ad8c2d24f602fd183d0965c67ec6166b9ee758d98878fc3
Pipeline module: src/prospective.py sha256: 54d8a027df920bccecb8482a491f00848bb51c97216bc562b42d107768dde106
Pinned environment: requirements-phase3c.txt sha256: e4b69473e707012178de9d86a301ba59affd0b86fa6e0e42c90b279327ce8527

docs/revision/phase3c/REPRODUCIBILITY.md sha256: ba0f58f7d90187e0c187e20eaeec781b0fa90bccf68bff9a607466154d4c9ec3
docs/revision/phase3c/TEST_ENVIRONMENT.md sha256: 9d56c41621c425ab33485dc9267efe946f85a6139ed1668866d789e8442a8ed1
docs/revision/phase3c/ML_EVALUATION_PROTOCOL.md sha256: e67a20ee3e4243fe448d41c3d9fe47860a0423078b2a9bb12a7a194621e0e370
docs/revision/phase3c/HOLDOUT_GOVERNANCE.md sha256: cbcee45c5f63566f67191795f3eab0cc54e1924926591e47e2f7abb1ab1c0e88
docs/revision/phase3c/RESOURCE_ACCOUNTING_CONTRACT.md sha256: 7359f37f8649775537a99661f1950c6e76cdf9627033f45497760abed4a89534
docs/revision/phase3c/EXCLUSION_REPORT_SCHEMA.json sha256: 47f660e2144ee6ec1fbd751a33e36de33bc8ada5b0b8290ee82cdba7b8b0eb5f

## 7. Missing artifacts before freeze can be signed

The following remain post-execution items:
- Prospective raw results and cost ledger: NOT_YET_GENERATED.
- Dataset hash for prospective outcomes: NOT_YET_GENERATED.
- Signed opening record with witness: NOT_YET_GENERATED.

No prospective outcome has been generated. The holdout remains closed. PR #10 remains unchanged.
