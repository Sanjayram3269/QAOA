"""Independent verifier for the incident-closure v2 prediction replacement.

Checks:
- v1 model hashes unchanged against the preserved v1 ARTIFACT_MANIFEST.json.
- v2 selection files: 180 rows, exact 30-graph set (G0131 + G0102-G0130),
  no G0101, no duplicate keys, no forbidden outcome columns.
- v2 prediction files: 1,080 rows, 36 candidates per graph, no NaN.
- G0102-G0130 rows equal v1 exactly.
- M3-M5 selections agree with argmax of their prediction files under budget.
- G0131 enhanced features recompute from the v2 edge list.
- M4 and M5 G0131 predictions recompute from the frozen model artifacts.

Writes data/ml/freeze_v2/prediction_verification_report.json.
"""
from __future__ import annotations

import hashlib
import json
import pickle
import sys
from pathlib import Path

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
)
from src.provenance import canonical_sha256_file  # noqa: E402

PHASE = ROOT / "docs" / "revision" / "phase3c"
V2_MANIFEST = PHASE / "graphs" / "prospective_graph_manifest_v2.csv"
V2_SEED_MANIFEST = PHASE / "seeds" / "seed_manifest_v2.csv"
V1_ARTIFACT_MANIFEST = PHASE / "ARTIFACT_MANIFEST.json"
V1_FREEZE = ROOT / "data" / "ml" / "freeze"
V2_FREEZE = ROOT / "data" / "ml" / "freeze_v2"
V1_MODELS = V1_FREEZE / "models"
V1_PREDS = V1_FREEZE / "predictions"
V2_PREDS = V2_FREEZE / "predictions"
REPORT = V2_FREEZE / "prediction_verification_report.json"

SELECTION_FILES = [
    "M1_selections.csv",
    "M2_selections.csv",
    "M3_selections.csv",
    "M4_selections.csv",
    "M5_selections.csv",
]
PREDICTION_FILES = [
    "M3_predictions.csv",
    "M4_predictions.csv",
    "M5_predictions.csv",
]
MODEL_FILES = [
    "M1_fixed.pkl",
    "M1_fixed_choices.csv",
    "M2_rule.pkl",
    "M2_rule_choices.csv",
    "M3_nearest_neighbor.pkl",
    "M4_extra_trees.pkl",
    "M5_pairwise_logistic.pkl",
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


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical_sha(path: Path) -> str:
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


def expected_graph_ids() -> list[str]:
    return ["G0131"] + [f"G{i:04d}" for i in range(102, 131)]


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


def main() -> int:
    checks: list[dict] = []
    failures: list[str] = []

    def check(name: str, condition: bool, detail: str = "") -> None:
        checks.append({"check": name, "passed": bool(condition), "detail": detail})
        if not condition:
            failures.append(name if not detail else f"{name}: {detail}")

    ids = expected_graph_ids()
    v2_manifest = pd.read_csv(V2_MANIFEST)
    check("v2_manifest_row_count", len(v2_manifest) == 30, str(len(v2_manifest)))
    check(
        "v2_manifest_graph_set",
        list(v2_manifest["graph_id"].astype(str)) == ids,
    )
    check("v2_manifest_no_g0101", "G0101" not in set(v2_manifest["graph_id"].astype(str)))

    # v1 model hashes unchanged.
    artifact_manifest = json.loads(V1_ARTIFACT_MANIFEST.read_text(encoding="utf-8"))
    model_entries = {
        Path(item["path"]).name: item["sha256"]
        for item in artifact_manifest["artifacts"]["models"]
    }
    for name in MODEL_FILES:
        path = V1_MODELS / name
        check(f"v1_model_present_{name}", path.exists())
        if path.exists():
            digest = canonical_sha(path)
            if name in model_entries:
                check(
                    f"v1_model_hash_{name}",
                    digest == model_entries[name],
                    f"{digest} != {model_entries[name]}",
                )

    # Selection and prediction file checks.
    for name in SELECTION_FILES:
        path = V2_PREDS / name
        check(f"selection_exists_{name}", path.exists())
        if not path.exists():
            continue
        frame = pd.read_csv(path)
        v1_frame = pd.read_csv(V1_PREDS / name)
        check(f"selection_columns_{name}", list(frame.columns) == list(v1_frame.columns))
        check(f"selection_rows_{name}", len(frame) == 180, str(len(frame)))
        check(
            f"selection_graph_set_{name}",
            set(frame["graph_id"].astype(str)) == set(ids),
        )
        check(
            f"selection_no_g0101_{name}",
            "G0101" not in set(frame["graph_id"].astype(str)),
        )
        key = ["graph_id", "noise_condition", "budget"]
        check(
            f"selection_unique_keys_{name}",
            not frame.duplicated(subset=key).any(),
        )
        check(
            f"selection_no_forbidden_columns_{name}",
            FORBIDDEN_COLUMNS.isdisjoint(set(frame.columns)),
        )
        retained = frame[frame["graph_id"].astype(str) != "G0131"].reset_index(drop=True)
        v1_retained = v1_frame[v1_frame["graph_id"].astype(str) != "G0101"].reset_index(drop=True)
        try:
            pd.testing.assert_frame_equal(retained, v1_retained, check_dtype=False)
            check(f"selection_retained_equal_v1_{name}", True)
        except AssertionError as exc:
            check(f"selection_retained_equal_v1_{name}", False, str(exc)[:200])

    for name in PREDICTION_FILES:
        path = V2_PREDS / name
        check(f"prediction_exists_{name}", path.exists())
        if not path.exists():
            continue
        frame = pd.read_csv(path)
        v1_frame = pd.read_csv(V1_PREDS / name)
        check(f"prediction_columns_{name}", list(frame.columns) == list(v1_frame.columns))
        check(f"prediction_rows_{name}", len(frame) == 1080, str(len(frame)))
        check(
            f"prediction_graph_set_{name}",
            set(frame["graph_id"].astype(str)) == set(ids),
        )
        check(
            f"prediction_no_g0101_{name}",
            "G0101" not in set(frame["graph_id"].astype(str)),
        )
        check(
            f"prediction_no_nan_{name}",
            not frame["predicted_quality"].isna().any(),
        )
        check(
            f"prediction_no_forbidden_columns_{name}",
            FORBIDDEN_COLUMNS.isdisjoint(set(frame.columns)),
        )
        counts = frame.groupby("graph_id").size()
        check(
            f"prediction_36_candidates_per_graph_{name}",
            bool((counts == 36).all() and len(counts) == 30),
        )
        retained = frame[frame["graph_id"].astype(str) != "G0131"].reset_index(drop=True)
        v1_retained = v1_frame[v1_frame["graph_id"].astype(str) != "G0101"].reset_index(drop=True)
        try:
            pd.testing.assert_frame_equal(retained, v1_retained, check_dtype=False)
            check(f"prediction_retained_equal_v1_{name}", True)
        except AssertionError as exc:
            check(f"prediction_retained_equal_v1_{name}", False, str(exc)[:200])

    # M3-M5 selections agree with argmax under the budget filter.
    shots_by_config = {c.config_id: c.shots for c in CONFIGURATIONS}
    for name in PREDICTION_FILES:
        pred_name = name.replace("predictions", "selections")
        pred_path = V2_PREDS / name
        sel_path = V2_PREDS / pred_name
        if not pred_path.exists() or not sel_path.exists():
            continue
        preds = pd.read_csv(pred_path)
        sels = pd.read_csv(sel_path)
        ok = True
        detail = ""
        for row in sels.itertuples(index=False):
            gid = str(row.graph_id)
            noise = str(row.noise_condition)
            budget = str(row.budget)
            limit = BUDGETS[budget]
            candidates = preds[
                (preds["graph_id"].astype(str) == gid)
                & (preds["noise_condition"].astype(str) == noise)
            ].copy()
            candidates["_shots"] = candidates["config_id"].astype(str).map(shots_by_config)
            feasible = candidates[candidates["_shots"] <= limit]
            best = feasible.loc[feasible["predicted_quality"].idxmax()]
            if str(best["config_id"]) != str(row.selected_config_id):
                ok = False
                detail = f"{gid}/{noise}/{budget}"
                break
        check(f"selection_argmax_consistent_{pred_name}", ok, detail)

    # v2 features recompute from the v2 edge list.
    from src.features import parse_edge_list

    manifest_hash_ok = True
    manifest_hash_detail = ""
    for row in v2_manifest.itertuples(index=False):
        pairs = parse_edge_list(str(row.edge_list))
        edge_text = ";".join(f"{u}-{v}" for u, v in pairs)
        payload = (
            f"nqcomp2027-maxcut-graph-v1|n={int(row.num_nodes)}"
            f"|edges={edge_text}"
        )
        actual = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        if actual != str(row.graph_hash):
            manifest_hash_ok = False
            manifest_hash_detail = f"{row.graph_id}: {actual} != {row.graph_hash}"
            break
    check(
        "v2_edge_list_manifest_hash_matches",
        manifest_hash_ok,
        manifest_hash_detail,
    )

    meta = v2_manifest[
        ["graph_id", "family", "num_nodes", "num_edges", "graph_seed", "edge_list"]
    ].rename(columns={"family": "graph_family"})
    recomputed = build_enhanced_graph_features(meta)
    frozen_features = pd.read_csv(V2_FREEZE / "prospective_enhanced_features.csv")
    check(
        "v2_enhanced_features_graph_set",
        sorted(frozen_features["graph_id"].astype(str)) == sorted(ids)
        and sorted(recomputed["graph_id"].astype(str)) == sorted(ids),
    )
    merged = recomputed.merge(
        frozen_features,
        on="graph_id",
        suffixes=("_recomputed", "_frozen"),
    )
    feat_cols = [
        c for c in frozen_features.columns if c != "graph_id"
    ]
    ok = True
    detail = ""
    for column in feat_cols:
        if not np.allclose(
            merged[f"{column}_recomputed"].astype(float),
            merged[f"{column}_frozen"].astype(float),
            rtol=0.0,
            atol=1e-12,
        ):
            ok = False
            detail = column
            break
    check("v2_enhanced_features_recompute_from_edge_list", ok, detail)

    # M4/M5 G0131 predictions recompute from frozen models.
    pros_g131 = build_prospective_candidates(
        frozen_features, v2_manifest[v2_manifest["graph_id"].astype(str) == "G0131"]
    )
    with open(V1_MODELS / "M4_extra_trees.pkl", "rb") as handle:
        m4_model = pickle.load(handle)
    m4_scores = dict(
        zip(
            zip(pros_g131["noise_condition"].astype(str), pros_g131["config_id"].astype(str)),
            m4_model.predict(pros_g131[FEATURE_SETS["full"].columns]),
        )
    )
    m4_preds = pd.read_csv(V2_PREDS / "M4_predictions.csv")
    m4_g131 = m4_preds[m4_preds["graph_id"].astype(str) == "G0131"]
    ok = len(m4_g131) == 36
    detail = ""
    for row in m4_g131.itertuples(index=False):
        key = (str(row.noise_condition), str(row.config_id))
        if not np.isclose(float(row.predicted_quality), float(m4_scores[key]), rtol=0.0, atol=1e-12):
            ok = False
            detail = str(key)
            break
    check("m4_g0131_predictions_recompute", ok, detail)

    with open(V1_MODELS / "M5_pairwise_logistic.pkl", "rb") as handle:
        m5_ranker = pickle.load(handle)
    m5_array = m5_ranker.utilities(pros_g131)
    m5_scores = dict(
        zip(
            zip(pros_g131["noise_condition"].astype(str), pros_g131["config_id"].astype(str)),
            m5_array,
        )
    )
    m5_preds = pd.read_csv(V2_PREDS / "M5_predictions.csv")
    m5_g131 = m5_preds[m5_preds["graph_id"].astype(str) == "G0131"]
    ok = len(m5_g131) == 36
    detail = ""
    for row in m5_g131.itertuples(index=False):
        key = (str(row.noise_condition), str(row.config_id))
        if not np.isclose(float(row.predicted_quality), float(m5_scores[key]), rtol=0.0, atol=1e-12):
            ok = False
            detail = str(key)
            break
    check("m5_g0131_predictions_recompute", ok, detail)

    # Metadata and manifest consistency.
    metadata = json.loads((V2_FREEZE / "freeze_metadata.json").read_text(encoding="utf-8"))
    check(
        "metadata_excluded_graph",
        metadata.get("excluded_graph_id") == "G0101",
    )
    check(
        "metadata_replacement_graph",
        metadata.get("replacement_graph_id") == "G0131",
    )
    check(
        "metadata_v2_manifest_sha256",
        metadata.get("v2_manifest_sha256") == sha256_file(V2_MANIFEST),
    )
    check(
        "metadata_v2_seed_manifest_sha256",
        metadata.get("v2_seed_manifest_sha256") == sha256_file(V2_SEED_MANIFEST),
    )
    for relative, digest in metadata.get("v2_output_hashes", {}).items():
        target = ROOT / relative
        check(
            f"metadata_output_hash_{Path(relative).name}",
            target.exists() and canonical_sha(target) == digest,
        )

    payload = {
        "record_type": "phase3c_incident_closure_v2_prediction_verification",
        "date": "2026-12-15",
        "population_version": "phase3c-prospective-30-v2",
        "excluded_graph_id": "G0101",
        "replacement_graph_id": "G0131",
        "checks_total": len(checks),
        "checks_passed": sum(item["passed"] for item in checks),
        "failures": failures,
        "passed": not failures,
        "checks": checks,
        "verified_files": {
            relative: canonical_sha(ROOT / relative)
            for relative in [
                "docs/revision/phase3c/graphs/prospective_graph_manifest_v2.csv",
                "docs/revision/phase3c/seeds/seed_manifest_v2.csv",
                "data/ml/freeze_v2/prospective_enhanced_features.csv",
            ]
            + [f"data/ml/freeze_v2/predictions/{name}" for name in SELECTION_FILES + PREDICTION_FILES]
            + ["data/ml/freeze_v2/models/M2_rule_prospective_choices.csv"]
            + [f"data/ml/freeze/models/{name}" for name in MODEL_FILES]
        },
    }
    REPORT.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    for failure in failures:
        print(f"FAIL {failure}")
    print(
        f"v2 prediction verification: {payload['checks_passed']}/"
        f"{payload['checks_total']} checks passed; {len(failures)} failure(s)"
    )
    print(f"report sha256: {sha256_file(REPORT)}")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
