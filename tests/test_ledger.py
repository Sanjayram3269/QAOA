"""Tests for the execution ledger, cap enforcement and validator repair."""

import networkx as nx
import pandas as pd
import pytest

from src.evaluation import evaluate_graph, evaluate_noisy_graph
from src.ledger import (
    LEDGER_COLUMNS,
    VALID_ROLES,
    ExecutionLedger,
    ExecutionLimitError,
    append_ledger_csv,
)
from src.qaoa import evaluate_qaoa_parameters, run_qaoa
from src.validation import (
    DatasetValidationError,
    validate_ledger,
    validate_raw_csv,
    validate_raw_results,
)


class _DummyResult:
    def get_counts(self, circuit=None):
        return {"00": 4}


class _DummySimulator:
    """Stand-in simulator that never spends real shots."""

    def __init__(self):
        self.calls = 0
        self.seeds = []
        self.shots = []

    def run(self, circuit, shots=0, seed_simulator=None):
        self.calls += 1
        self.seeds.append(seed_simulator)
        self.shots.append(shots)
        return self

    def result(self):
        return _DummyResult()


def _begin(ledger, *, budget, reserve_for_final=True, shot_budget=None):
    ledger.begin_run(
        graph_id="G0001",
        graph_hash="a" * 64,
        config_id="C01",
        noise_condition="N0",
        qaoa_seed=1000,
        master_seed=2027,
        budget=budget,
        shots_per_circuit=64,
        reserve_for_final=reserve_for_final,
        shot_budget=shot_budget,
    )


def test_circuit_execution_counting():
    ledger = ExecutionLedger()
    graph = nx.cycle_graph(4)

    result = run_qaoa(
        graph=graph,
        depth=1,
        optimizer="COBYLA",
        shots=32,
        seed=1000,
        max_circuit_executions=8,
        graph_id="GTEST",
        config_id="C01",
        ledger=ledger,
    )

    frame = ledger.as_dataframe()

    assert len(frame) == result.circuit_executions
    assert result.circuit_executions == result.optimizer_evaluations + 1
    assert (frame["execution_role"] == "final_sampling").sum() == 1
    assert (frame["execution_role"] == "optimizer_eval").sum() == (
        result.optimizer_evaluations
    )
    assert frame["execution_index"].tolist() == list(
        range(result.circuit_executions)
    )
    assert (frame["circuit_executions"] == result.circuit_executions).all()
    assert (frame["transpiled_circuit_hash"] != "").all()


def test_shot_accounting():
    ledger = ExecutionLedger()

    result = run_qaoa(
        graph=nx.cycle_graph(4),
        depth=1,
        optimizer="SPSA",
        shots=64,
        seed=1000,
        max_circuit_executions=7,
        graph_id="GTEST",
        config_id="C03",
        ledger=ledger,
    )

    frame = ledger.as_dataframe()

    assert result.total_executed_shots == 64 * result.circuit_executions
    assert (
        frame["total_executed_shots"]
        == result.total_executed_shots
    ).all()
    assert (
        frame["shots_per_circuit"] * frame["circuit_executions"]
        == frame["total_executed_shots"]
    ).all()
    assert frame["shots_per_circuit"].sum() == result.total_executed_shots


def test_preemptive_cap_enforcement():
    ledger = ExecutionLedger()
    simulator = _DummySimulator()

    _begin(ledger, budget=2, reserve_for_final=True)

    ledger.execute(
        simulator=simulator,
        circuit=None,
        shots=64,
        seed=1,
        role="optimizer_eval",
        eval_index=0,
        transpiled_circuit_hash="h",
    )

    # One execution is used and one stays reserved for final sampling.
    with pytest.raises(ExecutionLimitError):
        ledger.execute(
            simulator=simulator,
            circuit=None,
            shots=64,
            seed=2,
            role="optimizer_eval",
            eval_index=1,
            transpiled_circuit_hash="h",
        )

    assert simulator.calls == 1

    ledger.execute(
        simulator=simulator,
        circuit=None,
        shots=64,
        seed=3,
        role="final_sampling",
        eval_index=-1,
        transpiled_circuit_hash="h",
    )

    assert simulator.calls == 2
    ledger.finish_run(optimizer_evaluations=1)

    frame = ledger.as_dataframe()
    assert len(frame) == 2
    assert (frame["circuit_executions"] == 2).all()
    assert (frame["total_executed_shots"] == 128).all()


def test_shot_budget_is_checked_before_execution():
    ledger = ExecutionLedger()
    simulator = _DummySimulator()

    _begin(
        ledger,
        budget=10,
        reserve_for_final=True,
        shot_budget=128,
    )

    ledger.execute(
        simulator=simulator,
        circuit=None,
        shots=64,
        seed=1,
        role="optimizer_eval",
        transpiled_circuit_hash="h",
    )

    # 64 used, 64 needed for this execution, 64 reserved for final sampling.
    with pytest.raises(ExecutionLimitError):
        ledger.execute(
            simulator=simulator,
            circuit=None,
            shots=64,
            seed=2,
            role="optimizer_eval",
            transpiled_circuit_hash="h",
        )

    assert simulator.calls == 1


def test_ledger_completeness():
    ledger = ExecutionLedger()

    run_qaoa(
        graph=nx.cycle_graph(4),
        depth=1,
        optimizer="COBYLA",
        shots=32,
        seed=1000,
        max_circuit_executions=6,
        graph_id="GTEST",
        config_id="C01",
        ledger=ledger,
    )

    frame = ledger.as_dataframe()

    assert list(frame.columns) == list(LEDGER_COLUMNS)
    assert set(frame["execution_role"]).issubset(set(VALID_ROLES))
    assert frame["graph_id"].eq("GTEST").all()
    assert frame["graph_hash"].str.len().eq(64).all()
    assert frame["qaoa_seed"].eq(1000).all()
    assert frame["master_seed"].eq(2027).all()
    assert frame["backend_name"].eq("aer_simulator").all()
    assert frame["simulator_method"].eq("statevector").all()
    assert frame["device"].isin(["CPU", "GPU"]).all()
    assert frame["package_versions"].str.len().gt(0).all()
    assert frame["wall_seconds"].ge(0).all()
    assert frame["run_status"].eq("success").all()
    assert frame["failure_reason"].fillna("").eq("").all()
    assert frame["simulator_seed"].is_unique

    validate_ledger(frame)


def test_validator_consistency_on_a_real_ledger():
    ledger = ExecutionLedger()
    graph = nx.cycle_graph(4)

    n0 = evaluate_graph(
        graph=graph,
        graph_id="GTEST",
        graph_family="erdos_renyi",
        graph_seed=123,
        noise_condition="N0",
        run_seeds=(1000, 1001),
        exact_max_nodes=20,
        max_circuit_executions=5,
        ledger=ledger,
    )

    validate_raw_results(n0)

    for noise_condition in ("N1", "N2"):
        evaluate_noisy_graph(
            graph=graph,
            graph_id="GTEST",
            graph_family="erdos_renyi",
            graph_seed=123,
            noise_condition=noise_condition,
            n0_results=n0,
            exact_max_nodes=20,
            run_seeds=(1000, 1001),
            ledger=ledger,
        )

    frame = ledger.as_dataframe()

    validate_ledger(frame)

    assert frame["circuit_executions"].groupby(
        [
            frame["graph_id"],
            frame["config_id"],
            frame["noise_condition"],
            frame["qaoa_seed"],
        ]
    ).first().sum() == len(frame)

    # N1 and N2 of one run must not share a simulator seed.
    for key, group in frame[
        frame["noise_condition"].isin(["N1", "N2"])
    ].groupby(["graph_id", "config_id", "qaoa_seed"]):
        n1 = group[group["noise_condition"] == "N1"]
        n2 = group[group["noise_condition"] == "N2"]

        if n1.empty or n2.empty:
            continue

        assert not (
            set(n1["simulator_seed"]) & set(n2["simulator_seed"])
        )


def test_validator_rejects_reused_noisy_seeds():
    ledger = ExecutionLedger()
    graph = nx.cycle_graph(4)

    parameters = (0.5, 0.25)

    for noise_condition in ("N1", "N2"):
        evaluate_qaoa_parameters(
            graph=graph,
            depth=1,
            optimizer="COBYLA",
            shots=32,
            noise_condition=noise_condition,
            seed=1000,
            parameters=parameters,
            max_circuit_executions=1,
            graph_id="GTEST",
            config_id="C01",
            ledger=ledger,
        )

    frame = ledger.as_dataframe()
    validate_ledger(frame)

    broken = frame.copy()
    broken["simulator_seed"] = 7

    with pytest.raises(DatasetValidationError):
        validate_ledger(broken)


def test_submitted_raw_dataset_now_validates():
    n0 = validate_raw_csv("data/results/n0_results.csv")
    noisy = validate_raw_csv("data/results/noisy_results.csv")

    assert len(n0) == 2400
    assert len(noisy) == 4800

    # The historical contract values stay available but unused.
    from src.validation import HISTORICAL_EXPECTED_SEEDS

    assert HISTORICAL_EXPECTED_SEEDS == {20000, 20001, 20002}

    with pytest.raises(DatasetValidationError):
        validate_raw_csv(
            "data/results/n0_results.csv",
            expected_seeds=HISTORICAL_EXPECTED_SEEDS,
        )


def test_partial_attempt_then_rerun_keeps_both_attempts():
    ledger = ExecutionLedger()
    simulator = _DummySimulator()

    # Attempt 1: one optimizer execution, then the process stops.
    _begin(ledger, budget=3)
    first_run_id = ledger.run_id

    ledger.execute(
        simulator=simulator,
        circuit=None,
        shots=64,
        seed=1,
        role="optimizer_eval",
        eval_index=0,
        transpiled_circuit_hash="h",
    )

    # Attempt 2: the same graph and configuration run again.
    _begin(ledger, budget=3)
    second_run_id = ledger.run_id

    assert first_run_id is not None
    assert second_run_id is not None
    assert first_run_id != second_run_id

    ledger.execute(
        simulator=simulator,
        circuit=None,
        shots=64,
        seed=2,
        role="optimizer_eval",
        eval_index=0,
        transpiled_circuit_hash="h",
    )
    ledger.execute(
        simulator=simulator,
        circuit=None,
        shots=64,
        seed=3,
        role="final_sampling",
        eval_index=-1,
        transpiled_circuit_hash="h",
    )
    ledger.finish_run(optimizer_evaluations=1)

    frame = ledger.as_dataframe()

    assert len(frame) == 3
    assert frame["run_id"].nunique() == 2

    attempts = {
        run_id: group
        for run_id, group in frame.groupby("run_id")
    }

    assert attempts[first_run_id]["execution_index"].tolist() == [0]
    assert attempts[second_run_id]["execution_index"].tolist() == [0, 1]
    assert (attempts[second_run_id]["circuit_executions"] == 2).all()

    # The unfinished attempt is kept and flagged, not deleted.
    with pytest.raises(DatasetValidationError, match="Incomplete attempt"):
        validate_ledger(frame)

    # The finished attempt validates on its own.
    validate_ledger(frame[frame["run_id"] == second_run_id].copy())


def test_append_ledger_preserves_multiple_attempts(tmp_path):
    graph = nx.cycle_graph(4)
    path = tmp_path / "execution_ledger.csv"

    attempts = []

    for _ in range(2):
        ledger = ExecutionLedger()
        run_qaoa(
            graph=graph,
            depth=1,
            optimizer="COBYLA",
            shots=32,
            seed=1000,
            max_circuit_executions=4,
            graph_id="GATTEMPT",
            config_id="C01",
            ledger=ledger,
        )
        attempts.append(ledger)
        append_ledger_csv(ledger.as_dataframe(), path)

    frame = pd.read_csv(path)

    assert frame["run_id"].nunique() == 2
    assert len(frame) == sum(len(a.records) for a in attempts)
    assert (
        frame.groupby("run_id")["execution_index"]
        .apply(lambda values: sorted(values) == list(range(len(values))))
        .all()
    )

    validate_ledger(frame)

    # No fabricated rows may overwrite real rows of the same attempt.
    combined = append_ledger_csv(attempts[0].as_dataframe(), path)
    assert len(combined) == len(frame)


def test_duplicate_execution_index_within_attempt_is_rejected():
    ledger = ExecutionLedger()

    run_qaoa(
        graph=nx.cycle_graph(4),
        depth=1,
        optimizer="COBYLA",
        shots=32,
        seed=1000,
        max_circuit_executions=5,
        graph_id="GDUP",
        config_id="C01",
        ledger=ledger,
    )

    frame = ledger.as_dataframe()
    broken = frame.copy()
    broken.loc[broken.index[1], "execution_index"] = broken.loc[
        broken.index[0], "execution_index"
    ]

    with pytest.raises(DatasetValidationError, match="Duplicate"):
        validate_ledger(broken)


def test_noisy_replicate_association_is_order_independent():
    graph = nx.cycle_graph(4)

    n0 = evaluate_graph(
        graph=graph,
        graph_id="GORDER",
        graph_family="erdos_renyi",
        graph_seed=123,
        noise_condition="N0",
        run_seeds=(1000, 1001),
        exact_max_nodes=20,
        max_circuit_executions=4,
    )

    forward_ledger = ExecutionLedger()
    backward_ledger = ExecutionLedger()

    forward = evaluate_noisy_graph(
        graph=graph,
        graph_id="GORDER",
        graph_family="erdos_renyi",
        graph_seed=123,
        noise_condition="N1",
        n0_results=n0,
        exact_max_nodes=20,
        run_seeds=(1000, 1001),
        ledger=forward_ledger,
    )

    backward = evaluate_noisy_graph(
        graph=graph,
        graph_id="GORDER",
        graph_family="erdos_renyi",
        graph_seed=123,
        noise_condition="N1",
        n0_results=n0,
        exact_max_nodes=20,
        run_seeds=(1001, 1000),
        ledger=backward_ledger,
    )

    key = ["config_id", "run_seed"]

    merged = forward.merge(
        backward,
        on=key,
        suffixes=("_forward", "_backward"),
    )

    assert len(merged) == len(forward)
    assert (
        merged["expected_cut_forward"]
        == merged["expected_cut_backward"]
    ).all()

    def association(ledger):
        frame = ledger.as_dataframe()
        pairs = frame[["qaoa_seed", "replicate_index"]].drop_duplicates()
        return {
            int(seed): int(index)
            for seed, index in pairs.itertuples(index=False)
        }

    expected = {1000: 0, 1001: 1}

    assert association(forward_ledger) == expected
    assert association(backward_ledger) == expected


def test_duplicate_seed_association_is_rejected():
    with pytest.raises(ValueError, match="Duplicate QAOA seeds"):
        evaluate_graph(
            graph=nx.cycle_graph(4),
            graph_id="GDUPE",
            graph_family="erdos_renyi",
            graph_seed=123,
            noise_condition="N0",
            run_seeds=(1000, 1000),
            exact_max_nodes=20,
            max_circuit_executions=4,
        )


def test_missing_seed_association_is_rejected():
    graph = nx.cycle_graph(4)

    n0 = evaluate_graph(
        graph=graph,
        graph_id="GMISS",
        graph_family="erdos_renyi",
        graph_seed=123,
        noise_condition="N0",
        run_seeds=(1000, 1001),
        exact_max_nodes=20,
        max_circuit_executions=4,
    )

    with pytest.raises(ValueError, match="No replicate index"):
        evaluate_noisy_graph(
            graph=graph,
            graph_id="GMISS",
            graph_family="erdos_renyi",
            graph_seed=123,
            noise_condition="N1",
            n0_results=n0,
            exact_max_nodes=20,
            run_seeds=(1000,),
        )
