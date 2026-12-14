"""Validation utilities for the NQComp quantum raw dataset."""

from __future__ import annotations

from pathlib import Path
from typing import Mapping

import pandas as pd

from .configurations import CONFIGURATIONS
from .ledger import LEDGER_COLUMNS, VALID_ROLES
from .noise import NOISE_CONDITIONS
from .provenance import DATASET_VERSION


SCHEMA_VERSION = "1.0"

REQUIRED_COLUMNS = {
    "experiment_id",
    "graph_id",
    "graph_family",
    "num_nodes",
    "num_edges",
    "graph_seed",
    "noise_condition",
    "config_id",
    "depth",
    "optimizer",
    "shots_per_circuit",
    "expected_cut",
    "best_sampled_cut",
    "exact_optimum",
    "expected_approximation_ratio",
    "best_sampled_approximation_ratio",
    "optimizer_evaluations",
    "circuit_executions",
    "total_executed_shots",
    "two_qubit_gates",
    "circuit_depth",
    "simulator_runtime_seconds",
    "run_seed",
    "run_status",
    "failure_reason",
    "schema_version",
}

EXPECTED_CONFIG_IDS = {
    config.config_id for config in CONFIGURATIONS
}

EXPECTED_NOISE_IDS = set(NOISE_CONDITIONS)

# Run seeds used by the submitted 100-graph dataset (commit 44c26ad).
EXPECTED_SEEDS = {1000, 1001}

# Superseded contract values. They were never the seeds of the submitted
# dataset. Keep them frozen for historical reference only.
HISTORICAL_EXPECTED_SEEDS = {20000, 20001, 20002}

EXPECTED_GRAPH_FAMILIES = {
    "erdos_renyi",
    "random_regular",
}

# The submitted experiment runner used a cap of 80 executions per run.
MAX_CIRCUIT_EXECUTIONS = 80

# Superseded contract value. Keep it for historical reference only.
HISTORICAL_MAX_CIRCUIT_EXECUTIONS = 200


class DatasetValidationError(ValueError):
    """Raised when a raw experiment dataset violates the data contract."""


def validate_raw_results(
    results: pd.DataFrame,
    *,
    expected_seeds: set[int] | None = None,
) -> None:
    """Validate a raw quantum experiment DataFrame.

    Raises DatasetValidationError when the dataset violates the
    frozen quantum-to-ML data contract.

    ``expected_seeds`` defaults to the submitted dataset seeds. Pass
    ``HISTORICAL_EXPECTED_SEEDS`` only when auditing an older contract.
    """
    _validate_columns(results)
    _validate_allowed_values(
        results,
        expected_seeds=(
            EXPECTED_SEEDS if expected_seeds is None else expected_seeds
        ),
    )
    _validate_experiment_ids(results)
    _validate_resources(results)
    _validate_measurements(results)
    _validate_ratios(results)
    _validate_failures(results)
    _validate_schema_version(results)
    _validate_dataset_version(results)


def validate_raw_csv(
    path: str | Path,
    *,
    expected_seeds: set[int] | None = None,
) -> pd.DataFrame:
    """Load and validate a raw CSV.

    Returns the loaded DataFrame if validation succeeds.
    """
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(path)

    results = pd.read_csv(path, dtype={"schema_version": str})
    validate_raw_results(results, expected_seeds=expected_seeds)

    return results


def _validate_columns(results: pd.DataFrame) -> None:
    missing = REQUIRED_COLUMNS - set(results.columns)

    if missing:
        raise DatasetValidationError(
            f"Missing required columns: {sorted(missing)}"
        )


def _validate_allowed_values(
    results: pd.DataFrame,
    *,
    expected_seeds: set[int] | None = None,
) -> None:
    if expected_seeds is None:
        expected_seeds = EXPECTED_SEEDS

    if not set(results["config_id"].dropna()).issubset(
        EXPECTED_CONFIG_IDS
    ):
        raise DatasetValidationError("Unknown config_id detected")

    if not set(results["noise_condition"].dropna()).issubset(
        EXPECTED_NOISE_IDS
    ):
        raise DatasetValidationError("Unknown noise_condition detected")

    if not set(results["graph_family"].dropna()).issubset(
        EXPECTED_GRAPH_FAMILIES
    ):
        raise DatasetValidationError("Unknown graph_family detected")

    if not set(results["run_seed"].dropna()).issubset(
        expected_seeds
    ):
        raise DatasetValidationError("Unexpected run_seed detected")


def _validate_experiment_ids(results: pd.DataFrame) -> None:
    if results["experiment_id"].duplicated().any():
        raise DatasetValidationError(
            "Duplicate experiment_id detected"
        )

    keys = [
        "graph_id",
        "config_id",
        "noise_condition",
        "run_seed",
    ]

    if results.duplicated(subset=keys).any():
        raise DatasetValidationError(
            "Duplicate raw-record grain detected"
        )


def _validate_resources(results: pd.DataFrame) -> None:
    successful = results["run_status"].eq("success")

    executions = results.loc[successful, "circuit_executions"]

    if (executions > MAX_CIRCUIT_EXECUTIONS).any():
        raise DatasetValidationError(
            "Circuit execution limit exceeded"
        )

    shots = results.loc[successful, "shots_per_circuit"]
    allowed_shots = {256, 512}

    if not set(shots).issubset(allowed_shots):
        raise DatasetValidationError(
            "Unexpected shots_per_circuit value"
        )

    expected_total = (
        results.loc[successful, "shots_per_circuit"]
        * results.loc[successful, "circuit_executions"]
    )

    actual_total = results.loc[
        successful, "total_executed_shots"
    ]

    if not (expected_total == actual_total).all():
        raise DatasetValidationError(
            "total_executed_shots accounting mismatch"
        )


def _validate_measurements(results: pd.DataFrame) -> None:
    successful = results["run_status"].eq("success")

    required = [
        "expected_cut",
        "best_sampled_cut",
        "exact_optimum",
        "expected_approximation_ratio",
        "best_sampled_approximation_ratio",
        "circuit_executions",
        "total_executed_shots",
    ]

    if results.loc[successful, required].isna().any().any():
        raise DatasetValidationError(
            "Successful row contains missing measurements"
        )


def _validate_ratios(results: pd.DataFrame) -> None:
    successful = results["run_status"].eq("success")

    expected_ratio = (
        results.loc[successful, "expected_cut"]
        / results.loc[successful, "exact_optimum"]
    )

    actual_ratio = results.loc[
        successful, "expected_approximation_ratio"
    ]

    if not (
        (expected_ratio - actual_ratio).abs() < 1e-9
    ).all():
        raise DatasetValidationError(
            "expected_approximation_ratio mismatch"
        )

    best_ratio = (
        results.loc[successful, "best_sampled_cut"]
        / results.loc[successful, "exact_optimum"]
    )

    actual_best_ratio = results.loc[
        successful, "best_sampled_approximation_ratio"
    ]

    if not (
        (best_ratio - actual_best_ratio).abs() < 1e-9
    ).all():
        raise DatasetValidationError(
            "best_sampled_approximation_ratio mismatch"
        )


def _validate_failures(results: pd.DataFrame) -> None:
    allowed_statuses = {"success", "failed"}

    if not set(results["run_status"].dropna()).issubset(
        allowed_statuses
    ):
        raise DatasetValidationError(
            "Unknown run_status detected"
        )

    failed = results["run_status"].eq("failed")

    if results.loc[failed, "failure_reason"].fillna("").eq("").any():
        raise DatasetValidationError(
            "Failed row is missing failure_reason"
        )


def _validate_schema_version(results: pd.DataFrame) -> None:
    versions = {
        str(version)
        for version in results["schema_version"].dropna()
    }

    if versions != {SCHEMA_VERSION}:
        raise DatasetValidationError(
            f"Expected schema version {SCHEMA_VERSION}, "
            f"found {sorted(versions)}"
        )


def _validate_dataset_version(results: pd.DataFrame) -> None:
    """Validate dataset_version when it is present.

    Historical raw CSVs do not carry dataset_version. Prospective raw results
    must carry it and it must match the frozen dataset version.
    """
    if "dataset_version" not in results.columns:
        return

    versions = {
        str(version)
        for version in results["dataset_version"].dropna()
    }

    if versions != {DATASET_VERSION}:
        raise DatasetValidationError(
            f"Expected dataset version {DATASET_VERSION}, "
            f"found {sorted(versions)}"
        )


# ---------------------------------------------------------------------------
# Execution ledger and provenance validation
# ---------------------------------------------------------------------------

LEDGER_REQUIRED_COLUMNS = set(LEDGER_COLUMNS)

LEDGER_RUN_KEYS = [
    "graph_id",
    "config_id",
    "noise_condition",
    "qaoa_seed",
    "replicate_index",
]

LEDGER_RUN_TOTALS = [
    "optimizer_evaluations",
    "circuit_executions",
    "total_executed_shots",
]

PROVENANCE_REQUIRED_KEYS = (
    "provenance_schema_version",
    "code_commit",
    "working_tree_clean",
    "source_tree_hash",
    "source_revision",
    "python_version",
    "numpy_version",
    "networkx_version",
    "scipy_version",
    "qiskit_version",
    "qiskit_aer_version",
    "backend_name",
    "simulator_methods",
    "device",
    "execution_platform",
    "experiment_config_hash",
    "package_versions",
)


def validate_ledger(ledger: pd.DataFrame) -> None:
    """Validate an execution ledger and its resource accounting.

    Each attempt has its own run_id. The validator checks run identity,
    attempt completeness, execution-index uniqueness, row and shot
    accounting, and N1/N2 seed separation.
    """
    if ledger is None or ledger.empty:
        raise DatasetValidationError("Execution ledger is empty")

    missing = LEDGER_REQUIRED_COLUMNS - set(ledger.columns)

    if missing:
        raise DatasetValidationError(
            f"Execution ledger is missing columns: {sorted(missing)}"
        )

    if not set(ledger["execution_role"].dropna()).issubset(
        set(VALID_ROLES)
    ):
        raise DatasetValidationError("Unknown execution_role in ledger")

    if not set(ledger["run_status"].dropna()).issubset(
        {"success", "failed"}
    ):
        raise DatasetValidationError("Unknown run_status in ledger")

    if ledger["transpiled_circuit_hash"].fillna("").eq("").any():
        raise DatasetValidationError(
            "Ledger row is missing transpiled_circuit_hash"
        )

    run_ids = ledger["run_id"].astype(str)

    if run_ids.str.strip().eq("").any():
        raise DatasetValidationError("Ledger row is missing run_id")

    duplicates = ledger.duplicated(subset=["run_id", "execution_index"])

    if duplicates.any():
        raise DatasetValidationError(
            "Duplicate (run_id, execution_index) in ledger"
        )

    _validate_ledger_identity(ledger)

    for run_id, group in ledger.groupby("run_id", dropna=False):
        _validate_ledger_run(run_id, group)

    _validate_ledger_seed_separation(ledger)


def _validate_ledger_identity(ledger: pd.DataFrame) -> None:
    """Check that one run_id maps to exactly one run identity."""
    for run_id, group in ledger.groupby("run_id", dropna=False):
        identities = group[LEDGER_RUN_KEYS].drop_duplicates()

        if len(identities) != 1:
            raise DatasetValidationError(
                f"run_id {run_id} maps to {len(identities)} "
                "graph/config/seed identities"
            )


def _validate_ledger_run(run_id, group: pd.DataFrame) -> None:
    """Validate one execution attempt."""
    executions = len(group)

    missing_totals = [
        column
        for column in LEDGER_RUN_TOTALS
        if (
            group[column].isna()
            | group[column].astype(str).str.strip().eq("")
        ).any()
    ]

    if missing_totals:
        raise DatasetValidationError(
            f"Incomplete attempt {run_id}: missing {missing_totals}. "
            "The run did not finish."
        )

    declared = group["circuit_executions"].unique()

    if len(declared) != 1 or int(declared[0]) != executions:
        raise DatasetValidationError(
            f"Ledger execution count mismatch for run {run_id}: "
            f"{executions} rows, declared {declared.tolist()}"
        )

    totals = group["total_executed_shots"].unique()
    shot_sum = int(group["shots_per_circuit"].sum())

    if len(totals) != 1 or int(totals[0]) != shot_sum:
        raise DatasetValidationError(
            f"Ledger shot accounting mismatch for run {run_id}"
        )

    indices = sorted(int(value) for value in group["execution_index"])

    if indices != list(range(executions)):
        raise DatasetValidationError(
            f"Execution indices of run {run_id} are not contiguous "
            f"from 0 to {executions - 1}"
        )

    roles = group["execution_role"]
    final_rows = int((roles == "final_sampling").sum())

    if final_rows > 1:
        raise DatasetValidationError(
            f"Run {run_id} has more than one final sampling execution"
        )

    if (roles == "optimizer_eval").any() and final_rows != 1:
        raise DatasetValidationError(
            f"Optimized run {run_id} is missing its final sampling "
            "execution"
        )

    if (roles == "fixed_parameter_eval").any() and final_rows != 0:
        raise DatasetValidationError(
            f"Fixed-parameter run {run_id} has a final sampling execution"
        )

    if not group["simulator_seed"].is_unique:
        raise DatasetValidationError(
            f"Simulator seed reused inside run {run_id}"
        )


def _validate_ledger_seed_separation(ledger: pd.DataFrame) -> None:
    n1 = ledger[ledger["noise_condition"] == "N1"]
    n2 = ledger[ledger["noise_condition"] == "N2"]

    if n1.empty or n2.empty:
        return

    key_columns = [
        "graph_id",
        "config_id",
        "qaoa_seed",
        "replicate_index",
    ]

    for key, group in n1.groupby(key_columns, dropna=False):
        key_values = key if isinstance(key, tuple) else (key,)
        match = n2

        for column, value in zip(key_columns, key_values):
            match = match[match[column] == value]

        if match.empty:
            continue

        shared = set(group["simulator_seed"]) & set(
            match["simulator_seed"]
        )

        if shared:
            raise DatasetValidationError(
                "N1 and N2 reuse simulator seeds for run "
                f"{key}: {sorted(shared)}"
            )


def validate_provenance(record: Mapping) -> None:
    """Validate a provenance record.

    The record must describe simulator execution, never hardware.
    """
    if not isinstance(record, Mapping):
        raise DatasetValidationError("Provenance record must be a mapping")

    missing = [
        key for key in PROVENANCE_REQUIRED_KEYS if key not in record
    ]

    if missing:
        raise DatasetValidationError(
            f"Missing provenance keys: {missing}"
        )

    empty = [
        key
        for key in PROVENANCE_REQUIRED_KEYS
        if record[key] in (None, "", {})
    ]

    if empty:
        raise DatasetValidationError(
            f"Empty provenance values: {empty}"
        )

    if str(record["execution_platform"]) != "simulator":
        raise DatasetValidationError(
            "Provenance must report simulator execution"
        )

    commit = str(record["code_commit"])

    if commit != "unknown":
        if len(commit) != 40 or any(
            char not in "0123456789abcdef" for char in commit
        ):
            raise DatasetValidationError(
                f"Invalid code_commit in provenance: {commit}"
            )

    config_hash = str(record["experiment_config_hash"])

    if len(config_hash) != 64 or any(
        char not in "0123456789abcdef" for char in config_hash
    ):
        raise DatasetValidationError(
            "Invalid experiment_config_hash in provenance"
        )

    tree_hash = str(record["source_tree_hash"])

    if tree_hash != "unknown" and (
        len(tree_hash) != 64
        or any(char not in "0123456789abcdef" for char in tree_hash)
    ):
        raise DatasetValidationError(
            "Invalid source_tree_hash in provenance"
        )

    clean = record.get("working_tree_clean")

    if clean is not None and not isinstance(clean, (bool,)):
        raise DatasetValidationError(
            "working_tree_clean must be a boolean or null"
        )

    commit_text = str(record["code_commit"])
    revision = str(record["source_revision"])

    if not clean and commit_text != "unknown":
        if revision == commit_text:
            raise DatasetValidationError(
                "A dirty working tree must not claim the bare commit"
            )

    master_seed = record.get("master_seed")

    if master_seed is not None and not isinstance(master_seed, int):
        raise DatasetValidationError(
            "master_seed must be an integer when present"
        )


# ---------------------------------------------------------------------------
# Attempt, retry and missing-cell policy helpers
# ---------------------------------------------------------------------------


def first_successful_attempt(
    ledger: pd.DataFrame,
    *,
    graph_id: str,
    config_id: str,
    qaoa_seed: int,
    noise_condition: str,
) -> str | None:
    """Return the run_id of the first successful attempt by attempt_order.

    Implements the frozen retry policy: at most one retry, and the primary
    analysis uses the first successful attempt. Returns None when no successful
    attempt exists (missing cell).
    """
    if ledger is None or ledger.empty:
        return None
    mask = (
        (ledger["graph_id"].astype(str) == str(graph_id))
        & (ledger["config_id"].astype(str) == str(config_id))
        & (ledger["qaoa_seed"].astype(int) == int(qaoa_seed))
        & (ledger["noise_condition"].astype(str) == str(noise_condition))
    )
    candidates = ledger.loc[mask].copy()
    if candidates.empty:
        return None
    # one row per attempt identity; attempt_order is constant within a run_id
    attempts = candidates.groupby("run_id", dropna=False)["attempt_order"].first()
    status_by_run = candidates.groupby("run_id", dropna=False)["run_status"].apply(
        lambda values: "success" if (values == "success").any() else "failed"
    )
    successful = [
        run_id
        for run_id in attempts.index
        if status_by_run.loc[run_id] == "success"
    ]
    if not successful:
        return None
    successful.sort(key=lambda run_id: int(attempts.loc[run_id]))
    return str(successful[0])


def cell_is_complete(
    ledger: pd.DataFrame,
    *,
    graph_id: str,
    config_id: str,
    qaoa_seed: int,
    noise_condition: str,
) -> bool:
    """A candidate cell is complete iff a successful attempt exists."""
    return (
        first_successful_attempt(
            ledger,
            graph_id=graph_id,
            config_id=config_id,
            qaoa_seed=qaoa_seed,
            noise_condition=noise_condition,
        )
        is not None
    )


def graph_is_complete(
    ledger: pd.DataFrame,
    *,
    graph_id: str,
    configs: list[str],
    seeds: list[int],
    conditions: list[str],
) -> bool:
    """A graph is complete iff every required candidate cell is complete."""
    for config_id in configs:
        for seed in seeds:
            for condition in conditions:
                if not cell_is_complete(
                    ledger,
                    graph_id=graph_id,
                    config_id=config_id,
                    qaoa_seed=seed,
                    noise_condition=condition,
                ):
                    return False
    return True


# ---------------------------------------------------------------------------
# Complete-case graph policy helpers
# ---------------------------------------------------------------------------


def complete_case_graphs(
    graph_ids: list[str],
    completeness: dict[str, bool],
) -> list[str]:
    """Return the graphs that are complete for all required primary cells."""
    return [gid for gid in graph_ids if completeness.get(gid, False)]


def excluded_graphs(
    graph_ids: list[str],
    completeness: dict[str, bool],
    reasons: dict[str, str] | None = None,
) -> list[tuple[str, str]]:
    """Return (graph_id, reason) for incomplete graphs."""
    reasons = reasons or {}
    result: list[tuple[str, str]] = []
    for gid in graph_ids:
        if not completeness.get(gid, False):
            result.append((gid, reasons.get(gid, "missing required candidate cell")))
    return result


def confirmatory_if_enough(complete_count: int, threshold: int = 24) -> bool:
    """Primary analysis is confirmatory only if at least threshold graphs complete."""
    return complete_count >= threshold