"""Execution and resource ledger for the NQComp 2027 QAOA experiments.

The ledger counts a circuit execution at the real simulator boundary,
not from optimizer iteration numbers. It also enforces the circuit and
shot budget *before* shots are spent.

One row is written per simulator execution. Run-level totals
(``optimizer_evaluations``, ``circuit_executions``,
``total_executed_shots``) are filled when the run ends, so every row of
one run carries the same run totals.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from typing import Mapping
from uuid import uuid4

import pandas as pd

from .noise import noise_model_hash as compute_noise_model_hash
from .provenance import (
    DATASET_VERSION,
    circuit_hash as compute_circuit_hash,
    collect_provenance,
    describe_simulator,
    experiment_config_hash,
    package_versions,
)

LEDGER_COLUMNS = (
    "dataset_version",
    "code_commit",
    "source_tree_hash",
    "run_id",
    "parent_run_id",
    "attempt_order",
    "graph_id",
    "graph_hash",
    "config_id",
    "configuration_hash",
    "noise_condition",
    "noise_model_hash",
    "qaoa_seed",
    "master_seed",
    "replicate_index",
    "execution_role",
    "eval_index",
    "execution_index",
    "optimizer_evaluations",
    "circuit_executions",
    "shots_per_circuit",
    "recorded_shot_budget",
    "total_executed_shots",
    "circuit_depth",
    "two_qubit_gates",
    "transpiled_circuit_hash",
    "simulator_seed",
    "backend_name",
    "simulator_method",
    "device",
    "package_versions",
    "wall_seconds",
    "run_start_timestamp",
    "run_end_timestamp",
    "run_status",
    "failure_reason",
)

VALID_ROLES = (
    "optimizer_eval",
    "final_sampling",
    "fixed_parameter_eval",
)

# eval_index of the final sampling execution.
FINAL_SAMPLING_EVAL_INDEX = -1


class ExecutionLedgerError(RuntimeError):
    """Raised for an invalid ledger state or ledger misuse."""


class ExecutionLimitError(ExecutionLedgerError):
    """Raised before an execution that would exceed the budget."""


class ExecutionLedger:
    """Record and count every simulator execution of an experiment."""

    def __init__(
        self,
        *,
        dataset_version: str = DATASET_VERSION,
        provenance: Mapping | None = None,
    ) -> None:
        self.dataset_version = dataset_version
        self.provenance = (
            dict(provenance)
            if provenance is not None
            else collect_provenance()
        )
        self._package_versions = json.dumps(
            package_versions(),
            sort_keys=True,
        )
        self._rows: list[dict] = []

        self._run: dict | None = None
        self._run_row_start = 0
        self._executions = 0
        self._total_shots = 0
        self._optimizer_evaluations = 0
        self._budget = 0
        self._shot_budget: int | None = None
        self._reserve_for_final = True
        self._shots_per_circuit = 0

    # ------------------------------------------------------------------
    # Run lifecycle
    # ------------------------------------------------------------------

    def begin_run(
        self,
        *,
        graph_id: str,
        graph_hash: str,
        config_id: str,
        noise_condition: str,
        qaoa_seed: int,
        master_seed: int,
        budget: int,
        shots_per_circuit: int,
        replicate_index: int = 0,
        reserve_for_final: bool = True,
        shot_budget: int | None = None,
        recorded_shot_budget: int | None = None,
        run_id: str | None = None,
        parent_run_id: str | None = None,
        attempt_order: int = 1,
        noise_model_hash: str | None = None,
        configuration_hash: str | None = None,
    ) -> None:
        """Start a new attempt and reset the per-run counters.

        Each attempt gets its own run_id. A rerun of the same graph,
        configuration and seed is therefore a new attempt, and its rows
        never overwrite the rows of an earlier attempt.
        """
        if int(budget) < 1:
            raise ValueError("Execution budget must be at least 1")

        if int(shots_per_circuit) < 1:
            raise ValueError("shots_per_circuit must be positive")

        attempt_key = (
            f"{graph_id}_{config_id}_{noise_condition}"
            f"_S{int(qaoa_seed)}_R{int(replicate_index)}"
        )

        if recorded_shot_budget is None:
            recorded_shot_budget = shot_budget

        if noise_model_hash is None:
            noise_model_hash = compute_noise_model_hash(str(noise_condition))

        if configuration_hash is None:
            configuration_hash = experiment_config_hash()

        self._run = {
            "run_id": (
                str(run_id)
                if run_id is not None
                else f"{attempt_key}_A{uuid4().hex[:12]}"
            ),
            "parent_run_id": (
                None if parent_run_id is None else str(parent_run_id)
            ),
            "attempt_order": int(attempt_order),
            "graph_id": str(graph_id),
            "graph_hash": str(graph_hash),
            "config_id": str(config_id),
            "configuration_hash": str(configuration_hash),
            "noise_condition": str(noise_condition),
            "noise_model_hash": str(noise_model_hash),
            "qaoa_seed": int(qaoa_seed),
            "master_seed": int(master_seed),
            "replicate_index": int(replicate_index),
            "run_start_timestamp": datetime.now(timezone.utc).isoformat(),
            "run_end_timestamp": None,
        }
        self._run_row_start = len(self._rows)
        self._executions = 0
        self._total_shots = 0
        self._optimizer_evaluations = 0
        self._budget = int(budget)
        self._shot_budget = None if recorded_shot_budget is None else int(recorded_shot_budget)
        self._reserve_for_final = bool(reserve_for_final)
        self._shots_per_circuit = int(shots_per_circuit)
        self._recorded_shot_budget = (
            None
            if recorded_shot_budget is None
            else int(recorded_shot_budget)
        )

    def finish_run(self, *, optimizer_evaluations: int | None = None) -> None:
        """Fill the run totals on every row of the current run."""
        if self._run is None:
            raise ExecutionLedgerError("begin_run() must be called first")

        if optimizer_evaluations is not None:
            self._optimizer_evaluations = int(optimizer_evaluations)

        if self._run is not None:
            self._run["run_end_timestamp"] = datetime.now(
                timezone.utc
            ).isoformat()

        for row in self._rows[self._run_row_start:]:
            row["circuit_executions"] = self._executions
            row["total_executed_shots"] = self._total_shots
            row["optimizer_evaluations"] = self._optimizer_evaluations
            row["run_end_timestamp"] = self._run["run_end_timestamp"]

    # ------------------------------------------------------------------
    # Budget enforcement
    # ------------------------------------------------------------------

    def check_capacity(self, role: str) -> None:
        """Reject an execution that would exceed the budget.

        For an optimized run one execution is always reserved for the
        final sampling step, so the optimizer can never spend it.
        """
        if role not in VALID_ROLES:
            raise ValueError(f"Unknown execution role: {role}")

        reserved = int(
            self._reserve_for_final and role != "final_sampling"
        )
        required = 1 + reserved

        if self._executions + required > self._budget:
            raise ExecutionLimitError(
                f"{role} execution rejected: {self._executions} of "
                f"{self._budget} circuit executions used and "
                f"{required} required"
                + (
                    " (1 reserved for final sampling)"
                    if reserved
                    else ""
                )
            )

        if self._shot_budget is not None:
            required_shots = required * self._shots_per_circuit
            if self._total_shots + required_shots > self._shot_budget:
                raise ExecutionLimitError(
                    f"{role} execution rejected: {self._total_shots} of "
                    f"{self._shot_budget} shots used and "
                    f"{required_shots} required"
                )

    # ------------------------------------------------------------------
    # Execution
    # ------------------------------------------------------------------

    def execute(
        self,
        *,
        simulator,
        circuit,
        shots: int,
        seed: int,
        role: str,
        eval_index: int = FINAL_SAMPLING_EVAL_INDEX,
        circuit_depth: int = 0,
        two_qubit_gates: int = 0,
        transpiled_circuit_hash: str | None = None,
    ) -> dict:
        """Run one circuit, count it, and return the measurement counts."""
        if self._run is None:
            raise ExecutionLedgerError("begin_run() must be called first")

        self.check_capacity(role)

        if transpiled_circuit_hash is None:
            transpiled_circuit_hash = compute_circuit_hash(circuit)

        start = perf_counter()

        try:
            result = simulator.run(
                circuit,
                shots=shots,
                seed_simulator=seed,
            ).result()
            counts = result.get_counts(circuit)
        except Exception as exc:
            wall_seconds = perf_counter() - start
            if self._run is not None:
                self._run["run_end_timestamp"] = datetime.now(
                    timezone.utc
                ).isoformat()
            self._append_row(
                shots=shots,
                seed=seed,
                role=role,
                eval_index=eval_index,
                circuit_depth=circuit_depth,
                two_qubit_gates=two_qubit_gates,
                transpiled_circuit_hash=transpiled_circuit_hash,
                wall_seconds=wall_seconds,
                run_status="failed",
                failure_reason=f"{type(exc).__name__}: {exc}",
            )
            raise

        wall_seconds = perf_counter() - start
        self._append_row(
            shots=shots,
            seed=seed,
            role=role,
            eval_index=eval_index,
            circuit_depth=circuit_depth,
            two_qubit_gates=two_qubit_gates,
            transpiled_circuit_hash=transpiled_circuit_hash,
            wall_seconds=wall_seconds,
            run_status="success",
            failure_reason="",
        )

        self._executions += 1
        self._total_shots += int(shots)

        if role == "optimizer_eval":
            self._optimizer_evaluations += 1

        return counts

    def _append_row(
        self,
        *,
        shots: int,
        seed: int,
        role: str,
        eval_index: int,
        circuit_depth: int,
        two_qubit_gates: int,
        transpiled_circuit_hash: str,
        wall_seconds: float,
        run_status: str,
        failure_reason: str,
    ) -> None:
        run = self._run
        assert run is not None

        descriptor = describe_simulator(
            run["noise_condition"],
            str(self.provenance.get("device", "CPU")),
        )

        self._rows.append(
            {
                "dataset_version": self.dataset_version,
                "code_commit": self.provenance.get(
                    "code_commit", "unknown"
                ),
                "source_tree_hash": self.provenance.get(
                    "source_tree_hash", "unknown"
                ),
                "run_id": run["run_id"],
                "parent_run_id": (
                    ""
                    if run.get("parent_run_id") is None
                    else run["parent_run_id"]
                ),
                "attempt_order": int(run["attempt_order"]),
                "graph_id": run["graph_id"],
                "graph_hash": run["graph_hash"],
                "config_id": run["config_id"],
                "configuration_hash": run["configuration_hash"],
                "noise_condition": run["noise_condition"],
                "noise_model_hash": run["noise_model_hash"],
                "qaoa_seed": run["qaoa_seed"],
                "master_seed": run["master_seed"],
                "replicate_index": run["replicate_index"],
                "execution_role": role,
                "eval_index": int(eval_index),
                "execution_index": int(self._executions),
                "optimizer_evaluations": int(
                    self._optimizer_evaluations
                ),
                "circuit_executions": "",
                "shots_per_circuit": int(shots),
                "recorded_shot_budget": (
                    ""
                    if self._shot_budget is None
                    else int(self._shot_budget)
                ),
                "total_executed_shots": "",
                "circuit_depth": int(circuit_depth),
                "two_qubit_gates": int(two_qubit_gates),
                "transpiled_circuit_hash": transpiled_circuit_hash,
                "simulator_seed": int(seed),
                "backend_name": descriptor["backend_name"],
                "simulator_method": descriptor["simulator_method"],
                "device": descriptor["device"],
                "package_versions": self._package_versions,
                "wall_seconds": float(wall_seconds),
                "run_start_timestamp": run["run_start_timestamp"],
                "run_end_timestamp": (
                    ""
                    if run.get("run_end_timestamp") is None
                    else run["run_end_timestamp"]
                ),
                "run_status": run_status,
                "failure_reason": failure_reason,
            }
        )

    # ------------------------------------------------------------------
    # Accessors
    # ------------------------------------------------------------------

    @property
    def run_id(self) -> str | None:
        """Identity of the current attempt."""
        return None if self._run is None else self._run["run_id"]

    @property
    def executions(self) -> int:
        """Circuit executions of the current run."""
        return self._executions

    @property
    def total_shots(self) -> int:
        """Executed shots of the current run."""
        return self._total_shots

    @property
    def optimizer_evaluations(self) -> int:
        """Optimizer evaluations of the current run."""
        return self._optimizer_evaluations

    @property
    def records(self) -> list[dict]:
        return list(self._rows)

    def as_dataframe(self) -> pd.DataFrame:
        """Return all ledger rows in the fixed column order."""
        return pd.DataFrame(self._rows, columns=list(LEDGER_COLUMNS))


def append_ledger_csv(
    ledger_frame: pd.DataFrame,
    path: str | Path,
) -> pd.DataFrame:
    """Append ledger rows to a CSV file and keep every attempt.

    Rows are only de-duplicated inside one attempt, on
    ``(run_id, execution_index)``. Rows of an older attempt are never
    removed or merged with a newer attempt.
    """
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)

    if ledger_frame.empty:
        return ledger_frame

    if "run_id" not in ledger_frame.columns:
        raise ValueError(
            "Ledger frame has no run_id. Cannot preserve attempts safely."
        )

    if output.exists():
        existing = pd.read_csv(output)

        if "run_id" not in existing.columns:
            raise ValueError(
                f"Existing ledger {output} has no run_id column. "
                "Move it aside before appending new attempts."
            )

        combined = pd.concat(
            [existing, ledger_frame],
            ignore_index=True,
        )
    else:
        combined = ledger_frame.copy()

    combined = combined.drop_duplicates(
        subset=["run_id", "execution_index"],
        keep="last",
    )

    combined.to_csv(output, index=False)
    return combined
