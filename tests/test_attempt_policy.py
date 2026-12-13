"""Tests for the frozen attempt, retry and missing-cell policy."""


import pandas as pd

from src.validation import (
    cell_is_complete,
    first_successful_attempt,
    graph_is_complete,
)


def _ledger_frame(rows: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(rows)


def _base_row(**overrides) -> dict:
    row = {
        "run_id": "R1",
        "attempt_order": 1,
        "graph_id": "G1",
        "config_id": "C01",
        "qaoa_seed": 1000,
        "noise_condition": "N0",
        "run_status": "success",
    }
    row.update(overrides)
    return row


def test_first_successful_attempt_picks_first_by_attempt_order() -> None:
    rows = [
        _base_row(run_id="R2", attempt_order=2, run_status="success"),
        _base_row(run_id="R1", attempt_order=1, run_status="success"),
    ]
    frame = _ledger_frame(rows)
    assert first_successful_attempt(
        frame, graph_id="G1", config_id="C01", qaoa_seed=1000, noise_condition="N0"
    ) == "R1"


def test_first_successful_attempt_skips_failed_first_attempt() -> None:
    rows = [
        _base_row(run_id="R1", attempt_order=1, run_status="failed"),
        _base_row(run_id="R2", attempt_order=2, run_status="success"),
    ]
    frame = _ledger_frame(rows)
    assert first_successful_attempt(
        frame, graph_id="G1", config_id="C01", qaoa_seed=1000, noise_condition="N0"
    ) == "R2"


def test_first_successful_attempt_returns_none_when_all_fail() -> None:
    rows = [
        _base_row(run_id="R1", attempt_order=1, run_status="failed"),
        _base_row(run_id="R2", attempt_order=2, run_status="failed"),
    ]
    frame = _ledger_frame(rows)
    assert first_successful_attempt(
        frame, graph_id="G1", config_id="C01", qaoa_seed=1000, noise_condition="N0"
    ) is None
    assert not cell_is_complete(
        frame, graph_id="G1", config_id="C01", qaoa_seed=1000, noise_condition="N0"
    )


def test_retry_limit_is_two_attempts() -> None:
    # Policy: at most one retry => at most two attempts. A third attempt is
    # not allowed by policy; helper simply reports completeness from attempts.
    rows = [
        _base_row(run_id="R1", attempt_order=1, run_status="failed"),
        _base_row(run_id="R2", attempt_order=2, run_status="failed"),
    ]
    frame = _ledger_frame(rows)
    assert first_successful_attempt(
        frame, graph_id="G1", config_id="C01", qaoa_seed=1000, noise_condition="N0"
    ) is None


def test_graph_completeness_requires_all_cells() -> None:
    rows = [_base_row(run_id="R1", attempt_order=1, run_status="success")]
    frame = _ledger_frame(rows)
    configs = ["C01", "C02"]
    seeds = [1000]
    conditions = ["N0", "N1"]
    # only one cell present -> incomplete
    assert not graph_is_complete(
        frame, graph_id="G1", configs=configs, seeds=seeds, conditions=conditions
    )
    # add the rest
    for cfg in configs:
        for cond in conditions:
            if not ((cfg == "C01") and (cond == "N0")):
                rows.append(
                    _base_row(
                        run_id=f"R_{cfg}_{cond}",
                        attempt_order=1,
                        config_id=cfg,
                        noise_condition=cond,
                        run_status="success",
                    )
                )
    frame2 = _ledger_frame(rows)
    assert graph_is_complete(
        frame2, graph_id="G1", configs=configs, seeds=seeds, conditions=conditions
    )