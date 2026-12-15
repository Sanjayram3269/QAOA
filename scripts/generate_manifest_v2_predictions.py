"""Generate incident-closure v2 feature-only predictions for G0131.

This script reuses the frozen M1-M5 artifacts in ``data/ml/freeze`` unchanged.
It computes only G0131 feature rows from the v2 edge list and replaces the
G0101 rows in parallel ``data/ml/freeze_v2`` copies. It never reads a QAOA
outcome for G0131 or any prospective graph, never retrains, and never tunes.

Usage:
    python scripts/generate_manifest_v2_predictions.py
"""
from __future__ import annotations

import hashlib
import json
import pickle
import shutil
import sys
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.configurations import CONFIGURATIONS  # noqa: E402
from src.ml_selector import (  # noqa: E402
    BUDGETS,
    FEATURE_SETS,
    GRAPH_FEATURES,
    TARGET,
    build_enhanced_graph_features,
    merge_graph_features,
)
from src.revision_ml import rule_choices as revision_rule_choices  # noqa: E402
from src.provenance import canonical_sha256_file, experiment_config_hash  # noqa: E402

PHASE = ROOT / "docs" / "revision" / "phase3c"
V1_MANIFEST = PHASE / "graphs" / "prospective_graph_manifest.csv"
V2_MANIFEST = PHASE / "graphs" / "prospective_graph_manifest_v2.csv"
V2_MANIFEST_HASH = PHASE / "graphs" / "prospective_graph_manifest_v2.sha256"
V2_REJECTIONS = PHASE / "graphs" / "prospective_graph_manifest_v2_rejections.csv"
V2_SEED_MANIFEST = PHASE / "seeds" / "seed_manifest_v2.csv"
V2_SEED_MANIFEST_HASH = PHASE / "seeds" / "seed_manifest_v2.sha256"

HIST_CSV = ROOT / "data" / "ml" / "splits" / "ml_performance_common.csv"
V1_FREEZE = ROOT / "data" / "ml" / "freeze"
V2_FREEZE = ROOT / "data" / "ml" / "freeze_v2"
V1_MODELS = V1_FREEZE / "models"
V1_PREDS = V1_FREEZE / "predictions"
V2_MODELS = V2_FREEZE / "models"
V2_PREDS = V2_FREEZE / "predictions"
V1_ARTIFACT_MANIFEST = PHASE / "ARTIFACT_MANIFEST.json"

G0121_FROZEN_HASHES = {
    "M1_fixed.pkl": "e0372b69674344875b876bd347001021e713b6fd668bea0fabb9a30dd2a9a23f",
    "M1_fixed_choices.csv": "ebefea3a293675a90b56ffa9178e3783f1a5cdef9fe21cb3634340d9ea4a4cf8",
    "M2_rule.pkl": "668e88b5c04395cff50a59e5f8e3f5dbea6c61409851bb6c2e40bd05e7365a3c",
    "M2_rule_choices.csv": "3a8f7e3028d49a4940e671c2b440cdcf40bc6e82605c4b06fa0a6f5337867ba4",
    "M3_nearest_neighbor.pkl": "ab405cdf54a0dac9564cfd6439a97739111577bdf0545f4ff4e54e6c3f308173",
    "M4_extra_trees.pkl": "8f21eb3fc6b05d45d4bfc9fd1d128336bb0c72af2316cc27ef5b4d0c19f29432",
    "M5_pairwise_logistic.pkl": "4620930ad1f5d1fdd3f5900135db68de2b4564b83ccbd14f1c875ede1e089218",
}
V1_MODEL_FILES = [
    "M1_fixed.pkl",
    "M1_fixed_choices.csv",
    "M2_rule.pkl",
    "M2_rule_choices.csv",
    "M2_rule_prospective_choices.csv",
    "M3_nearest_neighbor.pkl",
    "M4_extra_trees.pkl",
    "M5_pairwise_logistic.pkl",
]
V1_SELECTION_FILES = [
    "M1_selections.csv",
    "M2_selections.csv",
    "M3_selections.csv",
    "M4_selections.csv",
    "M5_selections.csv",
]
V1_PREDICTION_FILES = [
    "M3_predictions.csv",
    "M4_predictions.csv",
    "M5_predictions.csv",
]
FORBIDDEN_COLUMNS = {
    "expected_cut",
    "best_sampled_cut",
    "exact_optimum",
    "expected_approximation_ratio",
    "mean_expected_approximation_ratio",
    "best_sampled_approximation_ratio",
    "approximation_ratio",
    "oracle_config_id",
    "oracle_quality",
    "selected_quality",
    "regret",
    "quality",
}


def canonical_hash(path: Path) -> str:
    """Streaming LF-normalised SHA-256 (same rule, lower memory use)."""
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


def raw_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assert_v1_models_unchanged() -> dict[str, str]:
    artifact_manifest = json.loads(V1_ARTIFACT_MANIFEST.read_text(encoding="utf-8"))
    entries = {
        Path(item["path"]).name: item["sha256"]
        for item in artifact_manifest["artifacts"]["models"]
    }
    hashes: dict[str, str] = {}
    for name in V1_MODEL_FILES:
        path = V1_MODELS / name
        digest = canonical_hash(path)
        hashes[name] = digest
        if name in entries and digest != entries[name]:
            raise RuntimeError(f"v1 model hash mismatch: {name}")
        if name in G0121_FROZEN_HASHES and digest != G0121_FROZEN_HASHES[name]:
            raise RuntimeError(f"v1 frozen model hash changed: {name}")
    return hashes


def load_v2_manifest() -> pd.DataFrame:
    manifest = pd.read_csv(V2_MANIFEST)
    if len(manifest) != 30:
        raise RuntimeError("v2 manifest must have 30 rows")
    ids = list(manifest["graph_id"].astype(str))
    if ids[:2] != ["G0131", "G0102"] or "G0101" in ids:
        raise RuntimeError("Unexpected v2 manifest graph order or G0101 present")
    return manifest


def manifest_graph_hash(num_nodes: int, edge_list: str) -> str:
    """Hash a graph with the manifest v1 scheme (authoritative edge list)."""
    from src.features import parse_edge_list

    pairs = parse_edge_list(edge_list)
    edge_text = ";".join(f"{u}-{v}" for u, v in pairs)
    payload = f"nqcomp2027-maxcut-graph-v1|n={int(num_nodes)}|edges={edge_text}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def compute_v2_enhanced(manifest: pd.DataFrame) -> pd.DataFrame:
    for row in manifest.itertuples(index=False):
        expected = str(row.graph_hash)
        actual = manifest_graph_hash(int(row.num_nodes), str(row.edge_list))
        if actual != expected:
            raise RuntimeError(
                f"Manifest graph hash mismatch for {row.graph_id}: "
                f"{actual} != {expected}"
            )
    meta = manifest[
        ["graph_id", "family", "num_nodes", "num_edges", "graph_seed", "edge_list"]
    ].copy()
    meta = meta.rename(columns={"family": "graph_family"})
    recomputed = build_enhanced_graph_features(meta)
    v1_enhanced = pd.read_csv(V1_FREEZE / "prospective_enhanced_features.csv")

    feature_columns = [column for column in v1_enhanced.columns if column != "graph_id"]
    v1_by_id = v1_enhanced.set_index("graph_id")
    recomputed_by_id = recomputed.set_index("graph_id")
    for graph_id in [f"G{i:04d}" for i in range(102, 131)]:
        if graph_id not in recomputed_by_id.index:
            raise RuntimeError(f"Missing recomputed features for {graph_id}")
        for column in feature_columns:
            expected = v1_by_id.loc[graph_id, column]
            actual = recomputed_by_id.loc[graph_id, column]
            if not np.isclose(float(expected), float(actual), rtol=0.0, atol=1e-12):
                raise RuntimeError(
                    f"Enhanced feature changed for {graph_id}/{column}: "
                    f"{expected} != {actual}"
                )

    g0131 = recomputed[recomputed["graph_id"] == "G0131"].reset_index(drop=True)
    parts = []
    for graph_id in manifest["graph_id"].astype(str):
        if graph_id == "G0131":
            parts.append(g0131.copy())
        else:
            parts.append(
                v1_enhanced[v1_enhanced["graph_id"] == graph_id].copy()
            )
    result = pd.concat(parts, ignore_index=True)
    if len(result) != 30 or list(result["graph_id"]) != list(manifest["graph_id"].astype(str)):
        raise RuntimeError("v2 enhanced feature ordering/subset mismatch")
    if result.duplicated("graph_id").any():
        raise RuntimeError("Duplicate graph rows in v2 enhanced features")
    return result, recomputed


def build_prospective_candidates(enhanced: pd.DataFrame, manifest: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, graph_row in manifest.iterrows():
        graph_id = str(graph_row["graph_id"])
        family = str(graph_row["family"])
        nodes = int(graph_row["num_nodes"])
        enh = enhanced[enhanced["graph_id"] == graph_id].iloc[0]
        for config in CONFIGURATIONS:
            for noise in ["N0", "N1", "N2"]:
                row = {
                    "graph_id": graph_id,
                    "graph_family": family,
                    "num_nodes": nodes,
                    "num_edges": int(graph_row["num_edges"]),
                    "config_id": config.config_id,
                    "depth": config.depth,
                    "optimizer": config.optimizer,
                    "shots": config.shots,
                    "noise_condition": noise,
                    "density": float(graph_row["density"]),
                }
                for feat in GRAPH_FEATURES:
                    if feat in ("num_nodes", "num_edges"):
                        row[feat] = enh[feat] if feat in enh else (
                            nodes if feat == "num_nodes" else int(graph_row["num_edges"])
                        )
                    elif feat == "density":
                        row[feat] = float(graph_row["density"])
                    else:
                        row[feat] = float(enh[feat]) if feat in enh else 0.0
                row[TARGET] = 0.0
                rows.append(row)
    return pd.DataFrame(rows)


def replace_graph_rows(
    v1_frame: pd.DataFrame,
    *,
    graph_values: dict[tuple, dict],
    key_columns: list[str],
) -> pd.DataFrame:
    """Replace G0101 rows by G0131 rows while preserving row/column order."""
    frame = v1_frame.copy()
    mask = frame["graph_id"].astype(str) == "G0101"
    if not mask.any():
        raise RuntimeError("v1 frame has no G0101 rows to replace")
    for index, row in frame[mask].iterrows():
        key = tuple(str(row[column]) for column in key_columns)
        if key not in graph_values:
            raise RuntimeError(f"Missing computed G0131 row for key {key}")
        values = graph_values[key]
        frame.at[index, "graph_id"] = "G0131"
        for column, value in values.items():
            frame.at[index, column] = value
    return frame


def selections_from_preds(
    v1_selection_frame: pd.DataFrame,
    preds_for_g131: pd.DataFrame,
    *,
    model_id: str,
    score_column: str = "predicted_quality",
    score_output: str = "predicted_score",
) -> dict[tuple[str, str], dict]:
    """Build G0131 selection rows in the same budget/noise key convention."""
    result: dict[tuple[str, str], dict] = {}
    shots_by_config = {
        config.config_id: config.shots for config in CONFIGURATIONS
    }
    for row in v1_selection_frame.itertuples(index=False):
        noise = str(row.noise_condition)
        budget = str(row.budget)
        limit = BUDGETS[budget]
        candidate = preds_for_g131[preds_for_g131["noise_condition"].astype(str) == noise].copy()
        candidate["_shots"] = candidate["config_id"].astype(str).map(shots_by_config)
        feasible = candidate[candidate["_shots"] <= limit]
        if feasible.empty:
            raise RuntimeError(f"No feasible candidate for {noise}/{budget}")
        best = feasible.loc[feasible[score_column].idxmax()]
        result[(noise, budget)] = {
            "selected_config_id": str(best["config_id"]),
            score_output: float(best[score_column]),
            "model_id": model_id,
        }
    return result


def main() -> int:
    v1_model_hashes = assert_v1_models_unchanged()
    manifest = load_v2_manifest()

    V2_FREEZE.mkdir(parents=True, exist_ok=True)
    V2_MODELS.mkdir(parents=True, exist_ok=True)
    V2_PREDS.mkdir(parents=True, exist_ok=True)

    v2_enhanced, recomputed_enhanced = compute_v2_enhanced(manifest)
    v2_enhanced.to_csv(
        V2_FREEZE / "prospective_enhanced_features.csv",
        index=False,
        lineterminator="\n",
    )

    hist_raw = pd.read_csv(HIST_CSV)
    hist_enhanced = pd.read_csv(V1_FREEZE / "historical_enhanced_features.csv")
    hist = merge_graph_features(hist_raw, hist_enhanced)

    manifest_full = manifest.rename(columns={"family": "graph_family"})
    pros_all = build_prospective_candidates(
        v2_enhanced.rename(columns={}), manifest
    )

    # ---------------- M1 ----------------
    m1_v1 = pd.read_csv(V1_PREDS / "M1_selections.csv")
    m1_choices = pd.read_csv(V1_MODELS / "M1_fixed_choices.csv")
    m1_unique = m1_choices[
        ["noise_condition", "budget", "selected_config_id"]
    ].drop_duplicates()
    m1_expected = {
        (str(r.noise_condition), str(r.budget)): str(r.selected_config_id)
        for r in m1_unique.itertuples(index=False)
    }
    # Verify v1 M1 selection rows are consistent with the frozen fixed choices.
    for row in m1_v1.itertuples(index=False):
        key = (str(row.noise_condition), str(row.budget))
        if str(row.selected_config_id) != m1_expected[key]:
            raise RuntimeError("v1 M1 selection disagrees with M1 fixed choices")
    m1_v2 = m1_v1.copy()
    m1_v2.loc[m1_v2["graph_id"].astype(str) == "G0101", "graph_id"] = "G0131"
    m1_v2.to_csv(
        V2_PREDS / "M1_selections.csv", index=False, lineterminator="\n"
    )

    # ---------------- M2 ----------------
    m2_choices_all = revision_rule_choices(hist, pros_all)
    m2_v1 = pd.read_csv(V1_PREDS / "M2_selections.csv")
    m2_lookup = {
        (str(r.graph_id), str(r.noise_condition), str(r.budget)): str(r.selected_config_id)
        for r in m2_choices_all.itertuples(index=False)
    }
    # Verify retained v1 M2 rows against the frozen rule path.
    for row in m2_v1.itertuples(index=False):
        if str(row.graph_id) == "G0101":
            continue
        expected = m2_lookup[
            (str(row.graph_id), str(row.noise_condition), str(row.budget))
        ]
        if str(row.selected_config_id) != expected:
            raise RuntimeError(
                f"v1 M2 row disagrees with rule recomputation for "
                f"{row.graph_id}/{row.noise_condition}/{row.budget}"
            )
    m2_values = {}
    for row in m2_v1.itertuples(index=False):
        noise, budget = str(row.noise_condition), str(row.budget)
        m2_values[(noise, budget)] = {
            "selected_config_id": m2_lookup[("G0131", noise, budget)],
            "predicted_score": 0.0,
            "model_id": "M2_rule",
        }
    m2_v2 = replace_graph_rows(
        m2_v1, graph_values=m2_values, key_columns=["noise_condition", "budget"]
    )
    m2_v2.to_csv(
        V2_PREDS / "M2_selections.csv", index=False, lineterminator="\n"
    )
    m2_v2.to_csv(
        V2_MODELS / "M2_rule_prospective_choices.csv",
        index=False,
        lineterminator="\n",
    )

    # ---------------- M3 ----------------
    with open(V1_MODELS / "M3_nearest_neighbor.pkl", "rb") as handle:
        m3_artifact = pickle.load(handle)
    scaler = m3_artifact["scaler"]
    train_graphs = m3_artifact["train_graph_features"]
    train_features = train_graphs[GRAPH_FEATURES].values
    train_ids_arr = train_graphs["graph_id"].values
    enh_g131 = v2_enhanced[v2_enhanced["graph_id"] == "G0131"].iloc[0]
    feat_vec = np.array(
        [[float(enh_g131[f]) if f in enh_g131 else 0.0 for f in GRAPH_FEATURES]]
    )
    scaled = scaler.transform(feat_vec)
    train_scaled = scaler.transform(train_features)
    dists = np.linalg.norm(train_scaled - scaled, axis=1)
    order = np.lexsort((train_ids_arr, np.round(dists, 12)))
    neighbors = train_ids_arr[order[: int(m3_artifact.get("k", 5))]]
    neighbor_data = hist[hist["graph_id"].isin(neighbors)]
    avg_quality = (
        neighbor_data.groupby(["noise_condition", "config_id"])[TARGET]
        .mean()
        .reset_index()
        .rename(columns={TARGET: "predicted_quality"})
    )
    m3_map: dict[tuple[str, str], float] = {}
    for row in avg_quality.itertuples(index=False):
        m3_map[(str(row.noise_condition), str(row.config_id))] = float(
            row.predicted_quality
        )

    m3_v1_preds = pd.read_csv(V1_PREDS / "M3_predictions.csv")
    config_shots = {c.config_id: c.shots for c in CONFIGURATIONS}
    m3_g131_preds = m3_v1_preds[m3_v1_preds["graph_id"].astype(str) == "G0101"].copy()
    m3_g131_preds["graph_id"] = "G0131"
    for index, row in m3_g131_preds.iterrows():
        key = (str(row["noise_condition"]), str(row["config_id"]))
        if key not in m3_map:
            raise RuntimeError(f"Missing M3 prediction for {key}")
        m3_g131_preds.at[index, "predicted_quality"] = m3_map[key]
        m3_g131_preds.at[index, "shots"] = config_shots[str(row["config_id"])]
    m3_v2_preds = m3_v1_preds.copy()
    mask = m3_v2_preds["graph_id"].astype(str) == "G0101"
    m3_v2_preds.loc[mask, "graph_id"] = "G0131"
    for index, row in m3_g131_preds.iterrows():
        m3_v2_preds.loc[index, "predicted_quality"] = row["predicted_quality"]
    m3_v2_preds.to_csv(
        V2_PREDS / "M3_predictions.csv", index=False, lineterminator="\n"
    )
    m3_v1_sel = pd.read_csv(V1_PREDS / "M3_selections.csv")
    m3_values = selections_from_preds(
        m3_v1_sel[m3_v1_sel["graph_id"].astype(str) == "G0101"],
        m3_g131_preds,
        model_id="M3_nearest",
    )
    m3_v2_sel = replace_graph_rows(
        m3_v1_sel, graph_values=m3_values, key_columns=["noise_condition", "budget"]
    )
    m3_v2_sel.to_csv(
        V2_PREDS / "M3_selections.csv", index=False, lineterminator="\n"
    )

    # ---------------- M4 ----------------
    with open(V1_MODELS / "M4_extra_trees.pkl", "rb") as handle:
        m4_model = pickle.load(handle)
    full_features = FEATURE_SETS["full"]
    pros_g131 = pros_all[pros_all["graph_id"].astype(str) == "G0131"].copy()
    m4_scores = m4_model.predict(pros_g131[full_features.columns])
    m4_map = {}
    for (_, row), score in zip(pros_g131.iterrows(), m4_scores):
        m4_map[(str(row["noise_condition"]), str(row["config_id"]))] = float(score)

    m4_v1_preds = pd.read_csv(V1_PREDS / "M4_predictions.csv")
    m4_g131_preds = m4_v1_preds[m4_v1_preds["graph_id"].astype(str) == "G0101"].copy()
    m4_g131_preds["graph_id"] = "G0131"
    for index, row in m4_g131_preds.iterrows():
        key = (str(row["noise_condition"]), str(row["config_id"]))
        m4_g131_preds.at[index, "predicted_quality"] = m4_map[key]
    m4_v2_preds = m4_v1_preds.copy()
    mask = m4_v2_preds["graph_id"].astype(str) == "G0101"
    m4_v2_preds.loc[mask, "graph_id"] = "G0131"
    for index, row in m4_g131_preds.iterrows():
        m4_v2_preds.loc[index, "predicted_quality"] = row["predicted_quality"]
    m4_v2_preds.to_csv(
        V2_PREDS / "M4_predictions.csv", index=False, lineterminator="\n"
    )
    m4_v1_sel = pd.read_csv(V1_PREDS / "M4_selections.csv")
    m4_values = selections_from_preds(
        m4_v1_sel[m4_v1_sel["graph_id"].astype(str) == "G0101"],
        m4_g131_preds,
        model_id="M4_extra_trees",
    )
    m4_v2_sel = replace_graph_rows(
        m4_v1_sel, graph_values=m4_values, key_columns=["noise_condition", "budget"]
    )
    m4_v2_sel.to_csv(
        V2_PREDS / "M4_selections.csv", index=False, lineterminator="\n"
    )

    # ---------------- M5 ----------------
    with open(V1_MODELS / "M5_pairwise_logistic.pkl", "rb") as handle:
        m5_ranker = pickle.load(handle)
    m5_scores = m5_ranker.utilities(pros_g131)
    m5_map = {}
    for (_, row), score in zip(pros_g131.iterrows(), m5_scores):
        m5_map[(str(row["noise_condition"]), str(row["config_id"]))] = float(score)

    m5_v1_preds = pd.read_csv(V1_PREDS / "M5_predictions.csv")
    m5_g131_preds = m5_v1_preds[m5_v1_preds["graph_id"].astype(str) == "G0101"].copy()
    m5_g131_preds["graph_id"] = "G0131"
    for index, row in m5_g131_preds.iterrows():
        key = (str(row["noise_condition"]), str(row["config_id"]))
        m5_g131_preds.at[index, "predicted_quality"] = m5_map[key]
    m5_v2_preds = m5_v1_preds.copy()
    mask = m5_v2_preds["graph_id"].astype(str) == "G0101"
    m5_v2_preds.loc[mask, "graph_id"] = "G0131"
    for index, row in m5_g131_preds.iterrows():
        m5_v2_preds.loc[index, "predicted_quality"] = row["predicted_quality"]
    m5_v2_preds.to_csv(
        V2_PREDS / "M5_predictions.csv", index=False, lineterminator="\n"
    )
    m5_v1_sel = pd.read_csv(V1_PREDS / "M5_selections.csv")
    m5_values = selections_from_preds(
        m5_v1_sel[m5_v1_sel["graph_id"].astype(str) == "G0101"],
        m5_g131_preds,
        model_id="M5_pairwise_logistic",
    )
    m5_v2_sel = replace_graph_rows(
        m5_v1_sel, graph_values=m5_values, key_columns=["noise_condition", "budget"]
    )
    m5_v2_sel.to_csv(
        V2_PREDS / "M5_selections.csv", index=False, lineterminator="\n"
    )

    # ---------------- provenance metadata ----------------
    v2_files = sorted(
        path for path in V2_FREEZE.rglob("*") if path.is_file()
        and "__pycache__" not in path.parts
    )
    v1_preserved = {}
    for name in V1_MODEL_FILES:
        v1_preserved[f"data/ml/freeze/models/{name}"] = canonical_hash(
            V1_MODELS / name
        )
    for name in V1_SELECTION_FILES:
        v1_preserved[f"data/ml/freeze/predictions/{name}"] = canonical_hash(
            V1_PREDS / name
        )
    for name in V1_PREDICTION_FILES:
        v1_preserved[f"data/ml/freeze/predictions/{name}"] = canonical_hash(
            V1_PREDS / name
        )
    v1_preserved["data/ml/freeze/prospective_enhanced_features.csv"] = canonical_hash(
        V1_FREEZE / "prospective_enhanced_features.csv"
    )
    v1_preserved["data/ml/freeze/historical_enhanced_features.csv"] = canonical_hash(
        V1_FREEZE / "historical_enhanced_features.csv"
    )

    input_files = {
        "docs/revision/phase3c/graphs/prospective_graph_manifest.csv": V1_MANIFEST,
        "docs/revision/phase3c/graphs/prospective_graph_manifest_v2.csv": V2_MANIFEST,
        "docs/revision/phase3c/graphs/prospective_graph_manifest_v2_rejections.csv": V2_REJECTIONS,
        "docs/revision/phase3c/seeds/seed_manifest.csv": PHASE / "seeds" / "seed_manifest.csv",
        "docs/revision/phase3c/seeds/seed_manifest_v2.csv": V2_SEED_MANIFEST,
        "data/ml/splits/ml_performance_common.csv": HIST_CSV,
        "data/graphs/master_graph_manifest.csv": ROOT / "data" / "graphs" / "master_graph_manifest.csv",
        "src/features.py": ROOT / "src" / "features.py",
        "src/ml_selector.py": ROOT / "src" / "ml_selector.py",
        "src/revision_ml.py": ROOT / "src" / "revision_ml.py",
        "src/revision_ranker.py": ROOT / "src" / "revision_ranker.py",
        "src/configurations.py": ROOT / "src" / "configurations.py",
        "src/provenance.py": ROOT / "src" / "provenance.py",
        "scripts/freeze_models.py": ROOT / "scripts" / "freeze_models.py",
        "scripts/generate_manifest_v2_predictions.py": Path(__file__).resolve(),
        "scripts/verify_manifest_v2_predictions.py": ROOT / "scripts" / "verify_manifest_v2_predictions.py",
        "docs/revision/phase3c/tools/generate_graph_manifest_v2.py": PHASE / "tools" / "generate_graph_manifest_v2.py",
        "docs/revision/phase3c/tools/verify_manifest_v2.py": PHASE / "tools" / "verify_manifest_v2.py",
    }
    input_hashes = {
        relative: canonical_hash(path)
        for relative, path in input_files.items()
        if path.exists()
    }

    v2_hashes = {}
    for path in v2_files:
        relative = path.relative_to(ROOT).as_posix()
        if relative == "data/ml/freeze_v2/freeze_metadata.json":
            continue
        v2_hashes[relative] = canonical_hash(path)

    metadata = {
        "schema_version": "1.0",
        "pipeline_version": "phase3c-incident-closure-v2",
        "dataset_version": "nqcomp-2027-v1",
        "population_version": "phase3c-prospective-30-v2",
        "canonical_digest": "LF-normalised SHA-256",
        "generation_date": "2026-12-15",
        "protocol_approval_record": "docs/revision/phase3c/JOINT_APPROVAL_RECORD_V2.md",
        "excluded_graph_id": "G0101",
        "replacement_graph_id": "G0131",
        "prospective_graphs": "G0131 + G0102-G0130 (30 graphs, no outcomes used)",
        "historical_training_graphs": "G0001-G0100 (all 100 historical graphs)",
        "historical_training_graph_count": 100,
        "models": ["M1", "M2", "M3", "M4", "M5"],
        "model_artifacts_unchanged_from_v1": True,
        "no_retraining_or_tuning": True,
        "no_qaoa_outcomes_used": True,
        "m2_rule": "same frozen historical-only family-and-size rule; fallback M1",
        "experiment_config_hash": experiment_config_hash(),
        "v1_model_hashes": v1_model_hashes,
        "v1_preserved_hashes": v1_preserved,
        "input_hashes": input_hashes,
        "v2_output_hashes": v2_hashes,
        "v2_manifest_sha256": raw_hash(V2_MANIFEST),
        "v2_seed_manifest_sha256": raw_hash(V2_SEED_MANIFEST),
        "v2_rejections_sha256": raw_hash(V2_REJECTIONS),
    }
    (V2_FREEZE / "freeze_metadata.json").write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    print("v2 predictions generated")
    for path in sorted(V2_FREEZE.rglob("*")):
        if path.is_file():
            print(f"  {raw_hash(path)}  {path.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
