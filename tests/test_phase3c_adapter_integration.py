"""Integration test: Phase 3C.7 writer output -> Phase 3C.6 adapter -> analysis.

Synthetic/non-holdout fixtures only. No QAOA execution, no holdout access.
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

from scripts.analyze_phase3c import build_synthetic_inputs
from src.prospective import (
    ProspectiveValidationError,
    run_pipeline,
    validate_attempts,
    resolve_attempts,
)
from src.prospective_writer import (
    build_execution_records,
    build_cost_skeleton,
    validate_execution_records,
    run_id_for,
)

MANIFEST = ROOT / "docs" / "revision" / "phase3c" / "graphs" / "prospective_graph_manifest_v2.csv"
SEED_MANIFEST = ROOT / "docs" / "revision" / "phase3c" / "seeds" / "seed_manifest_v2.csv"

N_GRAPHS = 2


@pytest.fixture(scope="module")
def integration_dataset(tmp_path_factory):
    tmp_root = tmp_path_factory.mktemp("p3c7_integration")
    # subset manifest (2 graphs) for isolation and speed
    full = pd.read_csv(MANIFEST)
    sub = full.head(N_GRAPHS).copy()
    sub_manifest_path = tmp_root / "manifest_2.csv"
    sub.to_csv(sub_manifest_path, index=False, lineterminator="\n")

    # build synthetic selections/predictions for the same 2 graphs
    gen = build_synthetic_inputs(MANIFEST, tmp_root, n_graphs=N_GRAPHS)
    inputs = tmp_root / "inputs"

    # --- writer records (Phase 3C.7) ---
    records = build_execution_records(
        graph_manifest_path=sub_manifest_path,
        configs=None,
        attempt_orders=(1,),
        execution_status="planned",
    )
    validate_execution_records(records, graph_ids=list(sub["graph_id"].astype(str)))
    records.to_csv(inputs / "execution_records.csv", index=False, lineterminator="\n")

    # --- convert writer records to quality attempts for adapter ---
    quality_value = 0.5
    attempts = pd.DataFrame(
        {
            "dataset_version": records["dataset_version"],
            "graph_id": records["graph_id"],
            "graph_hash": records["graph_hash"],
            "config_id": records["config_id"],
            "noise_condition": records["noise_condition"],
            "qaoa_seed": records["qaoa_seed"],
            "replicate_index": records["replicate_index"],
            "run_id": records["run_id"],
            "attempt_order": records["attempt_order"],
            "run_status": "success",
            "success": 1,
            "expected_approximation_ratio": quality_value,
        }
    )
    attempts.to_csv(inputs / "quality_attempts.csv", index=False, lineterminator="\n")

    # --- cost ledger from writer skeleton, filled with dummy totals ---
    skeleton = build_cost_skeleton(records)
    cost = skeleton.copy()
    cost["optimizer_evaluations"] = 9
    cost["circuit_executions"] = 10
    cost["shots_per_circuit"] = 512
    cost["recorded_shot_budget"] = 512
    cost["total_executed_shots"] = 5120
    cost["wall_seconds"] = 1.0
    cost["run_status"] = "success"
    cost.to_csv(inputs / "cost_ledger.csv", index=False, lineterminator="\n")

    return {
        "root": tmp_root,
        "inputs": inputs,
        "manifest": sub_manifest_path,
        "records": records,
        "attempts": attempts,
        "cost": cost,
        "sub_graph_ids": list(sub["graph_id"].astype(str)),
    }


def test_writer_records_validate(integration_dataset):
    ds = integration_dataset
    recs = ds["records"]
    assert not recs.empty
    # no forbidden outcome columns
    from src.prospective_writer import FORBIDDEN_OUTCOME_COLUMNS
    assert FORBIDDEN_OUTCOME_COLUMNS.isdisjoint(set(recs.columns))
    # execution_status planned
    assert set(recs["execution_status"]) == {"planned"}


def test_run_id_preservation(integration_dataset):
    ds = integration_dataset
    inputs = ds["inputs"]
    out_dir = ds["root"] / "out"
    result = run_pipeline(
        quality_attempts=inputs / "quality_attempts.csv",
        pred_dir=inputs,
        manifest_path=ds["manifest"],
        output_dir=out_dir,
        cost_ledger=inputs / "cost_ledger.csv",
        bootstrap_reps=200,
        signflip_reps=1000,
    )
    writer_run_ids = set(ds["records"]["run_id"].astype(str))
    resolved = result["resolved_attempts"]
    assert set(resolved["primary_run_id"].astype(str)).issubset(writer_run_ids)
    # aggregate source_run_ids contains writer run_ids
    agg = result["aggregate_quality"]
    for val in agg["source_run_ids"].astype(str):
        for rid in val.split(";"):
            assert rid in writer_run_ids


def test_seed_preservation(integration_dataset):
    ds = integration_dataset
    inputs = ds["inputs"]
    out_dir = ds["root"] / "out2"
    result = run_pipeline(
        quality_attempts=inputs / "quality_attempts.csv",
        pred_dir=inputs,
        manifest_path=ds["manifest"],
        output_dir=out_dir,
        cost_ledger=inputs / "cost_ledger.csv",
        bootstrap_reps=200,
        signflip_reps=1000,
    )
    agg = result["aggregate_quality"]
    assert set(agg["qaoa_seeds"].astype(str)) == {"1000;1001;1002"}


def test_attempt_identity_and_schema(integration_dataset):
    ds = integration_dataset
    inputs = ds["inputs"]
    attempts = pd.read_csv(inputs / "quality_attempts.csv")
    manifest = ds["manifest"]
    import json
    m = pd.read_csv(manifest)
    gids = list(m["graph_id"].astype(str))
    ghashes = dict(zip(m["graph_id"].astype(str), m["graph_hash"].astype(str)))
    validated = validate_attempts(attempts, graph_ids=gids, graph_hashes=ghashes)
    assert len(validated) == len(attempts)
    # attempt_order preserved
    assert set(validated["attempt_order"].astype(int)) == {1}
    # run_id non-empty
    assert not validated["run_id"].astype(str).str.strip().eq("").any()


def test_retry_handling(integration_dataset):
    ds = integration_dataset
    inputs = ds["inputs"]
    attempts = pd.read_csv(inputs / "quality_attempts.csv").copy()
    # make first attempt of first cell fail, add a retry attempt (A2) that succeeds
    first_cell = attempts.iloc[0].copy()
    # mark original attempt as failed
    attempts.loc[0, "run_status"] = "failed"
    attempts.loc[0, "success"] = 0
    attempts.loc[0, "expected_approximation_ratio"] = float("nan")
    # build retry run id using writer scheme
    retry_rid = run_id_for(
        graph_id=str(first_cell["graph_id"]),
        config_id=str(first_cell["config_id"]),
        noise_condition=str(first_cell["noise_condition"]),
        qaoa_seed=int(first_cell["qaoa_seed"]),
        attempt_order=2,
    )
    retry_row = first_cell.copy()
    retry_row["run_id"] = retry_rid
    retry_row["attempt_order"] = 2
    retry_row["run_status"] = "success"
    retry_row["success"] = 1
    retry_row["expected_approximation_ratio"] = 0.7
    attempts = pd.concat([attempts, pd.DataFrame([retry_row])], ignore_index=True)
    # write to temp
    retry_path = ds["root"] / "retry_attempts.csv"
    attempts.to_csv(retry_path, index=False, lineterminator="\n")
    manifest = ds["manifest"]
    m = pd.read_csv(manifest)
    gids = list(m["graph_id"].astype(str))
    ghashes = dict(zip(m["graph_id"].astype(str), m["graph_hash"].astype(str)))
    validated = validate_attempts(pd.read_csv(retry_path), graph_ids=gids, graph_hashes=ghashes)
    resolved, missing = resolve_attempts(validated)
    # the retried cell should resolve to the retry run id
    mask = (
        (resolved["graph_id"].astype(str) == str(first_cell["graph_id"]))
        & (resolved["config_id"].astype(str) == str(first_cell["config_id"]))
        & (resolved["noise_condition"].astype(str) == str(first_cell["noise_condition"]))
        & (resolved["qaoa_seed"].astype(int) == int(first_cell["qaoa_seed"]))
    )
    assert mask.any()
    assert resolved.loc[mask, "primary_run_id"].iloc[0] == retry_rid
    assert bool(resolved.loc[mask, "retried"].iloc[0]) is True


def test_lineage_preservation(integration_dataset):
    ds = integration_dataset
    cost = ds["cost"]
    # N0 has empty parent
    n0 = cost[cost["noise_condition"] == "N0"]
    assert (n0["parent_run_id"].astype(str).str.strip() == "").all()
    # N1/N2 parent points to matching N0 run id
    for noise in ("N1", "N2"):
        sub = cost[cost["noise_condition"] == noise]
        for _, r in sub.iterrows():
            expected_parent = str(r["run_id"]).replace(f"-{noise}-", "-N0-")
            # run_id format PEX-...-N1-... ; parent is N0 with same rest
            # compute expected via writer helper instead
            from src.prospective_writer import parent_run_id_for
            exp = parent_run_id_for(
                graph_id=str(r["graph_id"]),
                config_id=str(r["config_id"]),
                noise_condition=noise,
                qaoa_seed=int(r["qaoa_seed"]),
                attempt_order=int(r["attempt_order"]),
            )
            assert str(r["parent_run_id"]) == exp
            assert str(r["parent_run_id"]) != ""


def test_provenance_preservation(integration_dataset):
    ds = integration_dataset
    records = ds["records"]
    assert set(records["dataset_version"].astype(str)) == {"nqcomp-2027-v1"}
    assert not records["code_commit"].astype(str).str.strip().eq("").any()
    assert not records["source_tree_hash"].astype(str).str.strip().eq("").any()


def test_output_isolation(integration_dataset):
    ds = integration_dataset
    out_dir = ds["root"] / "out_iso"
    inputs = ds["inputs"]
    result = run_pipeline(
        quality_attempts=inputs / "quality_attempts.csv",
        pred_dir=inputs,
        manifest_path=ds["manifest"],
        output_dir=out_dir,
        cost_ledger=inputs / "cost_ledger.csv",
        bootstrap_reps=200,
        signflip_reps=1000,
    )
    # output dir must not be under protected roots
    protected = ["data/prospective", "data/ml/freeze", "data/raw", "data/results", "results"]
    out_str = str(out_dir).replace("\\", "/")
    for p in protected:
        assert p not in out_str
    assert out_dir.exists()


def test_n0_n1_n2_all_present(integration_dataset):
    ds = integration_dataset
    records = ds["records"]
    assert set(records["noise_condition"]) == {"N0", "N1", "N2"}
