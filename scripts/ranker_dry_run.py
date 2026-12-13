"""One-fold ranker feasibility check on existing, already-inspected graphs."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.ml_selector import build_enhanced_graph_features, merge_graph_features  # noqa: E402
from src.revision_ml import graph_folds, score_choices, validate_population  # noqa: E402
from src.revision_ranker import PairwiseLogisticRanker  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data/ml/splits/ml_performance_common.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "data/ml/revision/neha_ml/ranker_dry_run.json")
    args = parser.parse_args()
    data = pd.read_csv(args.input)
    data = merge_graph_features(data, build_enhanced_graph_features(data))
    validate_population(data)
    repeat, fold, train_ids, test_ids = next(graph_folds(data, n_splits=5, repeats=1, seed=2027))
    train = data[data["graph_id"].isin(train_ids)].copy()
    test = data[data["graph_id"].isin(test_ids)].copy()
    ranker = PairwiseLogisticRanker(seed=2027)
    start = perf_counter()
    ranker.fit(train)
    total_fit_seconds = perf_counter() - start
    decisions = ranker.choose(test)
    scored = score_choices(test, decisions, "pairwise_logistic")
    result = {
        "status": "one_fold_retrospective_feasibility_only_not_model_selection",
        "input_sha256": hashlib.sha256(args.input.read_bytes()).hexdigest(),
        "repeat": repeat, "fold": fold,
        "train_graphs": len(train_ids), "held_out_graphs": len(test_ids),
        "fit_report": asdict(ranker.fit_report_),
        "total_fit_seconds_excluding_graph_feature_reconstruction": total_fit_seconds,
        "decision_cases": len(scored),
        "mean_quality": float(scored["quality"].mean()),
        "mean_feasible_oracle_regret": float(scored["regret"].mean()),
        "prospective_holdout_used": False,
        "raw_qaoa_files_read_or_modified": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
