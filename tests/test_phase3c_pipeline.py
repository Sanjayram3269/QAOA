"""End-to-end tests for the Phase 3C.6 prospective pipeline.

Every test calls the real loader, retry resolver, aggregator, decision
validator, complete-case policy and analysis entry point. No QAOA runs.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.analyze_phase3c import build_synthetic_inputs  # noqa: E402
from src.prospective import (  # noqa: E402
    ProspectiveValidationError,
    aggregate_quality,
    run_pipeline,
)

MANIFEST = ROOT / "docs" / "revision" / "phase3c" / "graphs" / "prospective_graph_manifest_v2.csv"


@pytest.fixture(scope="module")
def base_dataset(tmp_path_factory):
    root = tmp_path_factory.mktemp("phase3c_base")
    build_synthetic_inputs(MANIFEST, root, n_graphs=30)
    return root / "inputs"


def copy_inputs(base_dataset: Path, tmp_path: Path) -> Path:
    destination = tmp_path / "inputs"
    shutil.copytree(base_dataset, destination)
    return destination


def read_attempts(data: Path) -> pd.DataFrame:
    return pd.read_csv(data / "quality_attempts.csv")


def write_attempts(data: Path, frame: pd.DataFrame) -> None:
    frame.to_csv(data / "quality_attempts.csv", index=False, lineterminator="\n")


def run(data: Path, *, output: Path | None = None, cost: bool = False, **kwargs):
    return run_pipeline(
        quality_attempts=data / "quality_attempts.csv",
        pred_dir=data,
        manifest_path=MANIFEST,
        output_dir=output or (data / "out"),
        cost_ledger=(data / "cost_ledger.csv") if cost else None,
        bootstrap_reps=200,
        signflip_reps=1000,
        **kwargs,
    )


def edit_selection(data: Path, method_file: str, mutator) -> None:
    path = data / method_file
    frame = pd.read_csv(path)
    frame = mutator(frame)
    frame.to_csv(path, index=False, lineterminator="\n")


def test_complete_synthetic_dataset_end_to_end(tmp_path, base_dataset):
    data = copy_inputs(base_dataset, tmp_path)
    outputs = run(data, cost=True)

    assert outputs["analysis_manifest"]["n_complete_graphs"] == 30
    assert outputs["analysis_manifest"]["confirmatory"] is True
    assert outputs["analysis_manifest"]["analysis_status"] == "confirmatory_complete_case"
    assert outputs["exclusions"].empty

    aggregate = outputs["aggregate_quality"]
    assert len(aggregate) == 30 * 12 * 3
    assert (aggregate["n_seeds"] == 3).all()
    assert set(aggregate["qaoa_seeds"]) == {"1000;1001;1002"}

    matrix = outputs["graph_level_matrix"]
    assert len(matrix) == 30
    assert matrix.loc["G0131", "M1_fixed"] == pytest.approx(0.80)

    primary = outputs["primary"].set_index("method")
    assert primary.loc["M2_rule", "mean_paired_difference"] == pytest.approx(0.02)
    assert primary.loc["M3_nearest", "mean_paired_difference"] == pytest.approx(0.04)
    assert primary.loc["M4_extra_trees", "mean_paired_difference"] == pytest.approx(0.06)
    assert primary.loc["M5_pairwise_logistic", "mean_paired_difference"] == pytest.approx(0.08)
    assert (primary["n_graphs"] == 30).all()
    assert (primary["confirmatory"] == True).all()  # noqa: E712
    assert primary["signflip_p_holm"].max() < 0.01

    cost_summary = outputs["cost_summary"].set_index("noise_condition")
    assert cost_summary.loc["ALL", "attempts"] == 30 * 12 * 3 * 3
    assert cost_summary.loc["ALL", "failed"] == 0

    for name in (
        "primary_comparisons.csv",
        "exclusions.csv",
        "aggregate_quality.csv",
        "graph_completeness.csv",
        "analysis_manifest.json",
        "provenance_report.json",
        "cost_summary.csv",
    ):
        assert (data / "out" / name).exists(), name


def test_missing_seed_cell_excludes_graph(tmp_path, base_dataset):
    data = copy_inputs(base_dataset, tmp_path)
    frame = read_attempts(data)
    mask = (
        (frame["graph_id"] == "G0131")
        & (frame["config_id"] == "C03")
        & (frame["noise_condition"] == "N1")
        & (frame["qaoa_seed"] == 1001)
    )
    write_attempts(data, frame[~mask])

    outputs = run(data)
    assert outputs["analysis_manifest"]["n_complete_graphs"] == 29
    assert "G0131" not in outputs["complete_graphs"]
    exclusions = outputs["exclusions"]
    assert set(exclusions.loc[exclusions["graph_id"] == "G0131", "stage"]) == {
        "seed_aggregation"
    }
    assert (outputs["primary"]["n_graphs"] == 29).all()


def test_retry_uses_first_success_not_best_quality(tmp_path, base_dataset):
    data = copy_inputs(base_dataset, tmp_path)
    frame = read_attempts(data)
    cell = (
        (frame["graph_id"] == "G0131")
        & (frame["config_id"] == "C05")
        & (frame["noise_condition"] == "N0")
        & (frame["qaoa_seed"] == 1000)
    )
    frame.loc[cell, "run_id"] = "RETRY-CELL-A1"
    frame.loc[cell, "expected_approximation_ratio"] = 0.10
    retry = frame.loc[cell].copy()
    retry["run_id"] = "RETRY-CELL-A2"
    retry["attempt_order"] = 2
    retry["expected_approximation_ratio"] = 0.99
    write_attempts(data, pd.concat([frame, retry], ignore_index=True))

    outputs = run(data)
    resolved = outputs["resolved_attempts"]
    row = resolved[
        (resolved["graph_id"] == "G0131")
        & (resolved["config_id"] == "C05")
        & (resolved["noise_condition"] == "N0")
        & (resolved["qaoa_seed"] == 1000)
    ].iloc[0]
    assert row["primary_run_id"] == "RETRY-CELL-A1"
    assert row["attempt_order"] == 1
    assert row["quality"] == pytest.approx(0.10)
    assert bool(row["retried"]) is True


def test_failed_first_attempt_uses_retry(tmp_path, base_dataset):
    data = copy_inputs(base_dataset, tmp_path)
    frame = read_attempts(data)
    cell = (
        (frame["graph_id"] == "G0131")
        & (frame["config_id"] == "C05")
        & (frame["noise_condition"] == "N0")
        & (frame["qaoa_seed"] == 1000)
    )
    frame.loc[cell, "run_id"] = "FAILED-CELL-A1"
    frame.loc[cell, "run_status"] = "failed"
    frame.loc[cell, "success"] = 0
    frame.loc[cell, "expected_approximation_ratio"] = float("nan")
    retry = frame.loc[cell].copy()
    retry["run_id"] = "RETRY-CELL-A2"
    retry["attempt_order"] = 2
    retry["run_status"] = "success"
    retry["success"] = 1
    retry["expected_approximation_ratio"] = 0.84
    write_attempts(data, pd.concat([frame, retry], ignore_index=True))

    outputs = run(data)
    assert outputs["analysis_manifest"]["n_complete_graphs"] == 30
    resolved = outputs["resolved_attempts"]
    row = resolved[
        (resolved["graph_id"] == "G0131")
        & (resolved["config_id"] == "C05")
        & (resolved["noise_condition"] == "N0")
        & (resolved["qaoa_seed"] == 1000)
    ].iloc[0]
    assert row["primary_run_id"] == "RETRY-CELL-A2"
    assert int(row["failed_attempts"]) == 1


def test_retry_exhaustion_marks_cell_missing(tmp_path, base_dataset):
    data = copy_inputs(base_dataset, tmp_path)
    frame = read_attempts(data)
    cell = (
        (frame["graph_id"] == "G0131")
        & (frame["config_id"] == "C05")
        & (frame["noise_condition"] == "N0")
        & (frame["qaoa_seed"] == 1000)
    )
    frame.loc[cell, "run_id"] = "EXHAUST-A1"
    frame.loc[cell, "run_status"] = "failed"
    frame.loc[cell, "success"] = 0
    frame.loc[cell, "expected_approximation_ratio"] = float("nan")
    retry = frame.loc[cell].copy()
    retry["run_id"] = "EXHAUST-A2"
    retry["attempt_order"] = 2
    write_attempts(data, pd.concat([frame, retry], ignore_index=True))

    outputs = run(data)
    assert outputs["analysis_manifest"]["n_complete_graphs"] == 29
    stages = set(
        outputs["exclusions"].loc[
            outputs["exclusions"]["graph_id"] == "G0131", "stage"
        ]
    )
    assert "attempt_resolution" in stages
    assert "seed_aggregation" in stages


def test_missing_model_selection_excludes_graph(tmp_path, base_dataset):
    data = copy_inputs(base_dataset, tmp_path)
    edit_selection(
        data,
        "M4_selections.csv",
        lambda frame: frame[
            ~(
                (frame["graph_id"] == "G0131")
                & (frame["noise_condition"] == "N0")
                & (frame["budget"] == "B256")
            )
        ],
    )
    outputs = run(data)
    assert outputs["analysis_manifest"]["n_complete_graphs"] == 29
    missing = outputs["exclusions"]
    rows = missing[
        (missing["graph_id"] == "G0131") & (missing["stage"] == "decision_validation")
    ]
    assert len(rows) == 1
    assert rows.iloc[0]["missing_key"] == "M4_extra_trees|G0131|N0|B256"


def test_incomplete_graph_is_not_complete(tmp_path, base_dataset):
    data = copy_inputs(base_dataset, tmp_path)
    frame = read_attempts(data)
    write_attempts(data, frame[frame["graph_id"] != "G0102"])
    outputs = run(data)
    completeness = outputs["completeness"].set_index("graph_id")
    assert not bool(completeness.loc["G0102", "complete"])
    assert "G0102" not in outputs["complete_graphs"]
    assert outputs["analysis_manifest"]["n_excluded_graphs"] == 1


def test_invalid_configuration_is_rejected(tmp_path, base_dataset):
    data = copy_inputs(base_dataset, tmp_path)
    edit_selection(data, "M2_selections.csv", lambda frame: frame.assign(selected_config_id="C99"))
    with pytest.raises(ProspectiveValidationError, match="unknown configuration"):
        run(data)


def test_invalid_budget_is_rejected(tmp_path, base_dataset):
    data = copy_inputs(base_dataset, tmp_path)
    edit_selection(data, "M3_selections.csv", lambda frame: frame.assign(budget="B999"))
    with pytest.raises(ProspectiveValidationError, match="budgets"):
        run(data)


def test_wrong_dataset_version_is_rejected(tmp_path, base_dataset):
    data = copy_inputs(base_dataset, tmp_path)
    frame = read_attempts(data)
    frame.loc[0, "dataset_version"] = "nqcomp-2026-v0"
    write_attempts(data, frame)
    with pytest.raises(ProspectiveValidationError, match="dataset_version"):
        run(data)


def test_wrong_graph_hash_is_rejected(tmp_path, base_dataset):
    data = copy_inputs(base_dataset, tmp_path)
    frame = read_attempts(data)
    frame.loc[frame["graph_id"] == "G0131", "graph_hash"] = "0" * 64
    write_attempts(data, frame)
    with pytest.raises(ProspectiveValidationError, match="graph_hash"):
        run(data)


def test_conflicting_duplicate_run_identity_is_rejected(tmp_path, base_dataset):
    data = copy_inputs(base_dataset, tmp_path)
    frame = read_attempts(data)
    duplicate = frame.iloc[[0]].copy()
    duplicate["config_id"] = "C12"
    write_attempts(data, pd.concat([frame, duplicate], ignore_index=True))
    with pytest.raises(ProspectiveValidationError, match="duplicate run identity"):
        run(data)


def test_duplicate_attempt_order_is_rejected(tmp_path, base_dataset):
    data = copy_inputs(base_dataset, tmp_path)
    frame = read_attempts(data)
    duplicate = frame.iloc[[0]].copy()
    duplicate["run_id"] = "SECOND-RUN"
    write_attempts(data, pd.concat([frame, duplicate], ignore_index=True))
    with pytest.raises(ProspectiveValidationError, match="attempt_order"):
        run(data)


def test_duplicate_seed_cell_before_aggregation_is_rejected():
    frame = pd.DataFrame(
        [
            {
                "graph_id": "G0131",
                "config_id": "C01",
                "noise_condition": "N0",
                "qaoa_seed": 1000,
                "quality": 0.5,
                "primary_run_id": "R1",
                "retried": False,
            },
            {
                "graph_id": "G0131",
                "config_id": "C01",
                "noise_condition": "N0",
                "qaoa_seed": 1000,
                "quality": 0.5,
                "primary_run_id": "R2",
                "retried": False,
            },
        ]
    )
    with pytest.raises(ProspectiveValidationError, match="Duplicate seed-level"):
        aggregate_quality(frame, graph_ids=["G0131"])


def test_cost_ledger_parent_mismatch_is_rejected(tmp_path, base_dataset):
    data = copy_inputs(base_dataset, tmp_path)
    ledger = pd.read_csv(data / "cost_ledger.csv")
    target = (
        (ledger["graph_id"] == "G0131")
        & (ledger["config_id"] == "C01")
        & (ledger["noise_condition"] == "N1")
        & (ledger["qaoa_seed"] == 1000)
    )
    wrong_parent = (
        (ledger["graph_id"] == "G0131")
        & (ledger["config_id"] == "C02")
        & (ledger["noise_condition"] == "N0")
        & (ledger["qaoa_seed"] == 1000)
    )
    ledger.loc[target, "parent_run_id"] = ledger.loc[wrong_parent, "run_id"].iloc[0]
    ledger.to_csv(data / "cost_ledger.csv", index=False, lineterminator="\n")
    with pytest.raises(ProspectiveValidationError, match="Parent-N0 association mismatch"):
        run(data, cost=True)


def test_cost_ledger_missing_parent_is_rejected(tmp_path, base_dataset):
    data = copy_inputs(base_dataset, tmp_path)
    ledger = pd.read_csv(data / "cost_ledger.csv")
    ledger.loc[ledger["noise_condition"] == "N2", "parent_run_id"] = ""
    ledger.to_csv(data / "cost_ledger.csv", index=False, lineterminator="\n")
    with pytest.raises(ProspectiveValidationError, match="missing parent_run_id"):
        run(data, cost=True)


def test_common_complete_case_set_for_all_four_comparisons(tmp_path, base_dataset):
    data = copy_inputs(base_dataset, tmp_path)
    frame = read_attempts(data)
    write_attempts(data, frame[~frame["graph_id"].isin(["G0131", "G0102"])])
    outputs = run(data)
    assert outputs["analysis_manifest"]["n_complete_graphs"] == 28
    assert set(outputs["primary"]["n_graphs"]) == {28}
    assert outputs["graph_level_matrix"].index.tolist() == outputs["complete_graphs"]
    excluded = set(outputs["exclusions"]["graph_id"])
    assert excluded == {"G0131", "G0102"}


def test_below_threshold_is_descriptive_only(tmp_path, base_dataset):
    root = tmp_path / "small"
    build_synthetic_inputs(MANIFEST, root, n_graphs=23)
    data = root / "inputs"
    outputs = run(data)
    assert outputs["analysis_manifest"]["n_complete_graphs"] == 23
    assert outputs["analysis_manifest"]["confirmatory"] is False
    assert outputs["analysis_manifest"]["analysis_status"] == "descriptive_only_incomplete_primary"
    assert (outputs["primary"]["confirmatory"] == False).all()  # noqa: E712


def test_pipeline_is_deterministic(tmp_path, base_dataset):
    data = copy_inputs(base_dataset, tmp_path)
    first = run(data, output=tmp_path / "out1")
    second = run(data, output=tmp_path / "out2")
    pd.testing.assert_frame_equal(first["primary"], second["primary"])
    pd.testing.assert_frame_equal(
        first["aggregate_quality"], second["aggregate_quality"]
    )
    assert (
        (tmp_path / "out1" / "primary_comparisons.csv").read_bytes()
        == (tmp_path / "out2" / "primary_comparisons.csv").read_bytes()
    )
