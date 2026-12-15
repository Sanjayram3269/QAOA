"""Verification tests for the incident-closure v2 artifacts and immutability."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT / "docs" / "revision" / "phase3c"
V1_MANIFEST = PHASE / "graphs" / "prospective_graph_manifest.csv"
V1_SEED_MANIFEST = PHASE / "seeds" / "seed_manifest.csv"
V2_MANIFEST = PHASE / "graphs" / "prospective_graph_manifest_v2.csv"
V2_SEED_MANIFEST = PHASE / "seeds" / "seed_manifest_v2.csv"
V2_REJECTIONS = PHASE / "graphs" / "prospective_graph_manifest_v2_rejections.csv"
V1_FREEZE = ROOT / "data" / "ml" / "freeze"
V2_FREEZE = ROOT / "data" / "ml" / "freeze_v2"
V1_PREDS = V1_FREEZE / "predictions"
V2_PREDS = V2_FREEZE / "predictions"

V1_MANIFEST_SHA = "95e29cddaff28f52b509f869244190aff300015609843851fa0625a3028aac79"
V1_SEED_SHA = "18117171a3e74f31a3a319010bcfea894b3a2ee42e8e28daa4d4999c4f93c68b"
OLD_TRANSCRIPT_SHA = "dcba5bfacb3ca4266c3c3a86cb521750ba6fcacae3424e01d58d68cd53ee0523"
HISTORICAL_FINAL_HEAD_TRANSCRIPT_SHA = (
    "1775501cdddae398d48420f15f68a27b7e789252e150447b762883811ec721a7"
)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_v1_manifests_and_old_transcript_unchanged():
    assert sha(V1_MANIFEST) == V1_MANIFEST_SHA
    assert sha(V1_SEED_MANIFEST) == V1_SEED_SHA
    assert sha(PHASE / "FULL_PYTEST_TRANSCRIPT.txt") == OLD_TRANSCRIPT_SHA


def test_historical_final_head_transcript_preserved():
    transcript = (
        PHASE
        / "transcripts"
        / "HISTORICAL_FINAL_HEAD_a349f15_FULL_PYTEST_TRANSCRIPT.txt"
    )
    assert transcript.exists()
    assert sha(transcript) == HISTORICAL_FINAL_HEAD_TRANSCRIPT_SHA
    text = transcript.read_text(encoding="utf-8")
    assert "148 passed" in text
    assert "283.81s" in text


def test_v2_manifest_shape_exclusion_and_seed_rule():
    v1 = pd.read_csv(V1_MANIFEST)
    v2 = pd.read_csv(V2_MANIFEST)
    assert len(v2) == 30
    assert list(v2.columns) == list(v1.columns)
    assert v2["graph_id"].iloc[0] == "G0131"
    assert "G0101" not in set(v2["graph_id"].astype(str))
    assert list(v2["graph_id"].astype(str))[1:] == [
        f"G{index:04d}" for index in range(102, 131)
    ]
    for field in [
        "split", "family", "num_nodes", "num_edges", "probability", "degree",
        "graph_seed", "generator", "generator_version", "hash_scheme",
        "graph_hash", "edge_list", "is_connected", "duplicate_edges",
        "degree_min", "degree_max", "degree_mean", "density",
    ]:
        assert list(v2[field].astype(str))[1:] == list(v1[field].astype(str))[1:]
    g131 = v2.iloc[0]
    assert g131["split"] == "familiar"
    assert g131["family"] == "erdos_renyi"
    assert int(g131["num_nodes"]) == 10
    assert float(g131["probability"]) == pytest.approx(0.35)
    assert int(g131["graph_seed"]) == 31000
    assert g131["population_version"] == "phase3c-prospective-30-v2"
    assert set(v2["population_version"]) == {"phase3c-prospective-30-v2"}

    rejections = pd.read_csv(V2_REJECTIONS)
    assert len(rejections) == 1
    assert rejections.iloc[0]["graph_seed"] == 31000
    assert rejections.iloc[0]["decision"] == "accepted"
    assert rejections.iloc[0]["rejection_reason"] != rejections.iloc[0]["rejection_reason"]  # NaN empty

    v2_seeds = pd.read_csv(V2_SEED_MANIFEST)
    assert len(v2_seeds) == 90
    assert "G0101" not in set(v2_seeds["graph_id"].astype(str))
    assert set(v2_seeds["graph_id"].astype(str)) == set(v2["graph_id"].astype(str))
    g131_seed_rows = v2_seeds[v2_seeds["graph_id"] == "G0131"]
    assert len(g131_seed_rows) == 3
    assert set(g131_seed_rows["graph_seed_block"]) == {"31000-31000"}


def test_v2_manifest_hashes_and_exclusion_record():
    manifest_hash_file = PHASE / "graphs" / "prospective_graph_manifest_v2.sha256"
    seed_hash_file = PHASE / "seeds" / "seed_manifest_v2.sha256"
    assert manifest_hash_file.read_text().split()[0] == sha(V2_MANIFEST)
    assert seed_hash_file.read_text().split()[0] == sha(V2_SEED_MANIFEST)
    exclusion = json.loads(
        (PHASE / "incident_closure" / "G0101_EXCLUSION_RECORD.json").read_text()
    )
    assert exclusion["excluded_graph_id"] == "G0101"
    assert exclusion["permanent_exclusion"] is True
    assert exclusion["replacement_graph_id"] == "G0131"
    evidence = json.loads(
        (PHASE / "incident_closure" / "evidence_preservation_record.json").read_text()
    )
    assert evidence["quality_values_recorded"] is False
    assert evidence["excluded_graph_id"] == "G0101"
    assert evidence["file_count"] > 0


def test_v2_predictions_cover_population_and_preserve_retained_rows():
    ids = set(pd.read_csv(V2_MANIFEST)["graph_id"].astype(str))
    assert "G0101" not in ids
    assert len(ids) == 30
    for name in [
        "M1_selections", "M2_selections", "M3_selections", "M4_selections",
        "M5_selections",
    ]:
        v1 = pd.read_csv(V1_PREDS / f"{name}.csv")
        v2 = pd.read_csv(V2_PREDS / f"{name}.csv")
        assert len(v2) == 180
        assert set(v2["graph_id"].astype(str)) == ids
        assert "G0101" not in set(v2["graph_id"].astype(str))
        assert list(v2.columns) == list(v1.columns)
        retained_v2 = v2[v2["graph_id"].astype(str) != "G0131"].reset_index(drop=True)
        retained_v1 = v1[v1["graph_id"].astype(str) != "G0101"].reset_index(drop=True)
        pd.testing.assert_frame_equal(retained_v2, retained_v1, check_dtype=False)

    for name in ["M3_predictions", "M4_predictions", "M5_predictions"]:
        v1 = pd.read_csv(V1_PREDS / f"{name}.csv")
        v2 = pd.read_csv(V2_PREDS / f"{name}.csv")
        assert len(v2) == 1080
        assert set(v2["graph_id"].astype(str)) == ids
        assert "G0101" not in set(v2["graph_id"].astype(str))
        assert not v2["predicted_quality"].isna().any()
        assert list(v2.columns) == list(v1.columns)
        retained_v2 = v2[v2["graph_id"].astype(str) != "G0131"].reset_index(drop=True)
        retained_v1 = v1[v1["graph_id"].astype(str) != "G0101"].reset_index(drop=True)
        pd.testing.assert_frame_equal(retained_v2, retained_v1, check_dtype=False)

    report = json.loads(
        (V2_FREEZE / "prediction_verification_report.json").read_text()
    )
    assert report["passed"] is True
    assert report["failures"] == []


def test_unsafe_test_uses_synthetic_fixture_not_real_manifests():
    source = (ROOT / "tests" / "test_real_evaluation_interface.py").read_text(
        encoding="utf-8"
    )
    assert "prospective_graph_manifest.csv" not in source
    assert "seed_manifest.csv" not in source
    assert "SYN0001" in source
    assert "_make_simulator" in source
    assert "evaluate_graph" in source
    assert "evaluate_noisy_graph" in source
    assert "AerSimulator(" not in source
    # No G0101..G0131 identifier may be selected by the test fixture.
    assert not re.search(r"G0(1[0-3][0-9])", source)
