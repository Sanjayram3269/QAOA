"""Phase 3C — Frozen prospective statistical analysis (pre-declared).

Reads the permitted prospective raw-result ledger AFTER execution and the
frozen prediction selections, then produces the four pre-declared primary
comparisons (M2/M3/M4/M5 each versus M1) plus secondary analyses.

This script must not be run before the prospective raw-result ledger exists.
It does not train or tune any model. It does not read prospective outcomes
during the pre-outcome freeze stage.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PRED_DIR = ROOT / "data" / "ml" / "freeze" / "predictions"
MANIFEST = ROOT / "docs" / "revision" / "phase3c" / "graphs" / "prospective_graph_manifest.csv"

METHODS = ["M2_rule", "M3_nearest", "M4_extra_trees", "M5_pairwise_logistic"]
BASELINE = "M1_fixed"
BOOTSTRAP_REPS = 2000
BOOTSTRAP_SEED = 2027
SIGNFLIP_REPS = 1_000_000
SIGNFLIP_SEED = 20271213
COMPLETE_CASE_THRESHOLD = 24


def quality_column(ledger: pd.DataFrame) -> str:
    for c in ["quality", "mean_expected_approximation_ratio",
              "expected_approximation_ratio", "selected_quality"]:
        if c in ledger.columns:
            return c
    raise ValueError("Ledger lacks a quality column")


def load_ledger(path: Path) -> pd.DataFrame:
    ledger = pd.read_csv(path)
    qcol = quality_column(ledger)
    if qcol != "quality":
        ledger = ledger.rename(columns={qcol: "quality"})
    required = {"graph_id", "noise_condition", "config_id", "quality"}
    missing = required - set(ledger.columns)
    if missing:
        raise ValueError(f"Ledger missing columns: {sorted(missing)}")
    return ledger[["graph_id", "noise_condition", "config_id", "quality"]].copy()


def resolve_selections(pred_dir: Path, ledger: pd.DataFrame) -> pd.DataFrame:
    """Join frozen selections with ledger outcomes to obtain selected quality."""
    files = {
        "M1_fixed": pred_dir / "M1_selections.csv",
        "M2_rule": pred_dir / "M2_selections.csv",
        "M3_nearest": pred_dir / "M3_selections.csv",
        "M4_extra_trees": pred_dir / "M4_selections.csv",
        "M5_pairwise_logistic": pred_dir / "M5_selections.csv",
    }
    frames = []
    for method, path in files.items():
        if not path.exists():
            raise FileNotFoundError(path)
        sel = pd.read_csv(path)
        merged = sel.merge(
            ledger,
            left_on=["graph_id", "noise_condition", "selected_config_id"],
            right_on=["graph_id", "noise_condition", "config_id"],
            how="left",
            validate="many_to_one",
        )
        merged["method"] = method
        merged["selected_quality"] = merged["quality"]
        frames.append(merged[["graph_id", "method", "noise_condition",
                             "budget", "selected_config_id", "selected_quality"]])
    return pd.concat(frames, ignore_index=True)


def graph_level_matrix(resolved: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Return per-graph mean selected quality per method and excluded graph list."""
    g = (resolved.groupby(["graph_id", "method"], as_index=False)
         ["selected_quality"].mean())
    pivot = g.pivot(index="graph_id", columns="method", values="selected_quality")
    # complete-case: all methods present
    complete = pivot.dropna()
    excluded = sorted(set(pivot.index) - set(complete.index))
    return complete, excluded


def signflip_pvalues(diffs: np.ndarray, reps: int, seed: int) -> float:
    n = len(diffs)
    obs = float(np.abs(diffs.sum()))
    rng = np.random.default_rng(seed)
    count = 0
    chunk = 50_000
    for _ in range(reps // chunk):
        signs = rng.choice(np.int8([-1, 1]), size=(chunk, n))
        sums = signs @ diffs
        count += int(np.sum(np.abs(sums) >= obs))
    remainder = reps % chunk
    if remainder:
        signs = rng.choice(np.int8([-1, 1]), size=(remainder, n))
        sums = signs @ diffs
        count += int(np.sum(np.abs(sums) >= obs))
    return (count + 1) / (reps + 1)


def holm(pvalues: list[float]) -> list[float]:
    m = len(pvalues)
    order = sorted(range(m), key=lambda i: pvalues[i])
    adjusted = [0.0] * m
    running = 0.0
    for rank, idx in enumerate(order):
        val = pvalues[idx] * (m - rank)
        running = max(running, val)
        adjusted[idx] = min(1.0, running)
    return adjusted


def primary_analysis(complete: pd.DataFrame) -> pd.DataFrame:
    rows = []
    pvals = []
    for i, method in enumerate(METHODS):
        diff = (complete[method] - complete[BASELINE]).to_numpy(dtype=float)
        n = len(diff)
        boot_rng = np.random.default_rng(BOOTSTRAP_SEED)
        boot_means = np.array([
            diff[boot_rng.integers(0, n, n)].mean() for _ in range(BOOTSTRAP_REPS)
        ])
        ci_low, ci_high = np.quantile(boot_means, [0.025, 0.975])
        p_raw = signflip_pvalues(diff, SIGNFLIP_REPS, SIGNFLIP_SEED)
        pvals.append(p_raw)
        rows.append({
            "comparison": f"{method}_minus_{BASELINE}",
            "method": method,
            "baseline": BASELINE,
            "n_graphs": n,
            "mean_paired_difference": float(diff.mean()),
            "graph_sd": float(diff.std(ddof=1)) if n > 1 else float("nan"),
            "ci95_low": float(ci_low),
            "ci95_high": float(ci_high),
            "signflip_p_raw": float(p_raw),
            "signflip_repetitions": SIGNFLIP_REPS,
            "bootstrap_repetitions": BOOTSTRAP_REPS,
            "complete_case_threshold_met": bool(n >= COMPLETE_CASE_THRESHOLD),
        })
    adjusted = holm(pvals)
    for r, a in zip(rows, adjusted):
        r["signflip_p_holm"] = float(a)
    return pd.DataFrame(rows)


def secondary_subgroups(resolved: pd.DataFrame, complete_graphs: set[str]) -> pd.DataFrame:
    manifest = pd.read_csv(MANIFEST)
    split_map = dict(zip(manifest["graph_id"], manifest["split"]))
    rows = []
    for method in METHODS:
        for graph in complete_graphs:
            # graph-level mean diff
            pass
    # case-level summary by subgroup
    sub = resolved[resolved["graph_id"].isin(complete_graphs)].copy()
    sub["subgroup"] = sub["graph_id"].map(split_map)
    grp = (sub.groupby(["subgroup", "method", "graph_id"], as_index=False)
           ["selected_quality"].mean())
    base = (sub[sub["method"] == BASELINE]
            .groupby(["subgroup", "graph_id"], as_index=False)["selected_quality"].mean()
            .rename(columns={"selected_quality": "baseline_quality"}))
    merged = grp.merge(base, on=["subgroup", "graph_id"], how="left")
    merged["paired_diff"] = merged["selected_quality"] - merged["baseline_quality"]
    out = (merged.groupby(["subgroup", "method"], as_index=False)
           .agg(graphs=("graph_id", "nunique"),
                mean_paired_difference=("paired_diff", "mean")))
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ledger", type=Path, required=True,
                        help="Path to permitted prospective raw-result ledger CSV")
    parser.add_argument("--pred-dir", type=Path, default=PRED_DIR)
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "ml" / "freeze" / "analysis")
    args = parser.parse_args()

    args.output.mkdir(parents=True, exist_ok=True)
    ledger = load_ledger(args.ledger)
    resolved = resolve_selections(args.pred_dir, ledger)
    resolved.to_csv(args.output / "resolved_selected_qualities.csv", index=False)

    complete, excluded = graph_level_matrix(resolved)
    complete.to_csv(args.output / "complete_case_graph_quality.csv")
    pd.DataFrame({"graph_id": excluded}).to_csv(args.output / "excluded_graphs.csv", index=False)

    primary = primary_analysis(complete)
    primary.to_csv(args.output / "primary_comparisons.csv", index=False)

    subgroups = secondary_subgroups(resolved, set(complete.index))
    subgroups.to_csv(args.output / "subgroup_summary.csv", index=False)

    manifest = {
        "n_complete_graphs": int(len(complete)),
        "n_excluded_graphs": int(len(excluded)),
        "excluded_graphs": excluded,
        "complete_case_threshold": COMPLETE_CASE_THRESHOLD,
        "confirmatory": bool(len(complete) >= COMPLETE_CASE_THRESHOLD),
        "methods": METHODS,
        "baseline": BASELINE,
        "primary_comparisons": "primary_comparisons.csv",
        "bootstrap_repetitions": BOOTSTRAP_REPS,
        "bootstrap_seed": BOOTSTRAP_SEED,
        "signflip_repetitions": SIGNFLIP_REPS,
        "signflip_seed": SIGNFLIP_SEED,
        "holm_family_size": len(METHODS),
        "unit_of_analysis": "graph",
    }
    with open(args.output / "analysis_manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)

    print(f"Complete graphs: {len(complete)} / {len(complete)+len(excluded)}")
    print(primary.to_string(index=False))


if __name__ == "__main__":
    main()
