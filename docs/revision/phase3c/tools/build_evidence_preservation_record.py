"""Write the v2 evidence preservation record (metadata and hashes only).

This script hashes bytes and reads file metadata. It does not parse or display
any quality-value CSV. It does not modify any evidence file.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PHASE = ROOT / "docs" / "revision" / "phase3c"
OUTPUT = PHASE / "incident_closure" / "evidence_preservation_record.json"

TEMP = Path(os.environ.get("TEMP", r"C:\Users\SANJAYRAM\AppData\Local\Temp"))
EVIDENCE_DIRS = [
    TEMP / "pytest-of-SANJAYRAM" / "pytest-105" / "test_real_evaluation_interface0",
    TEMP / "pytest-of-SANJAYRAM" / "pytest-107" / "test_real_evaluation_interface0",
    TEMP / "tmp0x_shs1o",
]
REPO_EVIDENCE_FILES = [
    "docs/revision/phase3c/HOLDOUT_INCIDENT_FORENSIC_AUDIT.md",
    "docs/revision/phase3c/INCIDENT_CLOSURE_V2_IMPLEMENTATION_PLAN.md",
    "docs/revision/phase3c/FULL_PYTEST_TRANSCRIPT.txt",
    "docs/revision/phase3c/graphs/prospective_graph_manifest.csv",
    "docs/revision/phase3c/graphs/prospective_graph_manifest.sha256",
    "docs/revision/phase3c/seeds/seed_manifest.csv",
    "docs/revision/phase3c/schemas/graph_manifest.schema.json",
    "docs/revision/phase3c/schemas/seed_manifest.schema.json",
    "docs/revision/phase3c/schemas/execution_record.schema.json",
    "docs/revision/phase3c/ARTIFACT_MANIFEST.json",
    "docs/revision/phase3c/CHECKSUMS.sha256",
    "docs/revision/phase3c/holdout_record/FREEZE_MANIFEST.md",
    "docs/revision/phase3c/verification/verification_results.json",
    "data/ml/freeze/freeze_metadata.json",
    "data/ml/freeze/prospective_enhanced_features.csv",
    "data/ml/freeze/historical_enhanced_features.csv",
    "data/ml/freeze/models/M1_fixed.pkl",
    "data/ml/freeze/models/M1_fixed_choices.csv",
    "data/ml/freeze/models/M2_rule.pkl",
    "data/ml/freeze/models/M2_rule_choices.csv",
    "data/ml/freeze/models/M3_nearest_neighbor.pkl",
    "data/ml/freeze/models/M4_extra_trees.pkl",
    "data/ml/freeze/models/M5_pairwise_logistic.pkl",
    "data/ml/freeze/predictions/M1_selections.csv",
    "data/ml/freeze/predictions/M2_selections.csv",
    "data/ml/freeze/predictions/M3_selections.csv",
    "data/ml/freeze/predictions/M4_selections.csv",
    "data/ml/freeze/predictions/M5_selections.csv",
    "data/ml/freeze/predictions/M3_predictions.csv",
    "data/ml/freeze/predictions/M4_predictions.csv",
    "data/ml/freeze/predictions/M5_predictions.csv",
    "data/results/n0_results.csv",
    "data/results/noisy_results.csv",
    "data/graphs/master_graph_manifest.csv",
    "data/ml/splits/ml_performance_common.csv",
    "tests/test_real_evaluation_interface.py",
]


def sha256_bytes(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def file_entry(path: Path, label: str) -> dict:
    stat = path.stat()
    return {
        "label": label,
        "path": str(path),
        "size_bytes": int(stat.st_size),
        "mtime_ns": int(stat.st_mtime_ns),
        "sha256_raw_bytes": sha256_bytes(path),
    }


def main() -> int:
    records = []
    for directory in EVIDENCE_DIRS:
        if not directory.exists():
            records.append(
                {
                    "kind": "directory",
                    "path": str(directory),
                    "exists": False,
                    "preserved": False,
                }
            )
            continue
        for path in sorted(p for p in directory.rglob("*") if p.is_file()):
            rel = path.relative_to(directory).as_posix()
            records.append(
                {
                    "kind": "incident_temp_file",
                    **file_entry(path, rel),
                    "exists": True,
                    "preserved": True,
                }
            )
    for relative in REPO_EVIDENCE_FILES:
        path = ROOT / relative
        if path.exists():
            records.append(
                {
                    "kind": "repository_evidence_file",
                    **file_entry(path, relative),
                    "exists": True,
                    "preserved": True,
                }
            )
        else:
            records.append(
                {
                    "kind": "repository_evidence_file",
                    "label": relative,
                    "path": str(path),
                    "exists": False,
                    "preserved": False,
                }
            )

    payload = {
        "record_type": "phase3c_incident_closure_v2_evidence_preservation",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "protocol_version": "phase3c-incident-closure-v2",
        "date": "2026-12-15",
        "note": (
            "Metadata and raw-byte SHA-256 hashes only. No CSV content was "
            "parsed, summarised, or displayed. No quality values are recorded."
        ),
        "quality_values_recorded": False,
        "evidence_mutated": False,
        "separate_records": {
            "incident_test_runs": [
                str(EVIDENCE_DIRS[0]),
                str(EVIDENCE_DIRS[1]),
            ],
            "earlier_separate_108_attempt_run": str(EVIDENCE_DIRS[2]),
        },
        "excluded_graph_id": "G0101",
        "replacement_graph_id": "G0131",
        "file_count": len(records),
        "records": records,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"wrote {OUTPUT.relative_to(ROOT)} with {len(records)} records")
    print(f"record sha256: {sha256_bytes(OUTPUT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
