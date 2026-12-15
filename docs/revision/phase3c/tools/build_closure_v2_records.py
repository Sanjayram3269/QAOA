"""Build the v2 freeze manifest, artifact manifest, verification results and checksums.

This script does not execute QAOA and does not modify v1 files. It runs the two
v2 verifiers, checks preserved evidence hashes, and writes v2 package records.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PHASE = ROOT / "docs" / "revision" / "phase3c"
FREEZE_V1 = ROOT / "data" / "ml" / "freeze"
FREEZE_V2 = ROOT / "data" / "ml" / "freeze_v2"

FREEZE_MANIFEST = PHASE / "holdout_record" / "FREEZE_MANIFEST_V2.md"
ARTIFACT_MANIFEST = PHASE / "ARTIFACT_MANIFEST_V2.json"
VERIFICATION_RESULTS = PHASE / "verification" / "verification_results_v2.json"
CHECKSUMS = PHASE / "CHECKSUMS_V2.sha256"

V1_ARTIFACT_MANIFEST = PHASE / "ARTIFACT_MANIFEST.json"
V1_MANIFEST = PHASE / "graphs" / "prospective_graph_manifest.csv"
V1_SEED_MANIFEST = PHASE / "seeds" / "seed_manifest.csv"
V2_MANIFEST = PHASE / "graphs" / "prospective_graph_manifest_v2.csv"
V2_REJECTIONS = PHASE / "graphs" / "prospective_graph_manifest_v2_rejections.csv"
V2_SEED_MANIFEST = PHASE / "seeds" / "seed_manifest_v2.csv"
EVIDENCE_RECORD = PHASE / "incident_closure" / "evidence_preservation_record.json"

V1_MANIFEST_SHA = "95e29cddaff28f52b509f869244190aff300015609843851fa0625a3028aac79"
V1_SEED_SHA = "18117171a3e74f31a3a319010bcfea894b3a2ee42e8e28daa4d4999c4f93c68b"
OLD_TRANSCRIPT_SHA = "dcba5bfacb3ca4266c3c3a86cb521750ba6fcacae3424e01d58d68cd53ee0523"
HISTORICAL_TRANSCRIPT_SHA = "1775501cdddae398d48420f15f68a27b7e789252e150447b762883811ec721a7"
CLOSURE_TRANSCRIPT_SHA = "dfb7c0a49da66836eeb1e4c13b6ed2a3905df3b971d2740b46da04f1e7d89a72"
V2_MANIFEST_SHA = "516c4e2bd836d8df40621d28c02b42ee056448f904e3577ba25aab972d5a9ca9"


def canonical_sha(path: Path) -> str:
    digest = hashlib.sha256()
    pending_cr = False
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(1024 * 1024)
            if not chunk:
                break
            if pending_cr:
                chunk = b"\r" + chunk
                pending_cr = False
            if chunk.endswith(b"\r"):
                chunk = chunk[:-1]
                pending_cr = True
            chunk = chunk.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
            digest.update(chunk)
    if pending_cr:
        digest.update(b"\n")
    return digest.hexdigest()


def raw_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_verifier(relative: str) -> dict:
    env = dict(os.environ)
    env["OMP_NUM_THREADS"] = "1"
    env["MKL_NUM_THREADS"] = "1"
    completed = subprocess.run(
        [sys.executable, relative],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    return {
        "command": f"{sys.executable} {relative}",
        "returncode": int(completed.returncode),
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }


PRE_EXISTING_SOURCE_MISMATCHES = {
    "src/prospective.py",
    "src/evaluation.py",
    "src/qaoa.py",
}


def _canonical_sha_bytes(data: bytes) -> str:
    return hashlib.sha256(
        data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    ).hexdigest()


def verify_v1_preserved() -> dict:
    failures: list[str] = []
    pre_existing: list[dict] = []
    if raw_sha(V1_MANIFEST) != V1_MANIFEST_SHA:
        failures.append("v1 manifest raw hash changed")
    if raw_sha(V1_SEED_MANIFEST) != V1_SEED_SHA:
        failures.append("v1 seed manifest raw hash changed")
    if raw_sha(PHASE / "FULL_PYTEST_TRANSCRIPT.txt") != OLD_TRANSCRIPT_SHA:
        failures.append("old transcript hash changed")
    historical = PHASE / "transcripts" / "HISTORICAL_FINAL_HEAD_a349f15_FULL_PYTEST_TRANSCRIPT.txt"
    if not historical.exists() or raw_sha(historical) != HISTORICAL_TRANSCRIPT_SHA:
        failures.append("historical final-HEAD transcript mismatch")
    closure = PHASE / "transcripts" / "INCIDENT_CLOSURE_V2_FULL_PYTEST_TRANSCRIPT.txt"
    if not closure.exists() or raw_sha(closure) != CLOSURE_TRANSCRIPT_SHA:
        failures.append("closure transcript mismatch")

    artifact_manifest = json.loads(V1_ARTIFACT_MANIFEST.read_text(encoding="utf-8"))
    checked = 0
    for group_name, items in artifact_manifest.get("artifacts", {}).items():
        if not isinstance(items, list):
            continue
        for item in items:
            target = ROOT / item["path"]
            checked += 1
            if not target.exists():
                failures.append(f"v1 artifact missing: {item['path']}")
                continue
            actual = canonical_sha(target)
            if actual == item["sha256"]:
                continue
            if item["path"] in PRE_EXISTING_SOURCE_MISMATCHES:
                head_completed = subprocess.run(
                    ["git", "show", f"a349f15:{item['path']}"],
                    cwd=ROOT,
                    capture_output=True,
                    check=False,
                )
                head_sha = (
                    _canonical_sha_bytes(head_completed.stdout)
                    if head_completed.returncode == 0
                    else None
                )
                pre_existing.append(
                    {
                        "path": item["path"],
                        "manifest_group": group_name,
                        "manifest_recorded_sha256": item["sha256"],
                        "current_canonical_sha256": actual,
                        "base_commit_a349f15_canonical_sha256": head_sha,
                        "unchanged_from_base_commit": head_sha == actual,
                    }
                )
                if head_sha != actual:
                    failures.append(
                        f"pre-existing mismatch file changed from base commit: {item['path']}"
                    )
            else:
                failures.append(f"v1 artifact hash changed: {item['path']}")
    return {
        "passed": not failures,
        "failures": failures,
        "v1_artifact_entries_checked": checked,
        "pre_existing_source_manifest_discrepancies": pre_existing,
        "v1_manifest_sha256": raw_sha(V1_MANIFEST),
        "v1_seed_manifest_sha256": raw_sha(V1_SEED_MANIFEST),
        "old_transcript_sha256": raw_sha(PHASE / "FULL_PYTEST_TRANSCRIPT.txt"),
        "historical_final_head_transcript_sha256": (
            raw_sha(historical) if historical.exists() else None
        ),
        "closure_transcript_sha256": raw_sha(closure) if closure.exists() else None,
    }


def verify_preserved_evidence() -> dict:
    record = json.loads(EVIDENCE_RECORD.read_text(encoding="utf-8"))
    failures: list[str] = []
    checked = 0
    for item in record.get("records", []):
        path = Path(item["path"])
        expected = item.get("sha256_raw_bytes")
        if item.get("kind") == "incident_temp_file":
            checked += 1
            if not path.exists():
                failures.append(f"missing incident temp file: {path}")
            elif raw_sha(path) != expected:
                failures.append(f"incident temp file hash changed: {path}")
        elif item.get("kind") == "repository_evidence_file":
            checked += 1
            if not path.exists():
                failures.append(f"missing repository evidence file: {path}")
                continue
            actual = raw_sha(path)
            if item.get("label") == "tests/test_real_evaluation_interface.py":
                # This file was replaced by the approved safe test correction.
                if actual == expected:
                    failures.append("unsafe test file was not replaced")
            elif actual != expected:
                failures.append(f"repository evidence file changed: {item.get('label')}")
    return {
        "passed": not failures,
        "failures": failures,
        "evidence_files_checked": checked,
        "note": (
            "tests/test_real_evaluation_interface.py changed as approved. "
            "Its original hash is preserved in evidence_preservation_record.json; "
            "the old version remains in Git history at a349f15."
        ),
    }


def entries(paths: list[tuple[str, str]]) -> list[dict]:
    result = []
    for relative, note in paths:
        target = ROOT / relative
        if not target.exists():
            raise FileNotFoundError(relative)
        result.append(
            {
                "path": relative,
                "sha256": canonical_sha(target),
                "note": note,
            }
        )
    return result


def build_freeze_manifest(verification: dict) -> None:
    v1_artifact = json.loads(V1_ARTIFACT_MANIFEST.read_text(encoding="utf-8"))
    model_hashes = {
        Path(item["path"]).name: item["sha256"]
        for item in v1_artifact["artifacts"]["models"]
    }
    v2_pred_files = sorted(
        path.relative_to(ROOT).as_posix()
        for path in (FREEZE_V2 / "predictions").glob("*.csv")
    )
    lines = [
        "# Phase 3C Incident Closure v2 - Freeze Manifest",
        "",
        "Date: 2026-12-15",
        "Status: PRE-OUTCOME V2 FREEZE PREPARED - PENDING INDEPENDENT VERIFICATION AND SIGNED JOINT RECORD.",
        "Prospective execution: NO-GO. Holdout closed. No prospective outcome exists.",
        "",
        f"Branch: feature/phase3c9-incident-closure-v2",
        "Base commit: a349f15b5af3a8b8d61763624be6e1d6618a7ef7",
        "Final v2 commit: recorded in the external release metadata after commit.",
        "Protocol approval record: docs/revision/phase3c/JOINT_APPROVAL_RECORD_V2.md",
        "Dataset version: nqcomp-2027-v1",
        "Population version: phase3c-prospective-30-v2",
        "Excluded graph: G0101 (permanent exclusion). Replacement graph: G0131.",
        "Digest rule: LF-normalised SHA-256. Distributed bytes preserved.",
        "",
        "## 1. v2 graph and seed records",
        "",
        f"v2 manifest sha256: {raw_sha(V2_MANIFEST)}",
        f"v2 manifest .sha256 file sha256: {raw_sha(PHASE / 'graphs' / 'prospective_graph_manifest_v2.sha256')}",
        f"v2 rejections sha256: {raw_sha(V2_REJECTIONS)}",
        f"v2 seed manifest sha256: {raw_sha(V2_SEED_MANIFEST)}",
        f"v2 seed manifest .sha256 file sha256: {raw_sha(PHASE / 'seeds' / 'seed_manifest_v2.sha256')}",
        "Graph IDs: G0131 plus G0102-G0130. G0101 absent.",
        "G0131: familiar Erdos-Renyi, 10 nodes, probability 0.35, graph seed 31000.",
        "G0131 structural hash: 3522cce60b6818dd905a9d4e892dcf681c51961ae7c6fd7d1896cf4994af90aa",
        "G0131 edge list: 0-3;0-7;1-2;1-8;2-7;2-9;3-7;3-8;3-9;4-5;4-6;5-8;5-9;7-9;8-9",
        "G0131 seed search: seed 31000 accepted on attempt 1; no rejected seeds.",
        "Seeds: 1000, 1001, 1002. Replicate mapping: 1000 -> 0, 1001 -> 1, 1002 -> 2.",
        "",
        "## 2. Unchanged v1 model artifacts reused",
        "",
    ]
    for name in sorted(model_hashes):
        lines.append(f"data/ml/freeze/models/{name} sha256: {model_hashes[name]}")
    lines += [
        "",
        "No model retraining or tuning occurred. No prospective outcome enters any model.",
        "",
        "## 3. v2 feature and prediction artifacts",
        "",
        f"data/ml/freeze_v2/prospective_enhanced_features.csv sha256: {canonical_sha(FREEZE_V2 / 'prospective_enhanced_features.csv')}",
        f"data/ml/freeze_v2/models/M2_rule_prospective_choices.csv sha256: {canonical_sha(FREEZE_V2 / 'models' / 'M2_rule_prospective_choices.csv')}",
        f"data/ml/freeze_v2/freeze_metadata.json sha256: {canonical_sha(FREEZE_V2 / 'freeze_metadata.json')}",
        f"data/ml/freeze_v2/prediction_verification_report.json sha256: {canonical_sha(FREEZE_V2 / 'prediction_verification_report.json')}",
    ]
    for relative in v2_pred_files:
        lines.append(f"{relative} sha256: {canonical_sha(ROOT / relative)}")
    lines += [
        "",
        "## 4. v2 verification scripts and control documents",
        "",
    ]
    control_files = [
        "docs/revision/phase3c/tools/generate_graph_manifest_v2.py",
        "docs/revision/phase3c/tools/verify_manifest_v2.py",
        "docs/revision/phase3c/tools/verify_checksums_v2.py",
        "docs/revision/phase3c/tools/build_evidence_preservation_record.py",
        "docs/revision/phase3c/tools/build_closure_v2_records.py",
        "scripts/generate_manifest_v2_predictions.py",
        "scripts/verify_manifest_v2_predictions.py",
        "scripts/build_closure_v2_package.py",
        "docs/revision/phase3c/incident_closure/evidence_preservation_record.json",
        "docs/revision/phase3c/incident_closure/G0101_EXCLUSION_RECORD.json",
        "docs/revision/phase3c/JOINT_APPROVAL_RECORD_V2.md",
        "docs/revision/phase3c/INCIDENT_CLOSURE_PROTOCOL_V2.md",
        "docs/revision/phase3c/INCIDENT_CLOSURE_DISCLOSURE.md",
        "docs/revision/phase3c/transcripts/HISTORICAL_FINAL_HEAD_a349f15_FULL_PYTEST_TRANSCRIPT.txt",
        "docs/revision/phase3c/transcripts/INCIDENT_CLOSURE_V2_FULL_PYTEST_TRANSCRIPT.txt",
        "docs/revision/phase3c/verification/verification_results_v2.json",
    ]
    for relative in control_files:
        if relative == "docs/revision/phase3c/verification/verification_results_v2.json":
            continue
        lines.append(f"{relative} sha256: {canonical_sha(ROOT / relative)}")
    lines += [
        "",
        "## 5. Test correction summary",
        "",
        "Unsafe test replaced with synthetic graph SYN0001 and fake simulator at src.qaoa._make_simulator.",
        "Closure transcript: 154 passed, 10 warnings in 148.43s.",
        f"Closure transcript raw sha256: {CLOSURE_TRANSCRIPT_SHA}",
        f"Historical final-HEAD transcript raw sha256: {HISTORICAL_TRANSCRIPT_SHA}",
        "",
        "## 6. Machine-readable records",
        "",
        "Artifact manifest: docs/revision/phase3c/ARTIFACT_MANIFEST_V2.json",
        "Checksum manifest: docs/revision/phase3c/CHECKSUMS_V2.sha256",
        "Verification results: docs/revision/phase3c/verification/verification_results_v2.json",
        f"Manifest verifier status: {verification['manifest_verifier']['returncode']}",
        f"Prediction verifier status: {verification['prediction_verifier']['returncode']}",
        "",
        "## 7. Missing before signed freeze",
        "",
        "- Independent witness assignment and consent: PENDING HUMAN ACTION.",
        "- External signed freeze record with final commit hash: PENDING HUMAN ACTION.",
        "- Separate written execution authorization: NOT GRANTED (NO-GO).",
        "- Prospective raw results and ledger: NOT GENERATED.",
        "",
    ]
    FREEZE_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    FREEZE_MANIFEST.write_text(
        "\n".join(lines), encoding="utf-8", newline="\n"
    )


def main() -> int:
    manifest_verifier = run_verifier("docs/revision/phase3c/tools/verify_manifest_v2.py")
    prediction_verifier = run_verifier("scripts/verify_manifest_v2_predictions.py")
    v1_checks = verify_v1_preserved()
    evidence_checks = verify_preserved_evidence()

    verification = {
        "record_type": "phase3c_incident_closure_v2_verification_results",
        "date": "2026-12-15",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "branch": "feature/phase3c9-incident-closure-v2",
        "base_commit": "a349f15b5af3a8b8d61763624be6e1d6618a7ef7",
        "status": "NO_GO_HOLDOUT_CLOSED",
        "manifest_verifier": manifest_verifier,
        "prediction_verifier": prediction_verifier,
        "v1_preservation_checks": v1_checks,
        "evidence_preservation_checks": evidence_checks,
        "all_checks_passed": bool(
            manifest_verifier["returncode"] == 0
            and prediction_verifier["returncode"] == 0
            and v1_checks["passed"]
            and evidence_checks["passed"]
        ),
    }
    VERIFICATION_RESULTS.parent.mkdir(parents=True, exist_ok=True)
    VERIFICATION_RESULTS.write_text(
        json.dumps(verification, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    build_freeze_manifest(verification)

    preserved_v1 = [
        ("docs/revision/phase3c/graphs/prospective_graph_manifest.csv", "Preserved v1 graph manifest"),
        ("docs/revision/phase3c/graphs/prospective_graph_manifest.sha256", "Preserved v1 manifest hash file"),
        ("docs/revision/phase3c/seeds/seed_manifest.csv", "Preserved v1 seed manifest"),
        ("docs/revision/phase3c/ARTIFACT_MANIFEST.json", "Preserved v1 artifact manifest"),
        ("docs/revision/phase3c/CHECKSUMS.sha256", "Preserved v1 checksum manifest"),
        ("docs/revision/phase3c/holdout_record/FREEZE_MANIFEST.md", "Preserved v1 freeze manifest"),
        ("docs/revision/phase3c/FULL_PYTEST_TRANSCRIPT.txt", "Preserved old transcript"),
        ("docs/revision/phase3c/HOLDOUT_INCIDENT_FORENSIC_AUDIT.md", "Preserved forensic audit"),
        ("docs/revision/phase3c/INCIDENT_CLOSURE_V2_IMPLEMENTATION_PLAN.md", "Preserved approved plan"),
        ("docs/revision/phase3c/transcripts/HISTORICAL_FINAL_HEAD_a349f15_FULL_PYTEST_TRANSCRIPT.txt", "Historical final-HEAD 148-pass transcript"),
        ("data/ml/splits/ml_performance_common.csv", "Historical training data (read-only input)"),
        ("data/graphs/master_graph_manifest.csv", "Historical 100-graph manifest (read-only input)"),
    ]
    for path in sorted(FREEZE_V1.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            preserved_v1.append(
                (path.relative_to(ROOT).as_posix(), "Preserved v1 freeze artifact")
            )

    v2_protocol = [
        ("docs/revision/phase3c/graphs/prospective_graph_manifest_v2.csv", "v2 graph manifest"),
        ("docs/revision/phase3c/graphs/prospective_graph_manifest_v2.sha256", "v2 manifest hash file"),
        ("docs/revision/phase3c/graphs/prospective_graph_manifest_v2_rejections.csv", "G0131 seed attempts"),
        ("docs/revision/phase3c/seeds/seed_manifest_v2.csv", "v2 seed manifest"),
        ("docs/revision/phase3c/seeds/seed_manifest_v2.sha256", "v2 seed manifest hash file"),
        ("docs/revision/phase3c/schemas/graph_manifest_v2.schema.json", "v2 graph schema"),
        ("docs/revision/phase3c/schemas/seed_manifest_v2.schema.json", "v2 seed schema"),
        ("docs/revision/phase3c/INCIDENT_CLOSURE_PROTOCOL_V2.md", "Approved protocol"),
        ("docs/revision/phase3c/JOINT_APPROVAL_RECORD_V2.md", "Joint decision approval record"),
        ("docs/revision/phase3c/INCIDENT_CLOSURE_DISCLOSURE.md", "Incident disclosure"),
        ("docs/revision/phase3c/incident_closure/evidence_preservation_record.json", "Evidence preservation record"),
        ("docs/revision/phase3c/incident_closure/G0101_EXCLUSION_RECORD.md", "G0101 exclusion statement"),
        ("docs/revision/phase3c/incident_closure/G0101_EXCLUSION_RECORD.json", "G0101 exclusion record"),
    ]

    v2_predictions = []
    for path in sorted(FREEZE_V2.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            v2_predictions.append(
                (path.relative_to(ROOT).as_posix(), "v2 prediction/freeze artifact")
            )

    v2_scripts = [
        ("docs/revision/phase3c/tools/generate_graph_manifest_v2.py", "v2 graph manifest generator"),
        ("docs/revision/phase3c/tools/verify_manifest_v2.py", "v2 manifest verifier"),
        ("docs/revision/phase3c/tools/build_evidence_preservation_record.py", "Evidence preservation record builder"),
        ("docs/revision/phase3c/tools/build_closure_v2_records.py", "v2 freeze record builder"),
        ("docs/revision/phase3c/tools/verify_checksums_v2.py", "v2 checksum verifier"),
        ("scripts/generate_manifest_v2_predictions.py", "v2 prediction generator"),
        ("scripts/verify_manifest_v2_predictions.py", "v2 prediction verifier"),
        ("scripts/build_closure_v2_package.py", "v2 package builder"),
    ]

    source_files = [
        ("src/features.py", "Edge-list feature extraction (unchanged)"),
        ("src/ml_selector.py", "Feature sets, models and statistical helpers (unchanged)"),
        ("src/revision_ml.py", "M1-M5 historical implementations (unchanged)"),
        ("src/revision_ranker.py", "Pairwise logistic ranker (unchanged)"),
        ("src/configurations.py", "Canonical configurations (unchanged)"),
        ("src/provenance.py", "Provenance and canonical digest (unchanged)"),
        ("src/evaluation.py", "Evaluation interface (unchanged)"),
        ("src/prospective.py", "Prospective pipeline (unchanged)"),
        ("src/prospective_writer.py", "Prospective writer (unchanged)"),
        ("src/prospective_runner.py", "Prospective runner (unchanged)"),
        ("src/qaoa.py", "QAOA implementation (not executed)"),
        ("scripts/freeze_models.py", "Frozen model and prediction generator (unchanged)"),
    ]

    tests = [
        ("tests/synthetic_helpers.py", "Synthetic non-prospective fixtures"),
        ("tests/test_real_evaluation_interface.py", "Safe real-evaluation interface test"),
        ("tests/test_incident_closure_v2.py", "v2 closure verification tests"),
        ("tests/test_prospective_writer.py", "Migrated writer tests"),
        ("tests/test_prospective_runner.py", "Migrated runner tests"),
        ("tests/test_cell_specific_retry_resume.py", "Migrated retry tests"),
        ("tests/test_phase3c_e2e_synthetic.py", "Migrated synthetic e2e tests"),
        ("tests/test_phase3c_adapter_integration.py", "v2-aware adapter integration tests"),
        ("tests/test_phase3c_pipeline.py", "v2-aware pipeline tests"),
    ]

    documents = [
        ("docs/revision/phase3c/DECISION_REGISTER.md", "Decision register with v2 addendum"),
        ("docs/revision/phase3c/EXECUTION_PREPARATION_REPORT.md", "Corrected execution preparation report"),
        ("docs/revision/phase3c/FREEZE_EVIDENCE_REGISTER.md", "Updated freeze evidence register"),
        ("docs/revision/phase3c/PHASE3C_FINAL_TECHNICAL_CLOSURE_REPORT.md", "Updated closure report"),
        ("docs/revision/phase3c/PROSPECTIVE_EXECUTION_RUNNER_REPORT.md", "Updated runner report"),
        ("docs/revision/phase3c/INCIDENT_CLOSURE_V2_IMPLEMENTATION_REPORT.md", "v2 implementation report"),
        ("docs/revision/phase3c/INCIDENT_CLOSURE_V2_FREEZE_AUDIT.md", "v2 freeze audit"),
        ("docs/revision/phase3c/INCIDENT_CLOSURE_V2_INDEPENDENT_REVIEW_PACKAGE.md", "Independent review package guide"),
        ("docs/revision/phase3c/holdout_record/FREEZE_MANIFEST_V2.md", "v2 freeze manifest"),
        ("docs/revision/phase3c/verification/verification_results_v2.json", "v2 verification results"),
    ]

    artifact_manifest = {
        "schema_version": "1.0",
        "pipeline_version": "phase3c-incident-closure-v2",
        "date": "2026-12-15",
        "canonical_digest": "LF-normalised SHA-256",
        "digest_algorithm": "SHA-256 of bytes after CRLF and standalone CR are normalised to LF",
        "dataset_version": "nqcomp-2027-v1",
        "population_version": "phase3c-prospective-30-v2",
        "excluded_graph_id": "G0101",
        "replacement_graph_id": "G0131",
        "model_generation_commit": "d47d78f0649b1c09228c2c014654c0ce34dc22a4",
        "model_reuse_note": "M1-M5 artifacts are reused unchanged; no retraining or tuning.",
        "final_commit_note": "Final v2 commit hash is recorded in external phase3c_incident_closure_v2_release_metadata.json after commit.",
        "status": "PRE_OUTCOME_V2_FREEZE_PREPARED_PENDING_INDEPENDENT_VERIFICATION_AND_SIGNED_RECORD",
        "no_qaoa_execution": True,
        "holdout_closed": True,
        "prospective_execution_authorization": "NO-GO",
        "artifacts": {
            "preserved_v1_and_evidence": entries(preserved_v1),
            "v2_protocol_data": entries(v2_protocol),
            "v2_predictions": entries(v2_predictions),
            "v2_scripts": entries(v2_scripts),
            "source_files_unchanged": entries(source_files),
            "tests": entries(tests),
            "documents": entries(documents),
        },
    }
    ARTIFACT_MANIFEST.write_text(
        json.dumps(artifact_manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    # Checksum manifest covers all closure v2 package files.
    checksum_paths: set[str] = set()
    for path in sorted(PHASE.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            relative = path.relative_to(ROOT).as_posix()
            if relative == "docs/revision/phase3c/CHECKSUMS_V2.sha256":
                continue
            checksum_paths.add(relative)
    for base in (FREEZE_V1, FREEZE_V2):
        for path in sorted(base.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                checksum_paths.add(path.relative_to(ROOT).as_posix())
    for relative, _ in v2_scripts + tests:
        checksum_paths.add(relative)
    lines = [
        f"{canonical_sha(ROOT / relative)}  {relative}"
        for relative in sorted(checksum_paths)
    ]
    CHECKSUMS.write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n"
    )

    print(f"manifest verifier rc={manifest_verifier['returncode']}")
    print(f"prediction verifier rc={prediction_verifier['returncode']}")
    print(f"v1 preservation passed={v1_checks['passed']}")
    print(f"evidence preservation passed={evidence_checks['passed']}")
    print(f"verification results sha256={raw_sha(VERIFICATION_RESULTS)}")
    print(f"artifact manifest sha256={raw_sha(ARTIFACT_MANIFEST)}")
    print(f"freeze manifest sha256={raw_sha(FREEZE_MANIFEST)}")
    print(f"checksums sha256={raw_sha(CHECKSUMS)} entries={len(lines)}")
    return 0 if verification["all_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
