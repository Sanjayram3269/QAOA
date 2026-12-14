"""Write the reconciled Phase 3C freeze manifest with canonical hashes.

The manifest records the model-generation source revision separately from the
delivery revision. The delivered HEAD and parent are recorded in the external
release metadata, because a committed file cannot contain its own commit hash.

Usage:
    python scripts/write_freeze_manifest.py --source-commit <sha>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.provenance import (  # noqa: E402
    DATASET_VERSION,
    canonical_sha256_file,
    package_versions,
    source_tree_hash,
)

OUTPUT = ROOT / "docs" / "revision" / "phase3c" / "holdout_record" / "FREEZE_MANIFEST.md"
FREEZE = ROOT / "data" / "ml" / "freeze"

CODE_FILES = [
    "src/features.py",
    "src/ml_selector.py",
    "src/ml_dataset.py",
    "src/revision_ml.py",
    "src/revision_ranker.py",
    "src/prospective.py",
    "src/configurations.py",
    "src/provenance.py",
    "src/validation.py",
    "src/ledger.py",
    "src/evaluation.py",
    "src/qaoa.py",
    "src/noise.py",
    "src/maxcut.py",
    "src/reproducibility.py",
]

MODELS = [
    "M1_fixed.pkl",
    "M1_fixed_choices.csv",
    "M2_rule.pkl",
    "M2_rule_choices.csv",
    "M3_nearest_neighbor.pkl",
    "M4_extra_trees.pkl",
    "M5_pairwise_logistic.pkl",
]

SELECTIONS = [
    "M1_selections.csv",
    "M2_selections.csv",
    "M3_selections.csv",
    "M4_selections.csv",
    "M5_selections.csv",
]

PREDICTIONS = [
    "M3_predictions.csv",
    "M4_predictions.csv",
    "M5_predictions.csv",
]

DOCUMENTS = [
    "docs/revision/phase3c/QUALITY_PIPELINE.md",
    "docs/revision/phase3c/REPRODUCIBILITY.md",
    "docs/revision/phase3c/TEST_ENVIRONMENT.md",
    "docs/revision/phase3c/ML_EVALUATION_PROTOCOL.md",
    "docs/revision/phase3c/HOLDOUT_GOVERNANCE.md",
    "docs/revision/phase3c/RESOURCE_ACCOUNTING_CONTRACT.md",
    "docs/revision/phase3c/EXCLUSION_REPORT_SCHEMA.json",
]


def digest(path: str) -> str:
    return canonical_sha256_file(ROOT / path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--source-parent", default="8ae0a19f5953f50ad45da48e4e1e059bdf6f0261")
    parser.add_argument(
        "--model-generation-commit",
        default="d47d78f0649b1c09228c2c014654c0ce34dc22a4",
    )
    args = parser.parse_args()

    metadata = json.loads((FREEZE / "freeze_metadata.json").read_text(encoding="utf-8"))
    model_tree_hash = metadata.get("source_tree_hash", "unknown")
    delivery_tree = source_tree_hash(ROOT)
    versions = package_versions()

    lines: list[str] = []
    lines.append("# Phase 3C - Freeze Manifest (Pre-Outcome Artifact Freeze)")
    lines.append("")
    lines.append(
        "Status: PRE-OUTCOME FREEZE - AWAITING JOINT SIGN-OFF. "
        "No prospective outcome exists."
    )
    lines.append("")
    lines.append(f"Source commit: {args.source_commit}")
    lines.append(f"Source parent commit: {args.source_parent}")
    lines.append(f"Model-generation source commit: {args.model_generation_commit}")
    lines.append("Delivery HEAD: recorded in external phase3c_release_metadata.json")
    lines.append("Delivery parent: recorded in external phase3c_release_metadata.json")
    lines.append("Frozen baseline: 44c26ad (not modified)")
    lines.append("Branch: revision/nqcomp-2027")
    lines.append(f"Dataset version: {DATASET_VERSION}")
    lines.append("Provenance schema version: 2.0")
    lines.append(
        "Experiment config hash: 08324b9159ef74384a30f725ecd7d98dbbc64e7c010914f5eaa8dcf5fc06504e"
    )
    lines.append(f"Model-generation source tree hash: {model_tree_hash}")
    lines.append(f"Delivery source tree hash: {delivery_tree}")
    lines.append("")
    lines.append("Environment:")
    for name in ("numpy", "pandas", "scipy", "networkx", "qiskit", "qiskit-aer"):
        lines.append(f"- {name} {versions.get(name, 'unknown')}")
    lines.append("- Python 3.12.10")
    lines.append("- OMP_NUM_THREADS=1 MKL_NUM_THREADS=1")
    lines.append("")
    lines.append(
        "Digest policy: the sole canonical digest is the SHA-256 of LF-normalised "
        "bytes. CRLF and standalone CR are normalised to LF before hashing. "
        "Distributed file bytes are preserved. See REPRODUCIBILITY.md."
    )
    lines.append("")

    lines.append("## 1. Graph and seed manifests (VERIFIED_EXISTING)")
    lines.append("")
    lines.append(
        "Prospective graph manifest sha256: "
        + digest("docs/revision/phase3c/graphs/prospective_graph_manifest.csv")
    )
    lines.append(
        "Graph manifest .sha256 file sha256: "
        + digest("docs/revision/phase3c/graphs/prospective_graph_manifest.sha256")
    )
    lines.append(
        "Seed manifest sha256: "
        + digest("docs/revision/phase3c/seeds/seed_manifest.csv")
    )
    lines.append("Graph IDs: G0101-G0130. Seeds: 1000, 1001, 1002.")
    lines.append("Replicate mapping: 1000 -> 0, 1001 -> 1, 1002 -> 2. Master seed: 2027.")
    lines.append("")

    lines.append("## 2. Feature schema and code hashes (VERIFIED_EXISTING)")
    lines.append("")
    lines.append(
        "Features are computed from the manifest edge list. graph_id, graph_seed "
        "and the shifted indicator are not predictive features."
    )
    lines.append("")
    for path in CODE_FILES:
        lines.append(f"{path} sha256: {digest(path)}")
    lines.append("")

    lines.append("## 3. Trained model artifacts (GENERATED_AND_HASHED)")
    lines.append("")
    lines.append(
        "Refit on all 100 historical graphs G0001-G0100. No prospective outcome, "
        "label or case decision enters training."
    )
    lines.append("")
    for name in MODELS:
        lines.append(f"{name}: {digest(f'data/ml/freeze/models/{name}')}")
    lines.append("")

    lines.append("## 4. Prediction artifacts (GENERATED_AND_HASHED)")
    lines.append("")
    for name in SELECTIONS:
        lines.append(f"{name}: {digest(f'data/ml/freeze/predictions/{name}')}")
    for name in PREDICTIONS:
        lines.append(f"{name}: {digest(f'data/ml/freeze/predictions/{name}')}")
    lines.append("")

    lines.append("## 5. Historical training provenance")
    lines.append("")
    lines.append("Training corpus: all 100 historical graphs G0001-G0100.")
    lines.append(
        "Training data file: data/ml/splits/ml_performance_common.csv sha256: "
        + digest("data/ml/splits/ml_performance_common.csv")
    )
    lines.append(f"Historical graph count: 100")
    lines.append(
        "The old historical partitions were used only for the original historical "
        "evaluation. The new prospective evaluation refits on the full historical "
        "corpus described in protocol section 7."
    )
    lines.append("")

    lines.append("## 6. Phase 3C.6 canonical package (VERIFIED_EXISTING)")
    lines.append("")
    lines.append("Canonical digest: LF-normalised SHA-256 (sole rule).")
    lines.append(
        "Canonical digest implementation: src/provenance.py "
        "(lf_normalise_bytes, canonical_sha256_bytes, canonical_sha256_file)."
    )
    lines.append(
        "Machine-readable artifact manifest: docs/revision/phase3c/ARTIFACT_MANIFEST.json"
    )
    lines.append(
        "Checksum manifest: docs/revision/phase3c/CHECKSUMS.sha256 "
        "(no self-referential entry)."
    )
    lines.append(
        "Checksum verifier: docs/revision/phase3c/tools/verify_checksums.py"
    )
    lines.append(
        "Protocol verifier: docs/revision/phase3c/tools/verify_phase3c.py"
    )
    lines.append(
        "Seed-level quality contract: docs/revision/phase3c/QUALITY_PIPELINE.md sha256: "
        + digest("docs/revision/phase3c/QUALITY_PIPELINE.md")
    )
    lines.append(
        "Exclusion report schema: docs/revision/phase3c/EXCLUSION_REPORT_SCHEMA.json sha256: "
        + digest("docs/revision/phase3c/EXCLUSION_REPORT_SCHEMA.json")
    )
    lines.append(
        "Analysis entry point: scripts/analyze_phase3c.py sha256: "
        + digest("scripts/analyze_phase3c.py")
    )
    lines.append(
        "Pipeline module: src/prospective.py sha256: " + digest("src/prospective.py")
    )
    lines.append(
        "Pinned environment: requirements-phase3c.txt sha256: "
        + digest("requirements-phase3c.txt")
    )
    lines.append("")
    for path in DOCUMENTS:
        if path.endswith("QUALITY_PIPELINE.md"):
            continue
        lines.append(f"{path} sha256: {digest(path)}")
    lines.append("")

    lines.append("## 7. Missing artifacts before freeze can be signed")
    lines.append("")
    lines.append("The following remain post-execution items:")
    lines.append("- Prospective raw results and cost ledger: NOT_YET_GENERATED.")
    lines.append("- Dataset hash for prospective outcomes: NOT_YET_GENERATED.")
    lines.append("- Signed opening record with witness: NOT_YET_GENERATED.")
    lines.append("")
    lines.append(
        "No prospective outcome has been generated. The holdout remains closed. "
        "PR #10 remains unchanged."
    )
    lines.append("")

    OUTPUT.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"wrote {OUTPUT.relative_to(ROOT)} ({len(lines)} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
