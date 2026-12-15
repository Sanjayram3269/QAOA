"""Safe real-evaluation interface tests using a synthetic non-prospective graph.

This file uses only the synthetic fixture written under ``tmp_path`` by
``tests/synthetic_helpers.py`` (graph ID ``SYN0001``). It never reads the real
prospective graph manifest or seed manifest and never invokes Aer. The QAOA
simulator boundary at ``src.qaoa._make_simulator`` is replaced by a small
deterministic fake simulator, while the real ``evaluate_graph``,
``evaluate_noisy_graph``, circuit, ledger and prospective runner interfaces are
exercised.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pandas as pd
import pytest
from qiskit.circuit import Parameter
from qiskit.circuit.library import HGate, Measure, RXGate, RZZGate
from qiskit.transpiler import InstructionDurations, Target

from tests.synthetic_helpers import write_synthetic_manifests

ROOT = Path(__file__).resolve().parents[1]


class _FakeResult:
    def __init__(self, counts: dict[str, int]):
        self._counts = counts

    def get_counts(self, circuit=None):
        return dict(self._counts)


class _FakeJob:
    def __init__(self, counts: dict[str, int]):
        self._counts = counts

    def result(self):
        return _FakeResult(self._counts)


class _FakeSimulator:
    """Deterministic simulator double with the AerSimulator run interface."""

    def __init__(self, num_qubits: int):
        self.n = int(num_qubits)
        self.num_qubits = int(num_qubits)
        self.name = "fake_simulator"
        self.dt = 1.0
        self.coupling_map = None
        self.basis_gates = None
        self.instruction_durations = InstructionDurations()
        self.target = Target(num_qubits=self.n)
        self.target.add_instruction(
            HGate(), {(index,): None for index in range(self.n)}
        )
        self.target.add_instruction(
            RXGate(Parameter("theta")),
            {(index,): None for index in range(self.n)},
        )
        self.target.add_instruction(
            RZZGate(Parameter("theta")),
            {
                (left, right): None
                for left in range(self.n)
                for right in range(left + 1, self.n)
            },
        )
        self.target.add_instruction(
            Measure(), {(index,): None for index in range(self.n)}
        )
        self.calls = []

    @property
    def operation_names(self):
        return set(self.target.operation_names)

    def run(self, circuit, shots=256, seed_simulator=0, **kwargs):
        self.calls.append(
            {"shots": int(shots), "seed_simulator": int(seed_simulator)}
        )
        pattern_a = "".join("0" if index % 2 == 0 else "1" for index in range(self.n))
        pattern_b = "".join("1" if index % 2 == 0 else "0" for index in range(self.n))
        half = int(shots) // 2
        counts = {pattern_a: half, pattern_b: int(shots) - half}
        return _FakeJob(counts)


def _synthetic_fixture(tmp_path: Path) -> dict:
    manifest_path, seed_path, manifest = write_synthetic_manifests(
        tmp_path, count=1, manifest_name="gm.csv", seed_name="sm.csv"
    )
    auth = tmp_path / "auth.txt"
    auth.write_text("SYNTHETIC TEST ONLY - NOT A PROSPECTIVE EXECUTION GO", encoding="utf-8")
    os.environ["NQCOMP_PROSPECTIVE_EXECUTION_AUTHORIZED"] = "1"
    return {
        "manifest": manifest,
        "manifest_path": manifest_path,
        "seed_path": seed_path,
        "auth": auth,
    }


@pytest.fixture(autouse=True)
def _env_cleanup():
    yield
    os.environ.pop("NQCOMP_PROSPECTIVE_EXECUTION_AUTHORIZED", None)


@pytest.fixture(autouse=True)
def _allow_only_synthetic_writer_ids(monkeypatch):
    """Allow SYN0001 in the writer's legacy graph-ID allowlist for these tests."""
    import src.prospective_writer as W

    original = W.validate_graphs

    def _validate_synthetic(frame, graph_ids=None):
        allowed = ["SYN0001"] if graph_ids is None else graph_ids
        return original(frame, graph_ids=allowed)

    monkeypatch.setattr(W, "validate_graphs", _validate_synthetic)


def test_real_evaluation_interface_no_allowed_seeds(tmp_path, monkeypatch):
    import src.prospective_runner as R
    import src.qaoa as qaoa_module
    from src.evaluation import evaluate_graph, evaluate_noisy_graph

    fixture = _synthetic_fixture(tmp_path)
    gm = fixture["manifest"]
    gm_path = fixture["manifest_path"]
    sm_path = fixture["seed_path"]
    auth = fixture["auth"]

    simulators = []

    def fake_make_simulator(noise_condition):
        simulator = _FakeSimulator(num_qubits=int(gm.iloc[0]["num_nodes"]))
        simulators.append((noise_condition, simulator))
        return simulator

    monkeypatch.setattr(qaoa_module, "_make_simulator", fake_make_simulator)

    calls = []

    def wrapped_graph(**kwargs):
        calls.append(("graph", dict(kwargs)))
        assert "allowed_seeds" not in kwargs
        return evaluate_graph(**kwargs)

    def wrapped_noisy(**kwargs):
        calls.append(("noisy", dict(kwargs)))
        assert "allowed_seeds" not in kwargs
        return evaluate_noisy_graph(**kwargs)

    monkeypatch.setattr(R, "evaluate_graph", wrapped_graph)
    monkeypatch.setattr(R, "evaluate_noisy_graph", wrapped_noisy)
    monkeypatch.setattr(R, "CONFIG_IDS", ["C01"])
    monkeypatch.setattr(R, "SEEDS", [1000])

    out = tmp_path / "out"
    res = R.run_prospective(
        graph_manifest_path=gm_path,
        seed_manifest_path=sm_path,
        output_dir=out,
        dry_run=False,
        authorization_ref=auth,
        repo_root=ROOT,
    )

    assert res["dry_run"] is False
    assert (out / "attempts.csv").exists()
    assert (out / "execution_ledger.csv").exists()
    assert (out / "graph_verification.json").exists()

    attempts = pd.read_csv(out / "attempts.csv")
    ledger = pd.read_csv(out / "execution_ledger.csv")
    assert not attempts.empty
    assert not ledger.empty
    assert set(attempts.run_id.astype(str)).issubset(set(ledger.run_id.astype(str)))
    assert {"N0", "N1", "N2"}.issubset(set(attempts.noise_condition.astype(str)))

    assert calls, "evaluation function was not invoked"
    assert any(kind == "graph" for kind, _ in calls)
    assert any(kind == "noisy" for kind, _ in calls)
    for _, kwargs in calls:
        assert "allowed_seeds" not in kwargs

    # The fake simulator boundary was used; no Aer simulator was created.
    assert simulators, "simulator boundary was not called"
    assert {noise for noise, _ in simulators} == {"N0", "N1", "N2"}
    assert all(isinstance(sim, _FakeSimulator) for _, sim in simulators)
    assert all(sim.calls for _, sim in simulators)

    # Outputs contain only the synthetic non-prospective graph ID.
    forbidden_ids = {f"G{index:04d}" for index in range(101, 132)}
    for frame in (attempts, ledger):
        graph_ids = set(frame["graph_id"].astype(str))
        assert graph_ids == {"SYN0001"}
        assert graph_ids.isdisjoint(forbidden_ids)
    for path in (
        out / "execution_records.csv",
        out / "execution_manifest.json",
        out / "graph_verification.json",
    ):
        text = path.read_text(encoding="utf-8")
        for forbidden in forbidden_ids:
            assert forbidden not in text

    ghashes = dict(
        zip(gm["graph_id"].astype(str), gm["graph_hash"].astype(str))
    )
    from src.prospective import validate_attempts

    validated = validate_attempts(
        attempts,
        graph_ids=list(gm["graph_id"].astype(str)),
        graph_hashes=ghashes,
    )
    assert not validated.empty


def test_programming_error_propagates_visibly(tmp_path, monkeypatch):
    import src.prospective_runner as R

    fixture = _synthetic_fixture(tmp_path)

    def boom(**kwargs):
        raise TypeError("programming error")

    monkeypatch.setattr(R, "evaluate_graph", boom)
    monkeypatch.setattr(R, "CONFIG_IDS", ["C01"])
    monkeypatch.setattr(R, "SEEDS", [1000])

    out = tmp_path / "out"
    with pytest.raises(TypeError):
        R.run_prospective(
            graph_manifest_path=fixture["manifest_path"],
            seed_manifest_path=fixture["seed_path"],
            output_dir=out,
            dry_run=False,
            authorization_ref=fixture["auth"],
            repo_root=ROOT,
        )

    if (out / "attempts.csv").exists():
        attempts = pd.read_csv(out / "attempts.csv")
        assert attempts.empty or "programming error" not in str(attempts.to_dict())


def test_technical_failure_status_is_not_programming_error(tmp_path, monkeypatch):
    import src.prospective_runner as R

    fixture = _synthetic_fixture(tmp_path)

    def failed_graph(**kwargs):
        return pd.DataFrame(
            {
                "dataset_version": ["nqcomp-2027-v1"],
                "graph_id": [kwargs["graph_id"]],
                "config_id": ["C01"],
                "noise_condition": ["N0"],
                "run_seed": [1000],
                "run_status": ["failed"],
                "expected_approximation_ratio": [float("nan")],
                "optimal_parameters": ["()"],
            }
        )

    def failed_noisy(**kwargs):
        return pd.DataFrame(
            {
                "dataset_version": ["nqcomp-2027-v1"],
                "graph_id": [kwargs["graph_id"]],
                "config_id": ["C01"],
                "noise_condition": [kwargs["noise_condition"]],
                "run_seed": [1000],
                "run_status": ["failed"],
                "expected_approximation_ratio": [float("nan")],
                "optimal_parameters": ["()"],
            }
        )

    monkeypatch.setattr(R, "evaluate_graph", failed_graph)
    monkeypatch.setattr(R, "evaluate_noisy_graph", failed_noisy)
    monkeypatch.setattr(R, "CONFIG_IDS", ["C01"])
    monkeypatch.setattr(R, "SEEDS", [1000])

    out = tmp_path / "out"
    res = R.run_prospective(
        graph_manifest_path=fixture["manifest_path"],
        seed_manifest_path=fixture["seed_path"],
        output_dir=out,
        dry_run=False,
        authorization_ref=fixture["auth"],
        repo_root=ROOT,
    )
    assert res["dry_run"] is False
    attempts = pd.read_csv(out / "attempts.csv")
    assert (attempts.run_status == "failed").any()
