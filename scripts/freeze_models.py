"""Phase 3C.4: Train historical-only models M1-M5 and generate prospective predictions."""
from __future__ import annotations

import hashlib
import json
import pickle
import sys
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.configurations import CONFIGURATIONS
from src.ml_selector import (
    BUDGETS,
    FEATURE_SETS,
    GRAPH_FEATURES,
    TARGET,
    build_enhanced_graph_features as _behf,
    make_model,
    merge_graph_features,
)
from src.provenance import DATASET_VERSION, experiment_config_hash, current_git_commit, source_tree_hash
from src.revision_ml import (
    fixed_choices as revision_fixed_choices,
    rule_choices as revision_rule_choices,
)
from src.revision_ranker import PairwiseLogisticRanker

HIST_CSV = ROOT / "data/ml/splits/ml_performance_common.csv"
PROSPECTIVE_MANIFEST = ROOT / "docs/revision/phase3c/graphs/prospective_graph_manifest.csv"
OUTPUT_DIR = ROOT / "data/ml/freeze"
MODELS_DIR = OUTPUT_DIR / "models"
PREDS_DIR = OUTPUT_DIR / "predictions"
MODELS_DIR.mkdir(parents=True, exist_ok=True)
PREDS_DIR.mkdir(parents=True, exist_ok=True)

SEED = 2027


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def regenerate_historical_enhanced() -> pd.DataFrame:
    hist = pd.read_csv(HIST_CSV)
    graph_meta = hist[["graph_id", "graph_family", "num_nodes", "num_edges", "graph_seed"]].drop_duplicates()
    rows = []
    for _, r in graph_meta.iterrows():
        family = str(r["graph_family"])
        nodes = int(r["num_nodes"])
        seed = int(r["graph_seed"])
        if family == "erdos_renyi":
            g = nx.gnp_random_graph(nodes, 0.35, seed=seed)
        else:
            g = nx.random_regular_graph(4, nodes, seed=seed)
        g = nx.convert_node_labels_to_integers(g, ordering="sorted")
        edges = ";".join(f"{u}-{v}" for u, v in sorted(g.edges()))
        rows.append({
            "graph_id": r["graph_id"],
            "graph_family": family,
            "num_nodes": nodes,
            "num_edges": int(r["num_edges"]),
            "graph_seed": seed,
            "edge_list": edges,
        })
    meta_df = pd.DataFrame(rows)
    enhanced = _behf(meta_df)
    return enhanced


def compute_prospective_enhanced():
    manifest = pd.read_csv(PROSPECTIVE_MANIFEST)
    meta = manifest[["graph_id", "family", "num_nodes", "num_edges", "graph_seed", "edge_list"]].copy()
    meta = meta.rename(columns={"family": "graph_family"})
    enhanced = _behf(meta)
    return enhanced, manifest


def build_prospective_candidates(enhanced, manifest):
    rows = []
    for _, g_row in manifest.iterrows():
        graph_id = g_row["graph_id"]
        family = g_row["family"]
        nodes = int(g_row["num_nodes"])
        enh = enhanced[enhanced["graph_id"] == graph_id].iloc[0]
        for config in CONFIGURATIONS:
            for noise in ["N0", "N1", "N2"]:
                row = {
                    "graph_id": graph_id,
                    "graph_family": family,
                    "num_nodes": nodes,
                    "num_edges": int(g_row["num_edges"]),
                    "config_id": config.config_id,
                    "depth": config.depth,
                    "optimizer": config.optimizer,
                    "shots": config.shots,
                    "noise_condition": noise,
                    "density": float(g_row["density"]) if "density" in g_row.index else None,
                }
                for feat in GRAPH_FEATURES:
                    if feat in ("num_nodes", "num_edges"):
                        row[feat] = enh[feat] if feat in enh else (nodes if feat == "num_nodes" else int(g_row["num_edges"]))
                    elif feat == "density":
                        row[feat] = float(g_row["density"]) if "density" in g_row.index else float(enh.get("density", 0))
                    else:
                        row[feat] = float(enh[feat]) if feat in enh else 0.0
                if row["density"] is None:
                    row["density"] = row["num_edges"] * 2.0 / (row["num_nodes"] * (row["num_nodes"] - 1))
                row[TARGET] = 0.0
                rows.append(row)
    return pd.DataFrame(rows)


def select_best_per_budget(preds_df, score_col):
    results = []
    for budget_name, limit in BUDGETS.items():
        feasible = preds_df[preds_df["shots"] <= limit].copy()
        for (gid, noise), grp in feasible.groupby(["graph_id", "noise_condition"]):
            best_idx = grp[score_col].idxmax()
            best = grp.loc[best_idx]
            results.append({
                "graph_id": gid,
                "noise_condition": noise,
                "budget": budget_name,
                "selected_config_id": best["config_id"],
                "predicted_score": float(best[score_col]),
            })
    return pd.DataFrame(results)


def main():
    print("Regenerating historical graphs...")
    hist_enhanced = regenerate_historical_enhanced()
    hist_enhanced.to_csv(OUTPUT_DIR / "historical_enhanced_features.csv", index=False)
    hist = pd.read_csv(HIST_CSV)
    hist = merge_graph_features(hist, hist_enhanced)
    print(f"Historical data: {hist.shape}")

    full_features = FEATURE_SETS["full"]

    print("Computing M1 (Fixed)...")
    m1_choices = revision_fixed_choices(hist, hist)
    m1_choices.to_csv(MODELS_DIR / "M1_fixed_choices.csv", index=False)
    with open(MODELS_DIR / "M1_fixed.pkl", "wb") as f:
        pickle.dump({"choices": m1_choices, "method": "M1_fixed"}, f)
    print("  M1 saved.")

    print("Computing M2 (Rule)...")
    m2_choices = revision_rule_choices(hist, hist)
    m2_choices.to_csv(MODELS_DIR / "M2_rule_choices.csv", index=False)
    m2_artifact = {
        "choices": m2_choices,
        "method": "M2_rule",
        "rule": "best config per (graph_family, num_nodes, noise_condition, budget); "
                "fallback to M1 fixed when fewer than 3 training graphs support cell",
        "min_graphs": 3,
    }
    with open(MODELS_DIR / "M2_rule.pkl", "wb") as f:
        pickle.dump(m2_artifact, f)
    print("  M2 saved.")

    print("Fitting M3 (NearestNeighbor)...")
    train_graphs = hist[["graph_id"] + GRAPH_FEATURES].drop_duplicates("graph_id")
    scaler = StandardScaler().fit(train_graphs[GRAPH_FEATURES])
    m3_artifact = {"scaler": scaler, "train_graph_features": train_graphs, "k": 5, "method": "M3_nearest"}
    with open(MODELS_DIR / "M3_nearest_neighbor.pkl", "wb") as f:
        pickle.dump(m3_artifact, f)
    print("  M3 saved.")

    print("Training M4 (ExtraTrees)...")
    m4_model = make_model("extra_trees", full_features, SEED)
    m4_model.named_steps["model"].set_params(n_estimators=500)
    m4_model.fit(hist[full_features.columns], hist[TARGET])
    with open(MODELS_DIR / "M4_extra_trees.pkl", "wb") as f:
        pickle.dump(m4_model, f)
    print("  M4 saved.")

    print("Training M5 (PairwiseLogisticRanker)...")
    m5_ranker = PairwiseLogisticRanker(seed=SEED, C=1.0, max_iter=1000)
    m5_ranker.fit(hist)
    with open(MODELS_DIR / "M5_pairwise_logistic.pkl", "wb") as f:
        pickle.dump(m5_ranker, f)
    print("  M5 saved.")

    print("Computing prospective features...")
    pros_enhanced, pros_manifest = compute_prospective_enhanced()
    pros_enhanced.to_csv(OUTPUT_DIR / "prospective_enhanced_features.csv", index=False)
    pros_df = build_prospective_candidates(pros_enhanced, pros_manifest)
    print(f"  Prospective candidates: {pros_df.shape}")

    print("Generating M4 predictions...")
    m4_preds = pros_df[["graph_id", "noise_condition", "config_id", "shots"]].copy()
    m4_preds["predicted_quality"] = m4_model.predict(pros_df[full_features.columns])
    m4_preds["model_id"] = "M4_extra_trees"
    m4_preds.to_csv(PREDS_DIR / "M4_predictions.csv", index=False)
    m4_selections = select_best_per_budget(
        pros_df.assign(predicted_quality=m4_preds["predicted_quality"].values),
        "predicted_quality"
    )
    m4_selections["model_id"] = "M4_extra_trees"
    m4_selections.to_csv(PREDS_DIR / "M4_selections.csv", index=False)
    print("  M4 predictions saved.")

    print("Generating M5 predictions...")
    m5_scores = m5_ranker.utilities(pros_df)
    m5_preds = pros_df[["graph_id", "noise_condition", "config_id", "shots"]].copy()
    m5_preds["predicted_quality"] = m5_scores
    m5_preds["model_id"] = "M5_pairwise_logistic"
    m5_preds.to_csv(PREDS_DIR / "M5_predictions.csv", index=False)
    m5_selections = select_best_per_budget(
        pros_df.assign(predicted_quality=m5_scores),
        "predicted_quality"
    )
    m5_selections["model_id"] = "M5_pairwise_logistic"
    m5_selections.to_csv(PREDS_DIR / "M5_selections.csv", index=False)
    print("  M5 predictions saved.")

    print("Generating M3 predictions...")
    train_graphs = hist[["graph_id"] + GRAPH_FEATURES].drop_duplicates("graph_id")
    train_features = train_graphs[GRAPH_FEATURES].values
    train_ids_arr = train_graphs["graph_id"].values
    m3_rows = []
    for _, g_row in pros_manifest.iterrows():
        gid = g_row["graph_id"]
        enh = pros_enhanced[pros_enhanced["graph_id"] == gid].iloc[0]
        feat_vec = np.array([[float(enh[f]) if f in enh else 0.0 for f in GRAPH_FEATURES]])
        scaled = scaler.transform(feat_vec)
        train_scaled = scaler.transform(train_features)
        dists = np.linalg.norm(train_scaled - scaled, axis=1)
        order = np.lexsort((train_ids_arr, np.round(dists, 12)))
        neighbors = train_ids_arr[order[:5]]
        neighbor_data = hist[hist["graph_id"].isin(neighbors)]
        avg_quality = neighbor_data.groupby(["noise_condition", "config_id"])[TARGET].mean().reset_index()
        avg_quality = avg_quality.rename(columns={TARGET: "predicted_quality"})
        for _, aq in avg_quality.iterrows():
            m3_rows.append({
                "graph_id": gid,
                "noise_condition": aq["noise_condition"],
                "config_id": aq["config_id"],
                "predicted_quality": float(aq["predicted_quality"]),
            })
    m3_preds = pd.DataFrame(m3_rows)
    config_shots = {c.config_id: c.shots for c in CONFIGURATIONS}
    m3_preds["shots"] = m3_preds["config_id"].map(config_shots)
    m3_preds["model_id"] = "M3_nearest"
    m3_preds.to_csv(PREDS_DIR / "M3_predictions.csv", index=False)
    m3_sel_rows = []
    for budget_name, limit in BUDGETS.items():
        feasible = m3_preds[m3_preds["shots"] <= limit]
        for (gid, noise), grp in feasible.groupby(["graph_id", "noise_condition"]):
            best = grp.loc[grp["predicted_quality"].idxmax()]
            m3_sel_rows.append({
                "graph_id": gid,
                "noise_condition": noise,
                "budget": budget_name,
                "selected_config_id": best["config_id"],
                "predicted_score": float(best["predicted_quality"]),
                "model_id": "M3_nearest",
            })
    pd.DataFrame(m3_sel_rows).to_csv(PREDS_DIR / "M3_selections.csv", index=False)
    print("  M3 predictions saved.")

    print("Generating M1 selections...")
    # M1 is global: one config per (noise, budget). Deduplicate.
    m1_unique = m1_choices[["noise_condition", "budget", "selected_config_id"]].drop_duplicates()
    m1_sel_rows = []
    for _, row in m1_unique.iterrows():
        m1_sel_rows.append({
            "noise_condition": row["noise_condition"],
            "budget": row["budget"],
            "selected_config_id": row["selected_config_id"],
            "predicted_score": 0.0,
        })
    m1_all = []
    for gid in pros_manifest["graph_id"]:
        for r in m1_sel_rows:
            r2 = dict(r)
            r2["graph_id"] = gid
            r2["model_id"] = "M1_fixed"
            m1_all.append(r2)
    pd.DataFrame(m1_all).to_csv(PREDS_DIR / "M1_selections.csv", index=False)
    print("  M1 selections saved.")

    print("Generating M2 selections...")
    # Apply the family-and-size rule separately to each prospective graph.
    # Fall back to M1 only when the (family, size, noise, budget) cell has
    # fewer than the required number of supporting training graphs.
    m2_pros_choices = revision_rule_choices(hist, pros_df)
    m2_pros_choices = m2_pros_choices.copy()
    m2_pros_choices["predicted_score"] = 0.0
    m2_pros_choices["model_id"] = "M2_rule"
    m2_pros_choices = m2_pros_choices[
        ["graph_id", "noise_condition", "budget", "selected_config_id",
         "predicted_score", "model_id"]
    ]
    m2_pros_choices.to_csv(PREDS_DIR / "M2_selections.csv", index=False)
    m2_pros_choices.to_csv(MODELS_DIR / "M2_rule_prospective_choices.csv", index=False)
    print("  M2 selections saved.")

    metadata = {
        "dataset_version": DATASET_VERSION,
        "experiment_config_hash": experiment_config_hash(),
        "source_commit": current_git_commit(ROOT),
        "source_tree_hash": source_tree_hash(ROOT),
        "historical_training_graphs": "G0001-G0100 (all 100 historical graphs)",
        "historical_training_graph_count": 100,
        "prospective_graphs": "G0101-G0130 (30 graphs, no outcomes used)",
        "models": ["M1", "M2", "M3", "M4", "M5"],
        "m2_rule": "family-and-size rule applied per prospective graph; fallback M1",
    }
    with open(OUTPUT_DIR / "freeze_metadata.json", "w") as f:
        json.dump(metadata, f, indent=2)

    print("\nGenerated artifact hashes:")
    for p in sorted(MODELS_DIR.glob("*")):
        print(f"  {sha256_file(p)}  {p.relative_to(ROOT)}")
    for p in sorted(PREDS_DIR.glob("*")):
        print(f"  {sha256_file(p)}  {p.relative_to(ROOT)}")

    print("\nDone.")


if __name__ == "__main__":
    main()
