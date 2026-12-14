import os
import unittest.mock as mock
from pathlib import Path

import pandas as pd
import pytest

from src.prospective_runner import run_prospective, GraphIntegrityError
from src.prospective import resolve_attempts, validate_attempts, validate_cost_ledger, load_manifest


def _gm(tmp_path, root):
    gm = pd.read_csv(root / "docs/revision/phase3c/graphs/prospective_graph_manifest.csv").head(1)
    p = tmp_path / "gm.csv"
    gm.to_csv(p, index=False, lineterminator="\n")
    return gm, p


def test_graph_integrity_rejects_mismatch(tmp_path):
    root = Path(__file__).resolve().parents[1]
    gm, gm_path = _gm(tmp_path, root)
    df = pd.read_csv(gm_path)
    df.loc[0, "graph_hash"] = "0" * 64
    df.to_csv(gm_path, index=False, lineterminator="\n")
    sm = root / "docs/revision/phase3c/seeds/seed_manifest.csv"
    out = tmp_path / "o"
    called = {"n": 0}

    def fe(**k):
        called["n"] += 1
        return pd.DataFrame()

    import src.prospective_runner as r
    with mock.patch.object(r, "evaluate_graph", fe):
        os.environ["NQCOMP_PROSPECTIVE_EXECUTION_AUTHORIZED"] = "1"
        auth = tmp_path / "a.txt"
        auth.write_text("GO")
        with pytest.raises(GraphIntegrityError):
            run_prospective(graph_manifest_path=gm_path, seed_manifest_path=sm,
                           output_dir=out, dry_run=False, authorization_ref=auth,
                           repo_root=root)
        os.environ.pop("NQCOMP_PROSPECTIVE_EXECUTION_AUTHORIZED", None)
    assert called["n"] == 0


def test_persistence_failure_stops(tmp_path):
    root = Path(__file__).resolve().parents[1]
    gm, gm_path = _gm(tmp_path, root)
    sm = root / "docs/revision/phase3c/seeds/seed_manifest.csv"
    out = tmp_path / "o2"

    def fe(**k):
        return pd.DataFrame({"dataset_version": ["nqcomp-2027-v1"], "graph_id": [k["graph_id"]],
            "config_id": ["C01"], "noise_condition": ["N0"], "run_seed": [1000],
            "run_status": ["success"], "expected_approximation_ratio": [0.9],
            "optimal_parameters": ["(0.1,0.2)"]})

    def fn(**k):
        return pd.DataFrame({"dataset_version": ["nqcomp-2027-v1"], "graph_id": [k["graph_id"]],
            "config_id": ["C01"], "noise_condition": [k["noise_condition"]], "run_seed": [1000],
            "run_status": ["success"], "expected_approximation_ratio": [0.85],
            "optimal_parameters": ["(0.1,0.2)"]})

    import src.prospective_runner as r
    with mock.patch.object(r, "evaluate_graph", fe), \
         mock.patch.object(r, "evaluate_noisy_graph", fn), \
         mock.patch.object(r, "save_attempts", side_effect=IOError("disk full")):
        os.environ["NQCOMP_PROSPECTIVE_EXECUTION_AUTHORIZED"] = "1"
        auth = tmp_path / "a.txt"
        auth.write_text("GO")
        with pytest.raises(Exception):
            run_prospective(graph_manifest_path=gm_path, seed_manifest_path=sm,
                           output_dir=out, dry_run=False, authorization_ref=auth,
                           repo_root=root)
        os.environ.pop("NQCOMP_PROSPECTIVE_EXECUTION_AUTHORIZED", None)
