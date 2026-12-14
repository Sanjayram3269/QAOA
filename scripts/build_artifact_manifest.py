"""Write the Phase 3C.6 machine-readable artifact manifest.

Every listed digest is the canonical LF-normalised SHA-256.

Usage:
    python scripts/build_artifact_manifest.py --model-generation-commit <sha>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.ml_selector import (  # noqa: E402
    CONFIG_CATEGORICAL,
    CONFIG_NUMERIC,
    CONTEXT_CATEGORICAL,
    GRAPH_FEATURES,
)
from src.provenance import (  # noqa: E402
    DATASET_VERSION,
    canonical_sha256_file,
    package_versions,
)

OUTPUT = ROOT / "docs" / "revision" / "phase3c" / "ARTIFACT_MANIFEST.json"

MODELS = [
    ("data/ml/freeze/models/M1_fixed.pkl", "M1_fixed model artifact"),
    ("data/ml/freeze/models/M1_fixed_choices.csv", "M1_fixed choices"),
    ("data/ml/freeze/models/M2_rule.pkl", "M2_rule model artifact"),
    ("data/ml/freeze/models/M2_rule_choices.csv", "M2_rule choices"),
    ("data/ml/freeze/models/M3_nearest_neighbor.pkl", "M3_nearest model artifact"),
    ("data/ml/freeze/models/M4_extra_trees.pkl", "M4_extra_trees model artifact"),
    ("data/ml/freeze/models/M5_pairwise_logistic.pkl", "M5_pairwise_logistic model artifact"),
]

SELECTIONS = [
    ("data/ml/freeze/predictions/M1_selections.csv", "M1_fixed frozen decisions"),
    ("data/ml/freeze/predictions/M2_selections.csv", "M2_rule frozen decisions"),
    ("data/ml/freeze/predictions/M3_selections.csv", "M3_nearest frozen decisions"),
    ("data/ml/freeze/predictions/M4_selections.csv", "M4_extra_trees frozen decisions"),
    ("data/ml/freeze/predictions/M5_selections.csv", "M5_pairwise_logistic frozen decisions"),
]

PREDICTIONS = [
    ("data/ml/freeze/predictions/M3_predictions.csv", "M3_nearest predictions"),
    ("data/ml/freeze/predictions/M4_predictions.csv", "M4_extra_trees predictions"),
    ("data/ml/freeze/predictions/M5_predictions.csv", "M5_pairwise_logistic predictions"),
]

ANALYSIS_SCRIPTS = [
    ("scripts/analyze_phase3c.py", "End-to-end analysis entry point"),
    ("src/prospective.py", "Seed-level loader, retry, aggregation, exclusions, cost"),
    ("scripts/freeze_models.py", "Frozen model and prediction generation"),
    ("docs/revision/phase3c/tools/verify_phase3c.py", "Protocol verifier"),
    ("docs/revision/phase3c/tools/verify_checksums.py", "Canonical checksum verifier"),
    ("docs/revision/phase3c/tools/build_checksums.py", "Canonical checksum builder"),
    ("scripts/build_artifact_manifest.py", "Artifact manifest generator"),
]

SOURCE_FILES = [
    ("src/revision_ml.py", "M1-M5 historical implementations"),
    ("src/revision_ranker.py", "Pairwise logistic ranker (M5)"),
    ("src/ml_selector.py", "Feature sets, models and statistical helpers"),
    ("src/features.py", "Edge-list feature extraction"),
    ("src/configurations.py", "12 canonical configurations"),
    ("src/provenance.py", "Provenance and canonical digest"),
    ("src/validation.py", "Raw data, ledger and complete-case helpers"),
    ("src/ledger.py", "Execution ledger schema"),
    ("src/evaluation.py", "Raw result serialization"),
    ("src/qaoa.py", "QAOA implementation (not executed here)"),
]

DOCUMENTS = [
    ("docs/revision/phase3c/QUALITY_PIPELINE.md", "Seed-level quality contract"),
    ("docs/revision/phase3c/REPRODUCIBILITY.md", "Canonical reproducibility instructions"),
    ("docs/revision/phase3c/TEST_ENVIRONMENT.md", "Pinned environment and commands"),
    ("docs/revision/phase3c/ML_EVALUATION_PROTOCOL.md", "Frozen statistical protocol"),
    ("docs/revision/phase3c/EXCLUSION_REPORT_SCHEMA.json", "Exclusion report schema"),
    ("docs/revision/phase3c/holdout_record/FREEZE_MANIFEST.md", "Pre-outcome freeze record"),
]

PROTOCOL_DATA = [
    ("docs/revision/phase3c/graphs/prospective_graph_manifest.csv", "30 prospective graphs"),
    ("docs/revision/phase3c/seeds/seed_manifest.csv", "90 planned seed assignments"),
    ("data/ml/splits/ml_performance_common.csv", "100-graph historical training corpus"),
    ("requirements-phase3c.txt", "Pinned environment specification"),
]


def entries(items):
    result = []
    for path, note in items:
        target = ROOT / path
        result.append(
            {
                "path": path,
                "sha256": canonical_sha256_file(target),
                "note": note,
            }
        )
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-generation-commit", required=True)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()

    manifest = {
        "schema_version": "1.0",
        "pipeline_version": "phase3c.6-v1",
        "canonical_digest": "LF-normalised SHA-256",
        "digest_algorithm": (
            "SHA-256 of bytes after CRLF and standalone CR are normalised to LF"
        ),
        "dataset_version": DATASET_VERSION,
        "model_generation_commit": args.model_generation_commit,
        "model_generation_note": (
            "Models and predictions were generated at this source commit. Phase 3C.6 "
            "does not change their source or schema, so their hashes are verified and "
            "preserved rather than regenerated."
        ),
        "delivery_commit_note": (
            "The delivered final HEAD, its parent, and the ZIP and bundle digests are "
            "recorded in the external phase3c_release_metadata.json, which is generated "
            "after this manifest is committed."
        ),
        "statistical_configuration": {
            "unit_of_analysis": "graph",
            "primary_comparisons": [
                "M2_rule_minus_M1_fixed",
                "M3_nearest_minus_M1_fixed",
                "M4_extra_trees_minus_M1_fixed",
                "M5_pairwise_logistic_minus_M1_fixed",
            ],
            "bootstrap_repetitions": 2000,
            "bootstrap_seed": 2027,
            "signflip_repetitions": 1000000,
            "signflip_seed": 20271213,
            "signflip_sides": 2,
            "signflip_correction": "plus-one",
            "multiple_comparison": "Holm",
            "holm_family_size": 4,
            "complete_case_threshold": 24,
            "quality_metric": "expected_approximation_ratio",
            "seeds": [1000, 1001, 1002],
            "noise_conditions": ["N0", "N1", "N2"],
            "budgets": ["B256", "B512"],
            "max_attempts_per_cell": 2,
            "primary_attempt_rule": "first successful attempt by attempt_order",
        },
        "feature_schema": {
            "graph_features": list(GRAPH_FEATURES),
            "config_numeric": list(CONFIG_NUMERIC),
            "config_categorical": list(CONFIG_CATEGORICAL),
            "context_categorical": list(CONTEXT_CATEGORICAL),
            "excluded": ["graph_id", "graph_seed", "shifted indicator"],
        },
        "environment": {
            "python": "3.12.10",
            "packages": package_versions(),
            "pinned_file": "requirements-phase3c.txt",
            "environment_variables": {
                "OMP_NUM_THREADS": "1",
                "MKL_NUM_THREADS": "1",
            },
        },
        "artifacts": {
            "models": entries(MODELS),
            "selections": entries(SELECTIONS),
            "predictions": entries(PREDICTIONS),
            "analysis_scripts": entries(ANALYSIS_SCRIPTS),
            "source_files": entries(SOURCE_FILES),
            "documents": entries(DOCUMENTS),
            "protocol_data": entries(PROTOCOL_DATA),
        },
    }

    args.output.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    total = sum(len(group) for group in manifest["artifacts"].values())
    print(f"wrote {args.output.relative_to(ROOT)} with {total} artifacts")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
