"""Phase 3C.6 prospective quality, retry, aggregation and analysis pipeline.

This module defines the frozen pre-outcome contract for prospective data. It
never executes QAOA and never reads a holdout outcome outside the permitted
prospective result ledger.

Stages
------
1. Validate raw seed-level quality attempts (schema and identities).
2. Resolve attempts under the frozen retry policy (first success by
   ``attempt_order``; never the best-quality attempt).
3. Aggregate the approved quality metric across the three prescribed seeds.
4. Validate the frozen model selection artifacts.
5. Compute graph completeness and machine-readable exclusions.
6. Build one common complete-case graph set for all four comparisons.
7. Run the paired graph-level analysis (bootstrap, sign-flip, Holm).
8. Validate the separate execution-cost ledger.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .configurations import CONFIGURATIONS
from .ml_selector import BUDGETS
from .provenance import DATASET_VERSION

PIPELINE_VERSION = "phase3c.6-v1"

SEEDS: tuple[int, ...] = (1000, 1001, 1002)
REPLICATE_INDEX: dict[int, int] = {1000: 0, 1001: 1, 1002: 2}
NOISE_CONDITIONS: tuple[str, ...] = ("N0", "N1", "N2")
CONFIG_IDS: tuple[str, ...] = tuple(c.config_id for c in CONFIGURATIONS)

MAX_ATTEMPTS = 2  # one initial attempt plus at most one technical retry

QUALITY_METRIC = "expected_approximation_ratio"
QUALITY_COLUMNS = (QUALITY_METRIC, "quality", "mean_expected_approximation_ratio")

METHODS: tuple[str, ...] = (
    "M2_rule",
    "M3_nearest",
    "M4_extra_trees",
    "M5_pairwise_logistic",
)
BASELINE = "M1_fixed"
ALL_METHODS: tuple[str, ...] = (BASELINE,) + METHODS

METHOD_FILES = {
    "M1_fixed": "M1_selections.csv",
    "M2_rule": "M2_selections.csv",
    "M3_nearest": "M3_selections.csv",
    "M4_extra_trees": "M4_selections.csv",
    "M5_pairwise_logistic": "M5_selections.csv",
}
PREDICTION_FILES = {
    "M3_nearest": "M3_predictions.csv",
    "M4_extra_trees": "M4_predictions.csv",
    "M5_pairwise_logistic": "M5_predictions.csv",
}

BOOTSTRAP_REPS = 2000
BOOTSTRAP_SEED = 2027
SIGNFLIP_REPS = 1_000_000
SIGNFLIP_SEED = 20271213
COMPLETE_CASE_THRESHOLD = 24

ATTEMPT_COLUMNS = (
    "dataset_version",
    "graph_id",
    "graph_hash",
    "config_id",
    "noise_condition",
    "qaoa_seed",
    "replicate_index",
    "run_id",
    "attempt_order",
    "run_status",
    "success",
    QUALITY_METRIC,
)

SELECTION_COLUMNS = {
    "graph_id",
    "noise_condition",
    "budget",
    "selected_config_id",
}

FORBIDDEN_OUTCOME_COLUMNS = {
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
}

COST_REQUIRED_COLUMNS = (
    "run_id",
    "parent_run_id",
    "attempt_order",
    "graph_id",
    "config_id",
    "noise_condition",
    "qaoa_seed",
    "replicate_index",
    "optimizer_evaluations",
    "circuit_executions",
    "shots_per_circuit",
    "recorded_shot_budget",
    "total_executed_shots",
    "wall_seconds",
    "run_status",
)

COST_RUN_TOTALS = (
    "optimizer_evaluations",
    "circuit_executions",
    "shots_per_circuit",
    "recorded_shot_budget",
    "total_executed_shots",
    "wall_seconds",
)


class ProspectiveValidationError(ValueError):
    """Raised when prospective data violates the frozen input contract."""


# ---------------------------------------------------------------------------
# Input provenance
# ---------------------------------------------------------------------------


def canonical_sha256_file(path: str | Path) -> str:
    """Return the LF-normalised SHA-256 of a file (canonical package digest)."""
    data = Path(path).read_bytes()
    data = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return hashlib.sha256(data).hexdigest()


def load_manifest(path: str | Path) -> dict:
    """Load and validate the prospective graph manifest."""
    frame = pd.read_csv(path)
    missing = {"graph_id", "graph_hash", "split"} - set(frame.columns)
    if missing:
        raise ProspectiveValidationError(
            f"Manifest is missing columns: {sorted(missing)}"
        )
    if frame["graph_id"].duplicated().any():
        raise ProspectiveValidationError("Manifest contains duplicate graph_id values")
    if frame["graph_hash"].duplicated().any():
        raise ProspectiveValidationError("Manifest contains duplicate graph_hash values")
    return {
        "frame": frame,
        "graph_ids": list(frame["graph_id"].astype(str)),
        "graph_hashes": dict(
            zip(frame["graph_id"].astype(str), frame["graph_hash"].astype(str))
        ),
        "sha256": canonical_sha256_file(path),
    }


def _require_columns(frame: pd.DataFrame, required, what: str) -> None:
    missing = set(required) - set(frame.columns)
    if missing:
        raise ProspectiveValidationError(
            f"{what} is missing required columns: {sorted(missing)}"
        )


# ---------------------------------------------------------------------------
# Stage 1: raw seed-level attempts
# ---------------------------------------------------------------------------


def _quality_column(frame: pd.DataFrame) -> str:
    for name in QUALITY_COLUMNS:
        if name in frame.columns:
            return name
    raise ProspectiveValidationError(
        "Quality attempts lack the approved quality metric column "
        f"({QUALITY_METRIC})"
    )


def validate_attempts(
    raw: pd.DataFrame,
    *,
    graph_ids: list[str],
    graph_hashes: dict[str, str],
    dataset_version: str = DATASET_VERSION,
) -> pd.DataFrame:
    """Validate raw seed-level quality attempts and return a normalised table.

    One row is one attempt of one candidate cell. No seed or attempt identifier
    is discarded. Malformed, conflicting or ambiguous records are rejected.
    """
    if raw is None or raw.empty:
        raise ProspectiveValidationError("Quality attempt table is empty")

    frame = raw.copy()
    qcol = _quality_column(frame)
    if qcol != QUALITY_METRIC:
        frame = frame.rename(columns={qcol: QUALITY_METRIC})

    _require_columns(frame, ATTEMPT_COLUMNS, "Quality attempt table")

    for column in (
        "graph_id",
        "graph_hash",
        "config_id",
        "noise_condition",
        "run_id",
        "run_status",
        "dataset_version",
    ):
        frame[column] = frame[column].astype(str).str.strip()

    for column in ("qaoa_seed", "replicate_index", "attempt_order", "success"):
        coerced = pd.to_numeric(frame[column], errors="coerce")
        if coerced.isna().any():
            raise ProspectiveValidationError(
                f"Quality attempt table has non-numeric {column}"
            )
        frame[column] = coerced.astype(int)

    frame[QUALITY_METRIC] = pd.to_numeric(frame[QUALITY_METRIC], errors="coerce")

    bad_version = set(frame["dataset_version"]) - {dataset_version}
    if bad_version:
        raise ProspectiveValidationError(
            f"Wrong dataset_version: {sorted(bad_version)}; expected {dataset_version}"
        )

    unknown_graphs = set(frame["graph_id"]) - set(graph_ids)
    if unknown_graphs:
        raise ProspectiveValidationError(
            f"Unknown graph_id values: {sorted(unknown_graphs)[:5]}"
        )

    bad_hash = [
        row.graph_id
        for row in frame.itertuples()
        if str(row.graph_hash) != str(graph_hashes.get(str(row.graph_id)))
    ]
    if bad_hash:
        raise ProspectiveValidationError(
            f"graph_hash mismatch for graph(s): {sorted(set(bad_hash))[:5]}"
        )

    bad_configs = set(frame["config_id"]) - set(CONFIG_IDS)
    if bad_configs:
        raise ProspectiveValidationError(
            f"Unknown config_id values: {sorted(bad_configs)[:5]}"
        )

    bad_noise = set(frame["noise_condition"]) - set(NOISE_CONDITIONS)
    if bad_noise:
        raise ProspectiveValidationError(
            f"Unknown noise_condition values: {sorted(bad_noise)[:5]}"
        )

    bad_seeds = set(frame["qaoa_seed"]) - set(SEEDS)
    if bad_seeds:
        raise ProspectiveValidationError(
            f"Seed outside the prescribed set: {sorted(bad_seeds)}"
        )

    bad_replicate = [
        int(row.qaoa_seed)
        for row in frame.itertuples()
        if int(row.replicate_index) != REPLICATE_INDEX[int(row.qaoa_seed)]
    ]
    if bad_replicate:
        raise ProspectiveValidationError(
            "replicate_index does not match the prescribed seed mapping"
        )

    if not set(frame["run_status"]).issubset({"success", "failed"}):
        raise ProspectiveValidationError(
            "run_status must be 'success' or 'failed'"
        )

    derived_success = (frame["run_status"] == "success").astype(int)
    if not (frame["success"].to_numpy() == derived_success.to_numpy()).all():
        raise ProspectiveValidationError(
            "Conflicting attempt status: success disagrees with run_status"
        )

    if not set(frame["attempt_order"]).issubset({1, 2}):
        raise ProspectiveValidationError(
            "attempt_order must be 1 for an initial attempt or 2 for the one retry"
        )

    if frame["run_id"].eq("").any():
        raise ProspectiveValidationError("Quality attempt table has an empty run_id")

    if frame["run_id"].duplicated().any():
        duplicated = sorted(set(frame.loc[frame["run_id"].duplicated(), "run_id"]))
        raise ProspectiveValidationError(
            f"Conflicting duplicate run identity: {duplicated[:5]}"
        )

    cell_keys = ["graph_id", "config_id", "noise_condition", "qaoa_seed"]
    attempt_keys = cell_keys + ["attempt_order"]
    if frame.duplicated(attempt_keys).any():
        dup = frame.loc[frame.duplicated(attempt_keys, keep=False), attempt_keys]
        raise ProspectiveValidationError(
            "Candidate cell has more than one attempt with the same attempt_order: "
            f"{dup.head(3).to_dict('records')}"
        )

    for cell, group in frame.groupby(cell_keys, dropna=False):
        orders = sorted(int(value) for value in group["attempt_order"])
        # A single physical batch may contain only a retry attempt (attempt 2);
        # contiguity is validated on the merged attempt history, not per batch.
        if any(b - a != 1 for a, b in zip(orders, orders[1:])):
            raise ProspectiveValidationError(
                f"Non-contiguous attempt_order for candidate cell {cell}: {orders}"
            )
        if len(orders) > MAX_ATTEMPTS:
            raise ProspectiveValidationError(
                f"Candidate cell {cell} exceeds the one-retry limit"
            )

    successful = frame["success"].astype(bool)
    if frame.loc[successful, QUALITY_METRIC].isna().any():
        bad = frame.loc[successful & frame[QUALITY_METRIC].isna(), "run_id"]
        raise ProspectiveValidationError(
            f"Successful attempt lacks a quality value: {sorted(bad)[:5]}"
        )

    return frame.sort_values(
        cell_keys + ["attempt_order"], kind="mergesort"
    ).reset_index(drop=True)


# ---------------------------------------------------------------------------
# Stage 2: retry resolution
# ---------------------------------------------------------------------------


def resolve_attempts(attempts: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Resolve the primary attempt of each candidate cell.

    The primary attempt is the first successful attempt by ``attempt_order``.
    A retry is never selected because it has a better quality value. Cells with
    no successful attempt are returned as missing cells.
    """
    keys = ["graph_id", "config_id", "noise_condition", "qaoa_seed"]
    ordered = attempts.sort_values(keys + ["attempt_order"], kind="mergesort")

    provenance = (
        ordered.groupby(keys, dropna=False)
        .agg(
            n_attempts=("run_id", "size"),
            source_run_ids=("run_id", lambda values: ";".join(map(str, values))),
            failed_attempts=("success", lambda values: int((values == 0).sum())),
        )
        .reset_index()
    )

    successful = ordered[ordered["success"].astype(bool)]
    primary = successful.drop_duplicates(keys, keep="first")[
        keys + ["run_id", "attempt_order", "replicate_index", QUALITY_METRIC]
    ].rename(
        columns={
            "run_id": "primary_run_id",
            QUALITY_METRIC: "quality",
        }
    )

    resolved = primary.merge(provenance, on=keys, how="left", validate="one_to_one")
    resolved["retried"] = resolved["n_attempts"] > 1
    resolved["quality_metric"] = QUALITY_METRIC
    resolved["cell_complete"] = True
    resolved = resolved.sort_values(keys, kind="mergesort").reset_index(drop=True)

    missing = provenance.merge(
        primary[keys], on=keys, how="left", indicator=True
    )
    missing = missing[missing["_merge"] == "left_only"].drop(columns="_merge")
    missing_rows = []
    for row in missing.itertuples():
        missing_rows.append(
            {
                "graph_id": row.graph_id,
                "config_id": row.config_id,
                "noise_condition": row.noise_condition,
                "qaoa_seed": int(row.qaoa_seed),
                "missing_key": (
                    f"{row.graph_id}|{row.config_id}|{row.noise_condition}"
                    f"|seed={int(row.qaoa_seed)}"
                ),
                "stage": "attempt_resolution",
                "reason": (
                    "no successful attempt after "
                    f"{int(row.n_attempts)} permitted attempt(s)"
                ),
            }
        )
    missing_frame = pd.DataFrame(
        missing_rows,
        columns=[
            "graph_id",
            "config_id",
            "noise_condition",
            "qaoa_seed",
            "missing_key",
            "stage",
            "reason",
        ],
    )
    return resolved, missing_frame


# ---------------------------------------------------------------------------
# Stage 3: three-seed aggregation
# ---------------------------------------------------------------------------


def aggregate_quality(
    resolved: pd.DataFrame,
    *,
    graph_ids: list[str],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Average the approved metric across the three prescribed seeds.

    One validated aggregate row is produced per graph/configuration/noise. A
    cell that does not have all three successful seed-level cells is missing;
    it is never imputed, replaced, or averaged from fewer seeds.
    """
    keys = ["graph_id", "config_id", "noise_condition"]

    seed_keys = keys + ["qaoa_seed"]
    if not resolved.empty and resolved.duplicated(seed_keys).any():
        raise ProspectiveValidationError(
            "Duplicate seed-level candidate cell before aggregation"
        )

    if resolved.empty:
        grouped = pd.DataFrame(
            columns=keys + ["quality", "n_seeds", "qaoa_seeds", "source_run_ids"]
        )
    else:
        grouped = (
            resolved.groupby(keys, dropna=False)
            .agg(
                quality=("quality", "mean"),
                n_seeds=("qaoa_seed", "nunique"),
                qaoa_seeds=(
                    "qaoa_seed",
                    lambda values: ";".join(
                        str(int(v)) for v in sorted(set(values))
                    ),
                ),
                source_run_ids=(
                    "primary_run_id",
                    lambda values: ";".join(map(str, values)),
                ),
            )
            .reset_index()
        )

    expected = pd.MultiIndex.from_product(
        [graph_ids, CONFIG_IDS, NOISE_CONDITIONS],
        names=keys,
    ).to_frame(index=False)

    aggregate = expected.merge(grouped, on=keys, how="left", validate="one_to_one")

    missing = aggregate[aggregate["n_seeds"].fillna(0).astype(int) != len(SEEDS)]
    missing_rows = []
    for row in missing.itertuples():
        missing_rows.append(
            {
                "graph_id": row.graph_id,
                "config_id": row.config_id,
                "noise_condition": row.noise_condition,
                "qaoa_seed": None,
                "missing_key": f"{row.graph_id}|{row.config_id}|{row.noise_condition}",
                "stage": "seed_aggregation",
                "reason": (
                    "requires all three prescribed seeds; found "
                    f"{int(row.n_seeds) if not pd.isna(row.n_seeds) else 0}"
                ),
            }
        )
    missing_frame = pd.DataFrame(
        missing_rows,
        columns=[
            "graph_id",
            "config_id",
            "noise_condition",
            "qaoa_seed",
            "missing_key",
            "stage",
            "reason",
        ],
    )

    complete = missing.empty
    aggregate = aggregate[aggregate["n_seeds"].fillna(0).astype(int) == len(SEEDS)].copy()
    aggregate["n_seeds"] = aggregate["n_seeds"].astype(int)
    aggregate["quality_metric"] = QUALITY_METRIC
    aggregate["aggregation"] = "arithmetic_mean_across_prescribed_seeds"
    aggregate = aggregate.sort_values(keys, kind="mergesort").reset_index(drop=True)

    if aggregate.duplicated(keys).any():
        raise ProspectiveValidationError("Duplicate aggregate quality key detected")

    if complete and len(aggregate) != len(expected):
        raise ProspectiveValidationError(
            "Internal aggregation error: expected one row per graph/config/noise"
        )

    return aggregate, missing_frame


# ---------------------------------------------------------------------------
# Stage 4: frozen model decisions
# ---------------------------------------------------------------------------


def validate_selections(
    pred_dir: str | Path,
    *,
    expected_graphs: list[str],
    dataset_version: str = DATASET_VERSION,
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Validate frozen selection artifacts for every required decision key.

    The decision key is (method, graph, noise, budget). Missing decisions are
    returned as missing keys; invalid values are rejected.
    """
    directory = Path(pred_dir)
    frames: list[pd.DataFrame] = []
    summary: dict[str, dict] = {}

    for method, filename in METHOD_FILES.items():
        path = directory / filename
        if not path.exists():
            raise ProspectiveValidationError(f"Missing selection artifact: {filename}")
        frame = pd.read_csv(path)
        _require_columns(frame, SELECTION_COLUMNS, filename)

        leaked = FORBIDDEN_OUTCOME_COLUMNS & set(frame.columns)
        if leaked:
            raise ProspectiveValidationError(
                f"{filename} contains outcome-derived columns: {sorted(leaked)}"
            )

        frame = frame.copy()
        frame["method_id"] = method
        frame["graph_id"] = frame["graph_id"].astype(str)
        frame["noise_condition"] = frame["noise_condition"].astype(str)
        frame["budget"] = frame["budget"].astype(str)
        frame["selected_config_id"] = frame["selected_config_id"].astype(str)

        if frame["selected_config_id"].isna().any():
            raise ProspectiveValidationError(
                f"{filename} has a missing selected_config_id"
            )

        unknown = set(frame["graph_id"]) - set(expected_graphs)
        if unknown:
            raise ProspectiveValidationError(
                f"{filename} has unknown graph_id values: {sorted(unknown)[:5]}"
            )

        bad_config = set(frame["selected_config_id"]) - set(CONFIG_IDS)
        if bad_config:
            raise ProspectiveValidationError(
                f"{filename} selects unknown configuration(s): {sorted(bad_config)[:5]}"
            )

        bad_noise = set(frame["noise_condition"]) - set(NOISE_CONDITIONS)
        if bad_noise:
            raise ProspectiveValidationError(
                f"{filename} has unknown noise_condition values: {sorted(bad_noise)}"
            )

        bad_budget = set(frame["budget"]) - set(BUDGETS)
        if bad_budget:
            raise ProspectiveValidationError(
                f"{filename} uses budgets outside {sorted(BUDGETS)}: {sorted(bad_budget)}"
            )

        key = ["method_id", "graph_id", "noise_condition", "budget"]
        if frame.duplicated(key).any():
            raise ProspectiveValidationError(
                f"{filename} has duplicate decision keys"
            )

        frames.append(frame)
        summary[method] = {
            "file": filename,
            "sha256": canonical_sha256_file(path),
            "rows": int(len(frame)),
            "dataset_version": dataset_version,
        }

    decisions = pd.concat(frames, ignore_index=True)

    # Predictions are required where the frozen method produces them.
    prediction_summary: dict[str, dict] = {}
    for method, filename in PREDICTION_FILES.items():
        path = directory / filename
        if not path.exists():
            raise ProspectiveValidationError(f"Missing prediction artifact: {filename}")
        frame = pd.read_csv(path)
        _require_columns(
            frame, {"graph_id", "noise_condition", "config_id"}, filename
        )
        leaked = FORBIDDEN_OUTCOME_COLUMNS & set(frame.columns)
        if leaked:
            raise ProspectiveValidationError(
                f"{filename} contains outcome-derived columns: {sorted(leaked)}"
            )
        unknown = set(frame["graph_id"].astype(str)) - set(expected_graphs)
        if unknown:
            raise ProspectiveValidationError(
                f"{filename} has unknown graph_id values: {sorted(unknown)[:5]}"
            )
        prediction_summary[method] = {
            "file": filename,
            "sha256": canonical_sha256_file(path),
            "rows": int(len(frame)),
        }

    expected = pd.MultiIndex.from_product(
        [list(ALL_METHODS), expected_graphs, NOISE_CONDITIONS, list(BUDGETS)],
        names=["method_id", "graph_id", "noise_condition", "budget"],
    ).to_frame(index=False)
    present = decisions[["method_id", "graph_id", "noise_condition", "budget"]]
    missing = expected.merge(present, how="left", indicator=True)
    missing = missing[missing["_merge"] == "left_only"].drop(columns="_merge")

    missing_rows = []
    for row in missing.itertuples():
        missing_rows.append(
            {
                "graph_id": row.graph_id,
                "config_id": None,
                "noise_condition": row.noise_condition,
                "qaoa_seed": None,
                "missing_key": (
                    f"{row.method_id}|{row.graph_id}|{row.noise_condition}|{row.budget}"
                ),
                "stage": "decision_validation",
                "reason": "missing frozen model decision",
            }
        )
    missing_frame = pd.DataFrame(
        missing_rows,
        columns=[
            "graph_id",
            "config_id",
            "noise_condition",
            "qaoa_seed",
            "missing_key",
            "stage",
            "reason",
        ],
    )

    info = {
        "selections": summary,
        "predictions": prediction_summary,
        "decision_keys_expected": int(len(expected)),
        "decision_keys_present": int(len(decisions)),
    }
    return decisions, missing_frame, info


# ---------------------------------------------------------------------------
# Stage 5: graph completeness and exclusions
# ---------------------------------------------------------------------------


def graph_completeness(
    aggregate: pd.DataFrame,
    decisions: pd.DataFrame,
    *,
    graph_ids: list[str],
    missing_quality: pd.DataFrame,
    missing_decisions: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return graph completeness and machine-readable exclusions."""
    quality_counts = (
        aggregate.groupby("graph_id").size().reindex(graph_ids, fill_value=0)
    )
    decision_counts = (
        decisions.groupby("graph_id").size().reindex(graph_ids, fill_value=0)
    )

    expected_quality = len(CONFIG_IDS) * len(NOISE_CONDITIONS)  # 36
    expected_decisions = len(ALL_METHODS) * len(NOISE_CONDITIONS) * len(BUDGETS)

    exclusions = pd.concat(
        [missing_quality, missing_decisions], ignore_index=True
    )
    missing_graphs = set(exclusions["graph_id"]) if not exclusions.empty else set()

    rows = []
    for graph_id in graph_ids:
        rows.append(
            {
                "graph_id": graph_id,
                "quality_cells": int(quality_counts.loc[graph_id]),
                "quality_cells_expected": expected_quality,
                "decision_keys": int(decision_counts.loc[graph_id]),
                "decision_keys_expected": expected_decisions,
                "complete": bool(
                    int(quality_counts.loc[graph_id]) == expected_quality
                    and int(decision_counts.loc[graph_id]) == expected_decisions
                    and graph_id not in missing_graphs
                ),
            }
        )
    completeness = pd.DataFrame(rows)

    if exclusions.empty:
        exclusions = pd.DataFrame(
            columns=[
                "graph_id",
                "config_id",
                "noise_condition",
                "qaoa_seed",
                "missing_key",
                "stage",
                "reason",
            ]
        )
    exclusions = exclusions.sort_values(
        ["graph_id", "stage", "missing_key"], kind="mergesort"
    ).reset_index(drop=True)
    return completeness, exclusions


# ---------------------------------------------------------------------------
# Stage 6-7: paired graph-level analysis
# ---------------------------------------------------------------------------


def resolved_selected_qualities(
    decisions: pd.DataFrame,
    aggregate: pd.DataFrame,
    *,
    complete_graphs: list[str],
    dataset_version: str = DATASET_VERSION,
) -> pd.DataFrame:
    """Join frozen decisions to validated aggregate quality.

    Cost is not used here. The join is on graph, noise condition and selected
    configuration; budget is a decision dimension only.
    """
    merged = decisions.merge(
        aggregate[
            ["graph_id", "config_id", "noise_condition", "quality", "n_seeds"]
        ],
        left_on=["graph_id", "selected_config_id", "noise_condition"],
        right_on=["graph_id", "config_id", "noise_condition"],
        how="left",
        validate="many_to_one",
    )
    merged["selected_quality"] = merged["quality"]
    merged["dataset_version"] = dataset_version

    subset = merged[merged["graph_id"].isin(complete_graphs)]
    if subset["selected_quality"].isna().any():
        missing = subset.loc[subset["selected_quality"].isna(), "graph_id"].unique()
        raise ProspectiveValidationError(
            "Complete graph lacks aggregate quality for a selected decision: "
            f"{sorted(missing)[:5]}"
        )
    return merged.sort_values(
        ["graph_id", "method_id", "noise_condition", "budget"], kind="mergesort"
    ).reset_index(drop=True)


def graph_level_matrix(
    resolved: pd.DataFrame, complete_graphs: list[str]
) -> pd.DataFrame:
    """Return one mean selected quality per graph and method (graph is the unit)."""
    means = (
        resolved.groupby(["graph_id", "method_id"], as_index=False)["selected_quality"]
        .mean()
    )
    pivot = means.pivot(
        index="graph_id", columns="method_id", values="selected_quality"
    )
    missing_methods = [m for m in ALL_METHODS if m not in pivot.columns]
    if missing_methods:
        raise ProspectiveValidationError(
            f"Missing method columns in graph-level matrix: {missing_methods}"
        )
    pivot = pivot.reindex(complete_graphs)
    if pivot.isna().any().any():
        raise ProspectiveValidationError(
            "Complete-case graph set has a missing method value"
        )
    return pivot[list(ALL_METHODS)]


def signflip_pvalues(diffs: np.ndarray, reps: int, seed: int) -> float:
    """Monte Carlo paired sign-flip p-value, two-sided, plus-one correction."""
    diffs = np.asarray(diffs, dtype=float)
    n = len(diffs)
    if n == 0:
        raise ProspectiveValidationError("Sign-flip test needs at least one graph")
    observed = float(np.abs(diffs.sum()))
    rng = np.random.default_rng(seed)
    count = 0
    chunk = min(50_000, max(1, reps))
    remaining = reps
    while remaining > 0:
        size = min(chunk, remaining)
        signs = rng.choice(np.int8([-1, 1]), size=(size, n))
        sums = signs @ diffs
        count += int(np.sum(np.abs(sums) >= observed))
        remaining -= size
    return (count + 1) / (reps + 1)


def holm(pvalues: list[float]) -> list[float]:
    """Holm step-down adjustment over one family of comparisons."""
    m = len(pvalues)
    order = sorted(range(m), key=lambda index: pvalues[index])
    adjusted = [0.0] * m
    running = 0.0
    for rank, index in enumerate(order):
        value = pvalues[index] * (m - rank)
        running = max(running, value)
        adjusted[index] = min(1.0, running)
    return adjusted


def primary_analysis(
    complete: pd.DataFrame,
    *,
    bootstrap_reps: int = BOOTSTRAP_REPS,
    bootstrap_seed: int = BOOTSTRAP_SEED,
    signflip_reps: int = SIGNFLIP_REPS,
    signflip_seed: int = SIGNFLIP_SEED,
    threshold: int = COMPLETE_CASE_THRESHOLD,
) -> pd.DataFrame:
    """Run the four pre-declared paired comparisons against the fixed baseline."""
    missing = [m for m in ALL_METHODS if m not in complete.columns]
    if missing:
        raise ProspectiveValidationError(
            f"Graph-level matrix lacks methods: {missing}"
        )

    rows = []
    pvalues = []
    for method in METHODS:
        diff = (complete[method] - complete[BASELINE]).to_numpy(dtype=float)
        n = len(diff)
        rng = np.random.default_rng(bootstrap_seed)
        boot_means = np.array(
            [diff[rng.integers(0, n, n)].mean() for _ in range(bootstrap_reps)]
        )
        ci_low, ci_high = np.quantile(boot_means, [0.025, 0.975])
        p_raw = signflip_pvalues(diff, signflip_reps, signflip_seed)
        pvalues.append(p_raw)
        rows.append(
            {
                "comparison": f"{method}_minus_{BASELINE}",
                "method": method,
                "baseline": BASELINE,
                "n_graphs": int(n),
                "mean_paired_difference": float(diff.mean()),
                "graph_sd": float(diff.std(ddof=1)) if n > 1 else float("nan"),
                "ci95_low": float(ci_low),
                "ci95_high": float(ci_high),
                "signflip_p_raw": float(p_raw),
                "signflip_repetitions": int(signflip_reps),
                "bootstrap_repetitions": int(bootstrap_reps),
                "complete_case_threshold": int(threshold),
                "complete_case_threshold_met": bool(n >= threshold),
                "confirmatory": bool(n >= threshold),
            }
        )

    adjusted = holm(pvalues)
    for row, value in zip(rows, adjusted):
        row["signflip_p_holm"] = float(value)
    return pd.DataFrame(rows)


def subgroup_summary(
    resolved: pd.DataFrame,
    complete_graphs: list[str],
    manifest: pd.DataFrame,
) -> pd.DataFrame:
    """Descriptive subgroup summary on the common complete-case graph set."""
    split_map = dict(
        zip(manifest["graph_id"].astype(str), manifest["split"].astype(str))
    )
    subset = resolved[resolved["graph_id"].isin(complete_graphs)].copy()
    subset["subgroup"] = subset["graph_id"].map(split_map)

    graph_means = (
        subset.groupby(["subgroup", "method_id", "graph_id"], as_index=False)[
            "selected_quality"
        ]
        .mean()
    )
    baseline = (
        graph_means[graph_means["method_id"] == BASELINE]
        .rename(columns={"selected_quality": "baseline_quality"})
        .drop(columns=["method_id"])
    )
    merged = graph_means.merge(baseline, on=["subgroup", "graph_id"], how="left")
    merged["paired_diff"] = merged["selected_quality"] - merged["baseline_quality"]
    merged = merged[merged["method_id"] != BASELINE]
    return (
        merged.groupby(["subgroup", "method_id"], as_index=False)
        .agg(
            graphs=("graph_id", "nunique"),
            mean_paired_difference=("paired_diff", "mean"),
        )
        .sort_values(["subgroup", "method_id"], kind="mergesort")
        .reset_index(drop=True)
    )


# ---------------------------------------------------------------------------
# Stage 8: separate cost ledger
# ---------------------------------------------------------------------------


def validate_cost_ledger(
    ledger: pd.DataFrame,
    *,
    expected_graphs: list[str],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Validate the execution-cost ledger and return one row per attempt.

    Cost accounting is independent of quality aggregation. Failed attempts and
    retries are preserved. Run totals are read once per run, never summed over
    per-execution rows and never averaged with quality logic.
    """
    if ledger is None or ledger.empty:
        raise ProspectiveValidationError("Cost ledger is empty")
    _require_columns(ledger, COST_REQUIRED_COLUMNS, "Cost ledger")

    frame = ledger.copy()
    for column in (
        "run_id",
        "graph_id",
        "config_id",
        "noise_condition",
        "run_status",
    ):
        frame[column] = frame[column].astype(str).str.strip()
    frame["parent_run_id"] = frame["parent_run_id"].fillna("").astype(str).str.strip()

    for column in ("qaoa_seed", "replicate_index", "attempt_order"):
        coerced = pd.to_numeric(frame[column], errors="coerce")
        if coerced.isna().any():
            raise ProspectiveValidationError(f"Cost ledger has non-numeric {column}")
        frame[column] = coerced.astype(int)

    for column in COST_RUN_TOTALS:
        coerced = pd.to_numeric(frame[column], errors="coerce")
        if coerced.isna().any():
            raise ProspectiveValidationError(f"Cost ledger has non-numeric {column}")
        frame[column] = coerced.astype(float)

    if frame["run_id"].eq("").any():
        raise ProspectiveValidationError("Cost ledger has an empty run_id")
    if not set(frame["run_status"]).issubset({"success", "failed"}):
        raise ProspectiveValidationError("Cost ledger has an unknown run_status")
    unknown = set(frame["graph_id"]) - set(expected_graphs)
    if unknown:
        raise ProspectiveValidationError(
            f"Cost ledger has unknown graph_id values: {sorted(unknown)[:5]}"
        )
    bad_config = set(frame["config_id"]) - set(CONFIG_IDS)
    if bad_config:
        raise ProspectiveValidationError(
            f"Cost ledger has unknown config_id values: {sorted(bad_config)[:5]}"
        )
    bad_noise = set(frame["noise_condition"]) - set(NOISE_CONDITIONS)
    if bad_noise:
        raise ProspectiveValidationError(
            f"Cost ledger has unknown noise_condition values: {sorted(bad_noise)}"
        )
    bad_seeds = set(frame["qaoa_seed"]) - set(SEEDS)
    if bad_seeds:
        raise ProspectiveValidationError(
            f"Cost ledger has seeds outside the prescribed set: {sorted(bad_seeds)}"
        )

    identity_columns = [
        "graph_id",
        "config_id",
        "noise_condition",
        "qaoa_seed",
        "replicate_index",
        "attempt_order",
        "parent_run_id",
    ]
    for column in COST_RUN_TOTALS:
        identity_columns.append(column)

    for run_id, group in frame.groupby("run_id", dropna=False):
        identities = group[identity_columns].drop_duplicates()
        if len(identities) != 1:
            raise ProspectiveValidationError(
                f"Conflicting duplicate run identity in cost ledger: {run_id}"
            )

    runs = (
        frame.sort_values(["run_id", "attempt_order"], kind="mergesort")
        .drop_duplicates("run_id", keep="first")
        .reset_index(drop=True)
    )

    known_runs = dict(zip(runs["run_id"], runs.index))
    n0_runs = runs[runs["noise_condition"] == "N0"]

    for row in runs.itertuples():
        parent = str(row.parent_run_id)
        if row.noise_condition == "N0":
            if parent not in ("", "nan", "None"):
                raise ProspectiveValidationError(
                    f"N0 run {row.run_id} must not have a parent_run_id"
                )
            continue
        if parent in ("", "nan", "None"):
            raise ProspectiveValidationError(
                f"{row.noise_condition} run {row.run_id} is missing parent_run_id"
            )
        if parent not in known_runs:
            raise ProspectiveValidationError(
                f"{row.noise_condition} run {row.run_id} references unknown parent "
                f"{parent}"
            )
        parent_row = runs.loc[known_runs[parent]]
        if parent_row["noise_condition"] != "N0":
            raise ProspectiveValidationError(
                f"Parent run {parent} of {row.run_id} is not an N0 run"
            )
        for column in ("graph_id", "config_id", "qaoa_seed", "replicate_index"):
            if str(parent_row[column]) != str(getattr(row, column)):
                raise ProspectiveValidationError(
                    f"Parent-N0 association mismatch for run {row.run_id}: {column}"
                )

    if runs.duplicated(["graph_id", "config_id", "qaoa_seed", "noise_condition",
                       "attempt_order"]).any():
        raise ProspectiveValidationError(
            "Cost ledger has duplicate attempt identity for one candidate cell"
        )

    summary_rows = []
    for condition in NOISE_CONDITIONS:
        part = runs[runs["noise_condition"] == condition]
        summary_rows.append(
            {
                "noise_condition": condition,
                "attempts": int(len(part)),
                "successful": int((part["run_status"] == "success").sum()),
                "failed": int((part["run_status"] == "failed").sum()),
                "circuit_executions": float(part["circuit_executions"].sum()),
                "total_executed_shots": float(part["total_executed_shots"].sum()),
                "optimizer_evaluations": float(part["optimizer_evaluations"].sum()),
                "wall_seconds": float(part["wall_seconds"].sum()),
                "accounting": "sum_of_run_totals_after_identity_validation",
            }
        )
    summary_rows.append(
        {
            "noise_condition": "ALL",
            "attempts": int(len(runs)),
            "successful": int((runs["run_status"] == "success").sum()),
            "failed": int((runs["run_status"] == "failed").sum()),
            "circuit_executions": float(runs["circuit_executions"].sum()),
            "total_executed_shots": float(runs["total_executed_shots"].sum()),
            "optimizer_evaluations": float(runs["optimizer_evaluations"].sum()),
            "wall_seconds": float(runs["wall_seconds"].sum()),
            "accounting": "sum_of_run_totals_after_identity_validation",
        }
    )
    return runs, pd.DataFrame(summary_rows)


# ---------------------------------------------------------------------------
# End-to-end entry point
# ---------------------------------------------------------------------------


def _write_csv(frame: pd.DataFrame, path: Path) -> None:
    frame.to_csv(path, index=False, lineterminator="\n")


def run_pipeline(
    *,
    quality_attempts: str | Path,
    pred_dir: str | Path,
    manifest_path: str | Path,
    output_dir: str | Path,
    cost_ledger: str | Path | None = None,
    bootstrap_reps: int = BOOTSTRAP_REPS,
    bootstrap_seed: int = BOOTSTRAP_SEED,
    signflip_reps: int = SIGNFLIP_REPS,
    signflip_seed: int = SIGNFLIP_SEED,
    threshold: int = COMPLETE_CASE_THRESHOLD,
    write: bool = True,
) -> dict:
    """Run every stage and return the outputs (and optionally write them)."""
    output = Path(output_dir)
    if write:
        output.mkdir(parents=True, exist_ok=True)

    manifest = load_manifest(manifest_path)
    graph_ids = manifest["graph_ids"]

    attempts = validate_attempts(
        pd.read_csv(quality_attempts),
        graph_ids=graph_ids,
        graph_hashes=manifest["graph_hashes"],
    )
    resolved, missing_attempts = resolve_attempts(attempts)
    aggregate, missing_aggregate = aggregate_quality(resolved, graph_ids=graph_ids)
    decisions, missing_decisions, decision_info = validate_selections(
        pred_dir, expected_graphs=graph_ids
    )

    completeness, exclusions = graph_completeness(
        aggregate,
        decisions,
        graph_ids=graph_ids,
        missing_quality=pd.concat(
            [missing_attempts, missing_aggregate], ignore_index=True
        ),
        missing_decisions=missing_decisions,
    )
    complete_graphs = completeness.loc[completeness["complete"], "graph_id"].tolist()

    selected = resolved_selected_qualities(
        decisions, aggregate, complete_graphs=complete_graphs
    )
    matrix = graph_level_matrix(selected, complete_graphs)
    primary = primary_analysis(
        matrix,
        bootstrap_reps=bootstrap_reps,
        bootstrap_seed=bootstrap_seed,
        signflip_reps=signflip_reps,
        signflip_seed=signflip_seed,
        threshold=threshold,
    )
    subgroups = subgroup_summary(selected, complete_graphs, manifest["frame"])

    confirmatory = len(complete_graphs) >= threshold
    if not confirmatory:
        primary["confirmatory"] = False
        primary["analysis_status"] = "descriptive_only_incomplete_primary"
    else:
        primary["analysis_status"] = "confirmatory_complete_case"

    exclusions_public = exclusions[
        [
            "graph_id",
            "stage",
            "missing_key",
            "reason",
        ]
    ].copy()

    costs = None
    cost_summary = None
    if cost_ledger is not None:
        costs, cost_summary = validate_cost_ledger(
            pd.read_csv(cost_ledger), expected_graphs=graph_ids
        )

    inputs = {
        "quality_attempts": {
            "path": str(quality_attempts),
            "sha256": canonical_sha256_file(quality_attempts),
        },
        "predictions": decision_info,
        "graph_manifest": {
            "path": str(manifest_path),
            "sha256": manifest["sha256"],
        },
    }
    if cost_ledger is not None:
        inputs["cost_ledger"] = {
            "path": str(cost_ledger),
            "sha256": canonical_sha256_file(cost_ledger),
        }

    analysis_manifest = {
        "pipeline_version": PIPELINE_VERSION,
        "dataset_version": DATASET_VERSION,
        "unit_of_analysis": "graph",
        "quality_metric": QUALITY_METRIC,
        "aggregation": "arithmetic mean across seeds 1000,1001,1002",
        "expected_graphs": len(graph_ids),
        "expected_quality_cells_per_graph": len(CONFIG_IDS) * len(NOISE_CONDITIONS)
        * len(SEEDS),
        "expected_decision_keys_per_graph": len(ALL_METHODS) * len(NOISE_CONDITIONS)
        * len(BUDGETS),
        "n_complete_graphs": int(len(complete_graphs)),
        "n_excluded_graphs": int(len(graph_ids) - len(complete_graphs)),
        "complete_graphs": complete_graphs,
        "complete_case_threshold": int(threshold),
        "confirmatory": bool(confirmatory),
        "analysis_status": (
            "confirmatory_complete_case"
            if confirmatory
            else "descriptive_only_incomplete_primary"
        ),
        "methods": list(METHODS),
        "baseline": BASELINE,
        "bootstrap_repetitions": int(bootstrap_reps),
        "bootstrap_seed": int(bootstrap_seed),
        "signflip_repetitions": int(signflip_reps),
        "signflip_seed": int(signflip_seed),
        "holm_family_size": len(METHODS),
        "retry_policy": {
            "max_attempts": MAX_ATTEMPTS,
            "primary": "first successful attempt by attempt_order",
            "never": "best-quality attempt",
        },
        "stage_row_counts": {
            "raw_attempts": int(len(attempts)),
            "resolved_cells": int(len(resolved)),
            "aggregate_quality_rows": int(len(aggregate)),
            "decision_rows": int(len(decisions)),
            "exclusions": int(len(exclusions_public)),
        },
        "inputs": inputs,
        "outputs": {
            "primary": "primary_comparisons.csv",
            "exclusions": "exclusions.csv",
            "aggregate_quality": "aggregate_quality.csv",
            "resolved_selected_qualities": "resolved_selected_qualities.csv",
        },
    }

    provenance = {
        "pipeline_version": PIPELINE_VERSION,
        "canonical_digest": "LF-normalised SHA-256",
        "stages": [
            "load_raw_quality_attempts",
            "validate_schema_and_identities",
            "resolve_retry_attempts",
            "determine_successful_seed_cells",
            "aggregate_three_seed_quality",
            "load_and_validate_frozen_selections",
            "compute_graph_completeness_and_exclusions",
            "construct_common_complete_graph_set",
            "paired_graph_level_analysis",
            "bootstrap_signflip_holm",
            "primary_and_secondary_outputs",
            "exclusion_and_provenance_reports",
        ],
        "inputs": inputs,
        "output_hashes": {},
    }

    outputs = {
        "attempts": attempts,
        "resolved_attempts": resolved,
        "missing_attempts": missing_attempts,
        "aggregate_quality": aggregate,
        "missing_aggregate": missing_aggregate,
        "decisions": decisions,
        "missing_decisions": missing_decisions,
        "decision_info": decision_info,
        "completeness": completeness,
        "exclusions": exclusions_public,
        "complete_graphs": complete_graphs,
        "resolved_selected_qualities": selected,
        "graph_level_matrix": matrix,
        "primary": primary,
        "subgroups": subgroups,
        "cost_runs": costs,
        "cost_summary": cost_summary,
        "analysis_manifest": analysis_manifest,
        "provenance": provenance,
    }

    if write:
        _write_csv(attempts, output / "validated_quality_attempts.csv")
        _write_csv(resolved, output / "resolved_attempts.csv")
        _write_csv(aggregate, output / "aggregate_quality.csv")
        _write_csv(decisions, output / "decisions_validated.csv")
        _write_csv(completeness, output / "graph_completeness.csv")
        _write_csv(exclusions_public, output / "exclusions.csv")
        _write_csv(selected, output / "resolved_selected_qualities.csv")
        _write_csv(matrix.reset_index(), output / "graph_level_quality.csv")
        _write_csv(primary, output / "primary_comparisons.csv")
        _write_csv(subgroups, output / "subgroup_summary.csv")
        if costs is not None:
            _write_csv(costs, output / "cost_ledger_validated.csv")
            _write_csv(cost_summary, output / "cost_summary.csv")

        provenance["output_hashes"] = {
            path.name: canonical_sha256_file(path)
            for path in sorted(output.glob("*.csv"))
        }
        with open(output / "analysis_manifest.json", "w", encoding="utf-8", newline="\n") as handle:
            json.dump(analysis_manifest, handle, indent=2, sort_keys=True)
            handle.write("\n")
        with open(output / "provenance_report.json", "w", encoding="utf-8", newline="\n") as handle:
            json.dump(provenance, handle, indent=2, sort_keys=True)
            handle.write("\n")
        with open(output / "exclusions.json", "w", encoding="utf-8", newline="\n") as handle:
            json.dump(
                {
                    "schema_version": "1.0",
                    "unit": "graph",
                    "exclusion_rule": "exclude the whole graph from all four comparisons",
                    "n_excluded": int(
                        exclusions_public["graph_id"].nunique()
                        if not exclusions_public.empty
                        else 0
                    ),
                    "exclusions": exclusions_public.to_dict(orient="records"),
                },
                handle,
                indent=2,
                sort_keys=True,
            )
            handle.write("\n")

    return outputs
