"""Phase 3C.6 entry point for the frozen prospective analysis.

Stages (all frozen before any outcome exists):
1. load raw seed-level quality attempts;
2. validate schema and identities;
3. resolve retry attempts;
4. determine successful seed-level candidate cells;
5. aggregate three-seed quality;
6. load and validate frozen model selections;
7. compute graph completeness and exclusions;
8. construct one common complete graph set for all four comparisons;
9. paired graph-level analysis;
10. bootstrap, sign-flip and Holm procedures;
11. primary and secondary outputs;
12. exclusion and full provenance reports.

This script does not execute QAOA and does not read a holdout outcome outside
the permitted prospective result ledger.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
import sys

sys.path.insert(0, str(ROOT))

from src.configurations import CONFIGURATIONS  # noqa: E402
from src.ml_selector import BUDGETS  # noqa: E402
from src.prospective import (  # noqa: E402,F401
    BASELINE,
    BOOTSTRAP_REPS,
    BOOTSTRAP_SEED,
    COMPLETE_CASE_THRESHOLD,
    METHODS,
    NOISE_CONDITIONS,
    QUALITY_METRIC,
    SEEDS,
    SIGNFLIP_REPS,
    SIGNFLIP_SEED,
    aggregate_quality,
    graph_level_matrix,
    holm,
    primary_analysis,
    resolve_attempts,
    run_pipeline,
    signflip_pvalues,
    validate_attempts,
)

PRED_DIR = ROOT / "data" / "ml" / "freeze" / "predictions"
MANIFEST = ROOT / "docs" / "revision" / "phase3c" / "graphs" / "prospective_graph_manifest.csv"

SYNTHETIC_METHOD_CONFIG = {
    "M1_fixed": "C01",
    "M2_rule": "C03",
    "M3_nearest": "C05",
    "M4_extra_trees": "C07",
    "M5_pairwise_logistic": "C09",
}


def _quality_value(graph_index: int, config_index: int) -> float:
    return 0.80 + 0.001 * graph_index + 0.01 * config_index


def build_synthetic_inputs(
    manifest_path: Path,
    output_dir: Path,
    *,
    n_graphs: int = 30,
) -> dict[str, Path]:
    """Write a deterministic complete synthetic dataset for an end-to-end check."""
    inputs = output_dir / "inputs"
    inputs.mkdir(parents=True, exist_ok=True)

    manifest = pd.read_csv(manifest_path).head(n_graphs)
    config_index = {c.config_id: i for i, c in enumerate(CONFIGURATIONS)}

    attempt_rows = []
    for g_index, row in enumerate(manifest.itertuples()):
        for config in CONFIGURATIONS:
            for noise in NOISE_CONDITIONS:
                for seed in SEEDS:
                    attempt_rows.append(
                        {
                            "dataset_version": "nqcomp-2027-v1",
                            "graph_id": row.graph_id,
                            "graph_hash": row.graph_hash,
                            "config_id": config.config_id,
                            "noise_condition": noise,
                            "qaoa_seed": seed,
                            "replicate_index": {1000: 0, 1001: 1, 1002: 2}[seed],
                            "run_id": f"SYN-{row.graph_id}-{config.config_id}-{noise}-{seed}",
                            "attempt_order": 1,
                            "run_status": "success",
                            "success": 1,
                            QUALITY_METRIC: _quality_value(
                                g_index, config_index[config.config_id]
                            ),
                        }
                    )
    attempts_path = inputs / "quality_attempts.csv"
    pd.DataFrame(attempt_rows).to_csv(attempts_path, index=False, lineterminator="\n")

    for method, config_id in SYNTHETIC_METHOD_CONFIG.items():
        rows = []
        for row in manifest.itertuples():
            for noise in NOISE_CONDITIONS:
                for budget in BUDGETS:
                    rows.append(
                        {
                            "graph_id": row.graph_id,
                            "noise_condition": noise,
                            "budget": budget,
                            "selected_config_id": config_id,
                            "predicted_score": 0.0,
                            "model_id": method,
                        }
                    )
        pd.DataFrame(rows).to_csv(
            inputs / f"{method.split('_')[0]}_selections.csv",
            index=False,
            lineterminator="\n",
        )

    for method, config_id in SYNTHETIC_METHOD_CONFIG.items():
        if method == "M1_fixed" or method == "M2_rule":
            continue
        rows = []
        for g_index, row in enumerate(manifest.itertuples()):
            for config in CONFIGURATIONS:
                for noise in NOISE_CONDITIONS:
                    rows.append(
                        {
                            "graph_id": row.graph_id,
                            "noise_condition": noise,
                            "config_id": config.config_id,
                            "predicted_quality": _quality_value(
                                g_index, config_index[config.config_id]
                            ),
                            "model_id": method,
                        }
                    )
        pd.DataFrame(rows).to_csv(
            inputs / f"{method.split('_')[0]}_predictions.csv",
            index=False,
            lineterminator="\n",
        )

    cost_rows = []
    for row in attempt_rows:
        cost_rows.append(
            {
                "run_id": row["run_id"],
                "parent_run_id": (
                    ""
                    if row["noise_condition"] == "N0"
                    else row["run_id"].replace(
                        f"-{row['noise_condition']}-", "-N0-"
                    )
                ),
                "attempt_order": 1,
                "graph_id": row["graph_id"],
                "config_id": row["config_id"],
                "noise_condition": row["noise_condition"],
                "qaoa_seed": row["qaoa_seed"],
                "replicate_index": row["replicate_index"],
                "optimizer_evaluations": 9,
                "circuit_executions": 10,
                "shots_per_circuit": next(
                    c.shots for c in CONFIGURATIONS if c.config_id == row["config_id"]
                ),
                "recorded_shot_budget": 512,
                "total_executed_shots": 10
                * next(
                    c.shots for c in CONFIGURATIONS if c.config_id == row["config_id"]
                ),
                "wall_seconds": 1.0,
                "run_status": "success",
            }
        )
    cost_path = inputs / "cost_ledger.csv"
    pd.DataFrame(cost_rows).to_csv(cost_path, index=False, lineterminator="\n")

    return {
        "quality_attempts": attempts_path,
        "pred_dir": inputs,
        "cost_ledger": cost_path,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--quality-attempts",
        type=Path,
        help="CSV of raw seed-level quality attempts",
    )
    parser.add_argument("--cost-ledger", type=Path, default=None)
    parser.add_argument("--pred-dir", type=Path, default=PRED_DIR)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "data" / "ml" / "freeze" / "analysis",
    )
    parser.add_argument("--bootstrap-reps", type=int, default=BOOTSTRAP_REPS)
    parser.add_argument("--signflip-reps", type=int, default=SIGNFLIP_REPS)
    parser.add_argument(
        "--threshold", type=int, default=COMPLETE_CASE_THRESHOLD
    )
    parser.add_argument(
        "--synthetic-demo",
        action="store_true",
        help="Generate a complete synthetic dataset and run every stage",
    )
    parser.add_argument("--n-synthetic-graphs", type=int, default=30)
    args = parser.parse_args(argv)

    pred_dir = args.pred_dir
    if args.synthetic_demo:
        generated = build_synthetic_inputs(
            args.manifest, args.output, n_graphs=args.n_synthetic_graphs
        )
        quality_attempts = generated["quality_attempts"]
        pred_dir = generated["pred_dir"]
        cost_ledger = generated["cost_ledger"]
    else:
        if args.quality_attempts is None:
            parser.error("--quality-attempts is required without --synthetic-demo")
        quality_attempts = args.quality_attempts
        cost_ledger = args.cost_ledger

    outputs = run_pipeline(
        quality_attempts=quality_attempts,
        pred_dir=pred_dir,
        manifest_path=args.manifest,
        output_dir=args.output,
        cost_ledger=cost_ledger,
        bootstrap_reps=args.bootstrap_reps,
        signflip_reps=args.signflip_reps,
        threshold=args.threshold,
    )

    primary = outputs["primary"]
    manifest = outputs["analysis_manifest"]
    print(f"Complete graphs: {manifest['n_complete_graphs']} / {manifest['expected_graphs']}")
    print(f"Excluded graphs: {manifest['n_excluded_graphs']}")
    print(f"Analysis status: {manifest['analysis_status']}")
    print(
        primary[
            [
                "comparison",
                "n_graphs",
                "mean_paired_difference",
                "ci95_low",
                "ci95_high",
                "signflip_p_holm",
            ]
        ].to_string(index=False)
    )
    print(f"Wrote outputs to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
