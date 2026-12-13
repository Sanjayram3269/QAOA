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


def normalized_digest(path: Path) -> str:
    """A cross-platform content hash insensitive to CRLF versus LF."""
    normalized = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(normalized).hexdigest()


def display_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path.resolve())


def validate_frozen_revision_input(data: pd.DataFrame) -> None:
    expected_ids = {f"G{i:04d}" for i in range(1, 101)}
    if "graph_id" not in data or len(data) != 3600 or set(data["graph_id"]) != expected_ids:
        raise ValueError("Expected the frozen complete 100-graph, 3600-row revision population")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data/ml/splits/ml_performance_common.csv")
    parser.add_argument("--seed-input", type=Path, default=ROOT / "data/ml/ml_seed_level_performance.csv")
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--seed", type=int, default=2027)
    parser.add_argument("--trees", type=int, default=500)
    parser.add_argument("--bootstrap-repetitions", type=int, default=2000)
    parser.add_argument("--skip-leakage-diagnostic", action="store_true")
    parser.add_argument("--include-ranker", action="store_true",
                        help="Add the approved fixed-C pairwise baseline without tuning it")
    args = parser.parse_args()
    if args.output_dir is None:
        folder = "neha_ml_pairwise" if args.include_ranker else "neha_ml"
        args.output_dir = ROOT / "data/ml/revision" / folder
    data = pd.read_csv(args.input)
    validate_frozen_revision_input(data)
    # Graphs are reconstructed from manifest seeds; never from QAOA outcomes.
    data = merge_graph_features(data, build_enhanced_graph_features(data))
    cases, folds, summary, assignments, provenance = evaluate(
        data, args.folds, args.repeats, args.seed, args.trees, args.include_ranker
    )
    paired = paired_graph_summary(cases, args.seed, args.bootstrap_repetitions)
    seed_rows = pd.read_csv(args.seed_input)
    if set(seed_rows["run_seed"]) != {1000, 1001}:
        raise ValueError("Expected the original two run seeds 1000 and 1001")
    seeds = seed_sensitivity(cases, seed_rows)
    outputs = {"case_decisions.csv": cases, "fold_results.csv": folds,
               "method_summary.csv": summary, "test_fold_assignments.csv": assignments,
               "fold_provenance.csv": provenance,
               "paired_graph_differences.csv": paired, "seed_sensitivity.csv": seeds}
    if not args.skip_leakage_diagnostic:
        outputs["leakage_diagnostic.csv"] = leakage_diagnostic(data, args.seed, args.trees)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, frame in outputs.items():
        frame.to_csv(args.output_dir / name, index=False)
    manifest = {
        "status": "exploratory_existing_100_graphs_not_independent_confirmation",
        "reason": "The original test set and earlier selector choices have already been inspected.",
        "input": display_path(args.input), "input_sha256_raw_bytes": digest(args.input),
        "input_sha256_lf_normalized": normalized_digest(args.input),
        "seed_input": display_path(args.seed_input), "seed_input_sha256_raw_bytes": digest(args.seed_input),
        "seed_input_sha256_lf_normalized": normalized_digest(args.seed_input),
        "source_sha256_lf_normalized": {
            display_path(ROOT / source): normalized_digest(ROOT / source)
            for source in ("scripts/revision_ml_evaluation.py", "src/revision_ml.py",
                           "src/revision_ranker.py", "src/ml_selector.py")
        },
        "population_graphs": 100, "population_rows": 3600,
        "split_unit": "graph_id", "strata": ["graph_family", "num_nodes"],
        "folds": args.folds, "repeats": args.repeats,
        "fold_generator": "RepeatedStratifiedKFold on sorted graph IDs",
        "fold_random_seed": args.seed,
        "per_fold_model_seed": "fold_random_seed + repeat * folds + fold",
        "fold_provenance_file": "fold_provenance.csv",
        "qaoa_run_seeds": sorted(int(s) for s in seed_rows["run_seed"].unique()),
        "selector": "previously specified ExtraTrees/full features; no outer-fold tuning",
        "trees": args.trees,
        "leakage_diagnostic_trees": None if args.skip_leakage_diagnostic else args.trees,
        "baselines": ["train-only fixed", "train-only family/size rule with fixed fallback",
                      "five nearest training graphs"] + (["pairwise logistic C=1"] if args.include_ranker else []),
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
