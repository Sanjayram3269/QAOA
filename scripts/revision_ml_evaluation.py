"""Run exploratory major-revision ML analysis without changing frozen artifacts."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.ml_selector import build_enhanced_graph_features, merge_graph_features  # noqa: E402
from src.revision_ml import (  # noqa: E402
    evaluate, leakage_diagnostic, paired_graph_summary, seed_sensitivity,
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def display_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path.resolve())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data/ml/splits/ml_performance_common.csv")
    parser.add_argument("--seed-input", type=Path, default=ROOT / "data/ml/ml_seed_level_performance.csv")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data/ml/revision/neha_ml")
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--seed", type=int, default=2027)
    parser.add_argument("--trees", type=int, default=500)
    parser.add_argument("--bootstrap-repetitions", type=int, default=2000)
    parser.add_argument("--skip-leakage-diagnostic", action="store_true")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    data = pd.read_csv(args.input)
    # Graphs are reconstructed from manifest seeds; never from QAOA outcomes.
    data = merge_graph_features(data, build_enhanced_graph_features(data))
    cases, folds, summary, assignments = evaluate(data, args.folds, args.repeats, args.seed, args.trees)
    paired = paired_graph_summary(cases, args.seed, args.bootstrap_repetitions)
    seeds = seed_sensitivity(cases, pd.read_csv(args.seed_input))
    outputs = {"case_decisions.csv": cases, "fold_results.csv": folds,
               "method_summary.csv": summary, "test_fold_assignments.csv": assignments,
               "paired_graph_differences.csv": paired, "seed_sensitivity.csv": seeds}
    if not args.skip_leakage_diagnostic:
        outputs["leakage_diagnostic.csv"] = leakage_diagnostic(data, args.seed, min(args.trees, 200))
    for name, frame in outputs.items():
        frame.to_csv(args.output_dir / name, index=False)
    manifest = {
        "status": "exploratory_existing_100_graphs_not_independent_confirmation",
        "reason": "The original test set and earlier selector choices have already been inspected.",
        "input": display_path(args.input), "input_sha256": digest(args.input),
        "seed_input": display_path(args.seed_input), "seed_input_sha256": digest(args.seed_input),
        "split_unit": "graph_id", "strata": ["graph_family", "num_nodes"],
        "folds": args.folds, "repeats": args.repeats, "random_seed": args.seed,
        "selector": "previously specified ExtraTrees/full features; no outer-fold tuning",
        "trees": args.trees,
        "baselines": ["train-only fixed", "train-only family/size rule with fixed fallback", "five nearest training graphs"],
        "budget": "shots per circuit, not total executed shots",
        "paired_ci": "descriptive graph bootstrap; repeated folds are not independent graphs",
        "leakage_diagnostic": "row-level RMSE only; not a selector comparison or model-selection input",
        "raw_experiment_files_read_or_modified": False,
        "outputs": list(outputs),
    }
    (args.output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(summary.to_string(index=False))
    print("\nPaired graph differences (descriptive):")
    print(paired.to_string(index=False))
    print(f"\nWrote revision-only artifacts to {args.output_dir}")


if __name__ == "__main__":
    main()
