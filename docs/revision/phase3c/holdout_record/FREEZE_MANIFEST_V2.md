# Phase 3C Incident Closure v2 - Freeze Manifest

Date: 2026-12-15
Status: PRE-OUTCOME V2 FREEZE PREPARED - PENDING INDEPENDENT VERIFICATION AND SIGNED JOINT RECORD.
Prospective execution: NO-GO. Holdout closed. No prospective outcome exists.

Branch: feature/phase3c9-incident-closure-v2
Base commit: a349f15b5af3a8b8d61763624be6e1d6618a7ef7
Final v2 commit: recorded in the external release metadata after commit.
Protocol approval record: docs/revision/phase3c/JOINT_APPROVAL_RECORD_V2.md
Dataset version: nqcomp-2027-v1
Population version: phase3c-prospective-30-v2
Excluded graph: G0101 (permanent exclusion). Replacement graph: G0131.
Digest rule: LF-normalised SHA-256. Distributed bytes preserved.

## 1. v2 graph and seed records

v2 manifest sha256: 516c4e2bd836d8df40621d28c02b42ee056448f904e3577ba25aab972d5a9ca9
v2 manifest .sha256 file sha256: 08c7e208bd43e78e107d4a256126a617b8983abbf29b622b7c12c01c6117b703
v2 rejections sha256: 7662b1099d3a6443ac7fb0c08e2a77256cbd031ad925924f561868bf12196afc
v2 seed manifest sha256: b29ae1b610b30c32a3d80c6090e6b46283e280abb2bf96b16d34695cc8d24726
v2 seed manifest .sha256 file sha256: 2fd6291cbd743951f90178599086c62c7e7bb1c2ec0de7139b583e9d14177c56
Graph IDs: G0131 plus G0102-G0130. G0101 absent.
G0131: familiar Erdos-Renyi, 10 nodes, probability 0.35, graph seed 31000.
G0131 structural hash: 3522cce60b6818dd905a9d4e892dcf681c51961ae7c6fd7d1896cf4994af90aa
G0131 edge list: 0-3;0-7;1-2;1-8;2-7;2-9;3-7;3-8;3-9;4-5;4-6;5-8;5-9;7-9;8-9
G0131 seed search: seed 31000 accepted on attempt 1; no rejected seeds.
Seeds: 1000, 1001, 1002. Replicate mapping: 1000 -> 0, 1001 -> 1, 1002 -> 2.

## 2. Unchanged v1 model artifacts reused

data/ml/freeze/models/M1_fixed.pkl sha256: e0372b69674344875b876bd347001021e713b6fd668bea0fabb9a30dd2a9a23f
data/ml/freeze/models/M1_fixed_choices.csv sha256: ebefea3a293675a90b56ffa9178e3783f1a5cdef9fe21cb3634340d9ea4a4cf8
data/ml/freeze/models/M2_rule.pkl sha256: 668e88b5c04395cff50a59e5f8e3f5dbea6c61409851bb6c2e40bd05e7365a3c
data/ml/freeze/models/M2_rule_choices.csv sha256: 3a8f7e3028d49a4940e671c2b440cdcf40bc6e82605c4b06fa0a6f5337867ba4
data/ml/freeze/models/M3_nearest_neighbor.pkl sha256: ab405cdf54a0dac9564cfd6439a97739111577bdf0545f4ff4e54e6c3f308173
data/ml/freeze/models/M4_extra_trees.pkl sha256: 8f21eb3fc6b05d45d4bfc9fd1d128336bb0c72af2316cc27ef5b4d0c19f29432
data/ml/freeze/models/M5_pairwise_logistic.pkl sha256: 4620930ad1f5d1fdd3f5900135db68de2b4564b83ccbd14f1c875ede1e089218

No model retraining or tuning occurred. No prospective outcome enters any model.

## 3. v2 feature and prediction artifacts

data/ml/freeze_v2/prospective_enhanced_features.csv sha256: ea4bc3a381d5cb748f844e09b5fb7690b2ef4e4f83588696b4369c7d20942ebf
data/ml/freeze_v2/models/M2_rule_prospective_choices.csv sha256: 7eacc45497933c5c5b32865d80535ca575ce450f02c1e13b517029a0e9d073e5
data/ml/freeze_v2/freeze_metadata.json sha256: 5f1f79419afaad834f18305d999d6bbb43594628be55442c4db27ceace6c2f14
data/ml/freeze_v2/prediction_verification_report.json sha256: ef2e0e6cc92dd7ca9514ed86a6ca4269bec9e011a2b8cbcb9c6d62342b0a9d62
data/ml/freeze_v2/predictions/M1_selections.csv sha256: 42af623ec7deb5690017791a2e42c43ec26a1d50590618542ea1e14838ff5cc6
data/ml/freeze_v2/predictions/M2_selections.csv sha256: 7eacc45497933c5c5b32865d80535ca575ce450f02c1e13b517029a0e9d073e5
data/ml/freeze_v2/predictions/M3_predictions.csv sha256: f34a6211f7c5bef5842550de711dfff6ecf8577e4b77d1799275587eb9a315e5
data/ml/freeze_v2/predictions/M3_selections.csv sha256: 3d524fdd76248e4f5b0f4b8268038323618f3282babd316cdfe45ef59c3f6fbe
data/ml/freeze_v2/predictions/M4_predictions.csv sha256: bfb8c945d961f78528b47fdbf49fd2ce2bae19403371d94abe488b8decaafbad
data/ml/freeze_v2/predictions/M4_selections.csv sha256: f9f74ffa412c5f15d6f32c2168a50935fd54cd1144fdde1502e441875d7fe6d3
data/ml/freeze_v2/predictions/M5_predictions.csv sha256: 254c9d2b1b0d9ecd1164175a25d21ed57258b9ac20fcdef693f26750c4e1be1d
data/ml/freeze_v2/predictions/M5_selections.csv sha256: 5ca0bfef6cec5cd2494cbfe478591b2e26288ca4627787db953ea162efd59023

## 4. v2 verification scripts and control documents

docs/revision/phase3c/tools/generate_graph_manifest_v2.py sha256: 684ff5f0a98600722dc93a442c089d79bbad4ee98427cf7526ed04c70a805609
docs/revision/phase3c/tools/verify_manifest_v2.py sha256: 60f3361d3e00e527e67228704155dd01ca2e4faa18a55a356e2ec3347906dcf4
docs/revision/phase3c/tools/verify_checksums_v2.py sha256: 2a3fab268f119d6b35b4ad2a61d71489feabf9165f54e6cf851603de4546c7fb
docs/revision/phase3c/tools/build_evidence_preservation_record.py sha256: 487005a7389522f4c9586b49e60dd18d7c413d1986f11bc0ca6278d6d6138fd9
docs/revision/phase3c/tools/build_closure_v2_records.py sha256: a28f9f009a5cdb19f73c8b563faf2daccdf9b6bdb8a9388378bb57b56675f293
scripts/generate_manifest_v2_predictions.py sha256: 429c7264ce69affae1a40a6fd807cdc6f4d7a539d0d5d9176298f8433e530f4e
scripts/verify_manifest_v2_predictions.py sha256: 899b0d9094e8f6835c1b8360b341180701f73f3a72eda8616db9de2c3615aabb
scripts/build_closure_v2_package.py sha256: 49d42587e4d923aa91e31e175f18dca90e193e44098090c8655cdec4c84769b4
docs/revision/phase3c/incident_closure/evidence_preservation_record.json sha256: 712e1eadb9c2eb423c17452d199c75ab489572688f14d2bd2ccb7c2edaa98240
docs/revision/phase3c/incident_closure/G0101_EXCLUSION_RECORD.json sha256: c2fb276ad152e758d28f43846d75f4693fab8676f0c76848d0c4a27d6cba6d97
docs/revision/phase3c/JOINT_APPROVAL_RECORD_V2.md sha256: bb1efa103fbd45aef9de55e099a9b79f98fb6efc4f6ade1020a82dc92e585ec2
docs/revision/phase3c/INCIDENT_CLOSURE_PROTOCOL_V2.md sha256: eeb5d8dd4072969e9e2481bfcdc647b8454680e282105e14037a1dfee79cbbd4
docs/revision/phase3c/INCIDENT_CLOSURE_DISCLOSURE.md sha256: 331b50ddf10c98aa3b4c6b8648a994effb54ffc63391bc920c498e2a7eafaf33
docs/revision/phase3c/transcripts/HISTORICAL_FINAL_HEAD_a349f15_FULL_PYTEST_TRANSCRIPT.txt sha256: 2f9c736bf15fcb65af6df161efd421764ff80c645cc70068febe2f8373a9ccb9
docs/revision/phase3c/transcripts/INCIDENT_CLOSURE_V2_FULL_PYTEST_TRANSCRIPT.txt sha256: 256b436e4cb3c023a51f4970a13449acd4bb37d49bbf52e52606bfd3fc95c817

## 5. Test correction summary

Unsafe test replaced with synthetic graph SYN0001 and fake simulator at src.qaoa._make_simulator.
Closure transcript: 154 passed, 10 warnings in 148.43s.
Closure transcript raw sha256: dfb7c0a49da66836eeb1e4c13b6ed2a3905df3b971d2740b46da04f1e7d89a72
Historical final-HEAD transcript raw sha256: 1775501cdddae398d48420f15f68a27b7e789252e150447b762883811ec721a7

## 6. Machine-readable records

Artifact manifest: docs/revision/phase3c/ARTIFACT_MANIFEST_V2.json
Checksum manifest: docs/revision/phase3c/CHECKSUMS_V2.sha256
Verification results: docs/revision/phase3c/verification/verification_results_v2.json
Manifest verifier status: 0
Prediction verifier status: 0

## 7. Missing before signed freeze

- Independent witness assignment and consent: PENDING HUMAN ACTION.
- External signed freeze record with final commit hash: PENDING HUMAN ACTION.
- Separate written execution authorization: NOT GRANTED (NO-GO).
- Prospective raw results and ledger: NOT GENERATED.
