import atexit
import os
import shutil
import tempfile
from pathlib import Path

import pandas as pd
import pytest

from tests.synthetic_helpers import write_synthetic_manifests

_SYNTH_TMP = Path(tempfile.mkdtemp(prefix="nqcomp_test_runner_"))
atexit.register(shutil.rmtree, _SYNTH_TMP, True)
GM_PATH, SM_PATH, SYN_GM = write_synthetic_manifests(_SYNTH_TMP, count=2)

from src.prospective_runner import (
    AuthorizationError,
    build_manifest,
    completed_cells,
    expected_cells,
    is_protected_path,
    raw_to_attempts,
    require_authorization,
    run_prospective,
    verify_backup,
    backup_file,
)


@pytest.fixture(autouse=True)
def _allow_synthetic_graph_ids(monkeypatch):
    import src.prospective_writer as W

    original = W.validate_graphs
    allowed = list(SYN_GM["graph_id"].astype(str))

    def _validate(frame, graph_ids=None):
        return original(frame, graph_ids=allowed if graph_ids is None else graph_ids)

    monkeypatch.setattr(W, "validate_graphs", _validate)


def test_authorization_rejected_without_env(tmp_path):
    auth_file = tmp_path / "auth.txt"
    auth_file.write_text("GO", encoding="utf-8")
    os.environ.pop("NQCOMP_PROSPECTIVE_EXECUTION_AUTHORIZED", None)
    with pytest.raises(AuthorizationError):
        require_authorization(auth_file)


def test_authorization_rejected_without_file(tmp_path):
    os.environ["NQCOMP_PROSPECTIVE_EXECUTION_AUTHORIZED"] = "1"
    try:
        with pytest.raises(AuthorizationError):
            require_authorization(tmp_path / "missing.txt")
    finally:
        os.environ.pop("NQCOMP_PROSPECTIVE_EXECUTION_AUTHORIZED", None)


def test_dry_run_produces_planned_records(tmp_path):
    root = Path(__file__).resolve().parents[1]
    gm = GM_PATH
    sm = SM_PATH
    out = tmp_path / "out"
    res = run_prospective(
        graph_manifest_path=gm,
        seed_manifest_path=sm,
        output_dir=out,
        dry_run=True,
        repo_root=root,
    )
    assert res["dry_run"] is True
    assert (out / "execution_records.csv").exists()
    assert (out / "execution_manifest.json").exists()
    import json
    m = json.loads((out / "execution_manifest.json").read_text())
    assert m["dry_run"] is True
    assert m["retry_policy_status"] == "PENDING_D31"
    assert m["governance_authorization"] is None


def test_dry_run_does_not_create_outcomes(tmp_path):
    root = Path(__file__).resolve().parents[1]
    gm = GM_PATH
    sm = SM_PATH
    out = tmp_path / "out"
    run_prospective(graph_manifest_path=gm, seed_manifest_path=sm, output_dir=out, dry_run=True, repo_root=root)
    assert not (out / "attempts.csv").exists()


def test_protected_path_rejected(tmp_path):
    root = Path(__file__).resolve().parents[1]
    assert is_protected_path(root / "data" / "results", root) is True
    assert is_protected_path(root / "data" / "prospective", root) is True
    out = root / "data" / "results" / "x"
    with pytest.raises(Exception):
        run_prospective(
            graph_manifest_path=GM_PATH,
            output_dir=out,
            dry_run=True,
            repo_root=root,
        )


def test_backup_roundtrip(tmp_path):
    src = tmp_path / "a.csv"
    src.write_text("x,y\n1,2\n", encoding="utf-8")
    bdir = tmp_path / "backup"
    backup_file(src, bdir)
    backup = bdir / src.name
    assert verify_backup(src, backup) is True
    # corrupt backup
    backup.write_text("bad", encoding="utf-8")
    assert verify_backup(src, backup) is False


def test_completed_cells_and_expected():
    df = pd.DataFrame(
        {
            "graph_id": ["SYN0001"],
            "config_id": ["C01"],
            "noise_condition": ["N0"],
            "qaoa_seed": [1000],
        }
    )
    cells = completed_cells(df)
    assert ("SYN0001", "C01", "N0", 1000) in cells
    exp = expected_cells(["SYN0001"])
    assert len(exp) == 12 * 3 * 3


def test_raw_to_attempts_synthetic(tmp_path):
    gm = SYN_GM.head(1).copy()
    ghm = dict(zip(gm["graph_id"].astype(str), gm["graph_hash"].astype(str)))
    raw = pd.DataFrame(
        {
            "dataset_version": ["nqcomp-2027-v1"],
            "graph_id": ["SYN0001"],
            "config_id": ["C01"],
            "noise_condition": ["N0"],
            "run_seed": [1000],
            "run_status": ["success"],
            "expected_approximation_ratio": [0.9],
            "optimal_parameters": ["(0.1,0.2)"],
        }
    )
    # add required? raw_to_attempts only uses these
    attempts = raw_to_attempts(raw, graph_hash_map=ghm, attempt_order=1)
    assert "run_id" in attempts.columns
    assert attempts["run_id"].iloc[0].startswith("PEX-")


def test_manifest_contains_required_fields(tmp_path):
    gm = GM_PATH
    sm = SM_PATH
    m = build_manifest(output_dir=tmp_path, graph_manifest_path=gm, seed_manifest_path=sm, authorization=None, dry_run=True)
    for key in [
        "manifest_schema_version",
        "git_commit",
        "source_tree_hash",
        "config_registry",
        "config_hash",
        "graph_spec_hash",
        "seeds",
        "noise_conditions",
        "optimizer_settings",
        "shot_settings",
        "dependencies",
        "backend",
        "execution_scope",
        "output_location",
        "governance_authorization",
        "retry_policy_status",
    ]:
        assert key in m


def test_execute_without_authorization_rejected(tmp_path):
    root = Path(__file__).resolve().parents[1]
    gm = GM_PATH
    sm = SM_PATH
    out = tmp_path / "out"
    os.environ.pop("NQCOMP_PROSPECTIVE_EXECUTION_AUTHORIZED", None)
    with pytest.raises(Exception):
        run_prospective(
            graph_manifest_path=gm,
            seed_manifest_path=sm,
            output_dir=out,
            dry_run=False,
            authorization_ref=None,
            repo_root=root,
        )


def test_authorized_run_with_fake_engine(tmp_path, monkeypatch):
    import os
    root = Path(__file__).resolve().parents[1]
    gm_full = pd.read_csv(GM_PATH).head(1)
    gm_path = tmp_path / "gm.csv"
    gm_full.to_csv(gm_path, index=False, lineterminator="\n")
    sm_path = SM_PATH

    def fake_eval_graph(**kwargs):
        return pd.DataFrame(
            {
                "dataset_version": ["nqcomp-2027-v1"],
                "graph_id": [kwargs["graph_id"]],
                "config_id": ["C01"],
                "noise_condition": ["N0"],
                "run_seed": [1000],
                "run_status": ["success"],
                "expected_approximation_ratio": [0.9],
                "optimal_parameters": ["(0.1,0.2)"],
            }
        )

    def fake_eval_noisy(**kwargs):
        return pd.DataFrame(
            {
                "dataset_version": ["nqcomp-2027-v1"],
                "graph_id": [kwargs["graph_id"]],
                "config_id": ["C01"],
                "noise_condition": [kwargs["noise_condition"]],
                "run_seed": [1000],
                "run_status": ["success"],
                "expected_approximation_ratio": [0.85],
                "optimal_parameters": ["(0.1,0.2)"],
            }
        )

    import src.prospective_runner as runner
    monkeypatch.setattr(runner, "evaluate_graph", fake_eval_graph)
    monkeypatch.setattr(runner, "evaluate_noisy_graph", fake_eval_noisy)

    auth_file = tmp_path / "auth.txt"
    auth_file.write_text("GO authorized", encoding="utf-8")
    os.environ["NQCOMP_PROSPECTIVE_EXECUTION_AUTHORIZED"] = "1"
    try:
        out = tmp_path / "out"
        res = run_prospective(
            graph_manifest_path=gm_path,
            seed_manifest_path=sm_path,
            output_dir=out,
            dry_run=False,
            authorization_ref=auth_file,
            repo_root=root,
        )
        assert res["dry_run"] is False
        assert (out / "attempts.csv").exists()
        assert (out / "execution_manifest.json").exists()
        # validate attempts
        from src.prospective import validate_attempts
        attempts = pd.read_csv(out / "attempts.csv")
        ghm = dict(zip(gm_full["graph_id"].astype(str), gm_full["graph_hash"].astype(str)))
        validate_attempts(attempts, graph_ids=["SYN0001"], graph_hashes=ghm)
    finally:
        os.environ.pop("NQCOMP_PROSPECTIVE_EXECUTION_AUTHORIZED", None)
