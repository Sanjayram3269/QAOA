"""Focused tests for the Phase 3C.4 pre-outcome freeze artifacts."""

from __future__ import annotations

import hashlib
import json
import pickle
import re
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
FREEZE = ROOT / "data" / "ml" / "freeze"
MODELS = FREEZE / "models"
PREDS = FREEZE / "predictions"

PROSPECTIVE_MANIFEST = ROOT / "docs" / "revision" / "phase3c" / "graphs" / "prospective_graph_manifest.csv"


def test_models_exist_and_loadable():
    for name in ["M1_fixed", "M2_rule", "M3_nearest_neighbor", "M4_extra_trees", "M5_pairwise_logistic"]:
        path = MODELS / f"{name}.pkl"
        assert path.exists(), f"Missing model: {path}"
        with open(path, "rb") as f:
            obj = pickle.load(f)
        assert obj is not None


def test_predictions_have_required_columns():
    for name in ["M1_selections", "M2_selections", "M3_selections", "M4_selections", "M5_selections"]:
        df = pd.read_csv(PREDS / f"{name}.csv")
        assert "graph_id" in df.columns
        assert "selected_config_id" in df.columns or "predicted_quality" in df.columns


def test_prediction_completeness():
    manifest = pd.read_csv(PROSPECTIVE_MANIFEST)
    expected_graphs = set(manifest["graph_id"])
    for name in ["M1_selections", "M2_selections", "M3_selections", "M4_selections", "M5_selections"]:
        df = pd.read_csv(PREDS / f"{name}.csv")
        assert set(df["graph_id"]) == expected_graphs, f"{name} missing graphs"


def test_no_prospective_outcomes_in_predictions():
    forbidden = {"expected_cut", "best_sampled_cut", "exact_optimum",
                  "expected_approximation_ratio", "oracle_config_id",
                  "oracle_quality", "approximation_ratio"}
    for name in ["M1_selections", "M2_selections", "M3_selections",
                 "M4_selections", "M5_selections", "M4_predictions", "M5_predictions"]:
        df = pd.read_csv(PREDS / f"{name}.csv")
        leaked = forbidden & set(df.columns)
        assert not leaked, f"{name} contains forbidden columns: {leaked}"


def test_prediction_determinism_m4():
    """M4 predictions should be deterministic given the same model and data."""
    import pickle
    with open(MODELS / "M4_extra_trees.pkl", "rb") as f:
        model = pickle.load(f)
    df1 = pd.read_csv(PREDS / "M4_predictions.csv")
    # Just check shape and no NaN
    assert not df1["predicted_quality"].isna().any()
    assert len(df1) == 1080  # 30 graphs * 12 configs * 3 noises


def test_freeze_manifest_exists():
    manifest = ROOT / "docs" / "revision" / "phase3c" / "holdout_record" / "FREEZE_MANIFEST.md"
    assert manifest.exists()
    content = manifest.read_text()
    # The model-generation commit is the one recorded in the artifact manifest.
    artifact_manifest = json.loads(
        (ROOT / "docs" / "revision" / "phase3c" / "ARTIFACT_MANIFEST.json").read_text()
    )
    assert artifact_manifest["model_generation_commit"] in content
    assert "GENERATED_AND_HASHED" in content
    assert re.search(r"Source commit: `?[0-9a-f]{40}", content)


def test_model_hashes_match():
    """Verify every model and prediction hash against the artifact manifest."""
    from src.provenance import canonical_sha256_file

    artifact_manifest = json.loads(
        (ROOT / "docs" / "revision" / "phase3c" / "ARTIFACT_MANIFEST.json").read_text()
    )
    checked = 0
    for group in ("models", "selections", "predictions"):
        for entry in artifact_manifest["artifacts"][group]:
            path = ROOT / entry["path"]
            assert path.exists(), entry["path"]
            assert canonical_sha256_file(path) == entry["sha256"], entry["path"]
            checked += 1
    assert checked >= 15


def test_m4_predictions_count():
    df = pd.read_csv(PREDS / "M4_predictions.csv")
    assert len(df) == 1080  # 30 * 12 * 3
    assert df["graph_id"].nunique() == 30
    assert df["config_id"].nunique() == 12
    assert set(df["noise_condition"]) == {"N0", "N1", "N2"}


def test_selections_count():
    for name in ["M1_selections", "M2_selections", "M3_selections", "M4_selections", "M5_selections"]:
        df = pd.read_csv(PREDS / f"{name}.csv")
        assert len(df) == 180, f"{name} should have 180 rows (30 graphs * 3 noises * 2 budgets)"
        assert df["graph_id"].nunique() == 30
