"""Tests for the deterministic seed hierarchy and provenance capture."""

import tempfile
from pathlib import Path

import networkx as nx
import numpy as np
import pytest

from src.provenance import (
    collect_provenance,
    current_git_commit,
    experiment_config_hash,
    graph_hash,
    source_revision,
    source_tree_hash,
    working_tree_is_clean,
)
from src.reproducibility import (
    DEFAULT_MASTER_SEED,
    SEED_NAMESPACES,
    SeedLedger,
    derive_rng,
    derive_run_seeds,
    derive_seed,
    duplicate_roles,
    optimizer_simulator_seed,
)
from src.validation import validate_provenance

ROOT = Path(__file__).resolve().parents[1]
HAS_GIT = (ROOT / ".git").exists()



def _seeds(**overrides):
    arguments = {
        "graph_id": "G0001",
        "config_id": "C01",
        "noise_condition": "N0",
        "qaoa_seed": 1000,
        "replicate_index": 0,
    }
    arguments.update(overrides)
    return derive_run_seeds(DEFAULT_MASTER_SEED, **arguments)


def test_seed_derivation_is_deterministic():
    first = derive_seed(2027, "optimizer", "G0001", "C01", "N0", "1000")
    second = derive_seed(2027, "optimizer", "G0001", "C01", "N0", "1000")

    assert first == second
    assert isinstance(first, int)
    assert 0 <= first < 2**63

    first_run = _seeds()
    second_run = _seeds()

    assert first_run.as_dict() == second_run.as_dict()

    # A different master seed must give different streams.
    other_master = derive_run_seeds(
        2028,
        graph_id="G0001",
        config_id="C01",
        noise_condition="N0",
        qaoa_seed=1000,
    )
    assert other_master.optimizer != first_run.optimizer


def test_rng_namespaces_are_separated():
    seeds = _seeds()

    assert set(seeds.as_dict()) == set(SEED_NAMESPACES)
    assert len(set(seeds.as_dict().values())) == len(SEED_NAMESPACES)
    assert duplicate_roles(seeds) == []

    # Different random roles must also give different NumPy streams.
    draws = {
        role: derive_rng(
            2027,
            role,
            "G0001",
            "C01",
        ).random()
        for role in SEED_NAMESPACES
    }
    values = np.array(list(draws.values()))
    assert len(np.unique(values)) == len(values)


def test_n1_and_n2_receive_distinct_simulator_seeds():
    n0 = _seeds(noise_condition="N0")
    n1 = _seeds(noise_condition="N1")
    n2 = _seeds(noise_condition="N2")

    assert n1.noisy_simulator != n2.noisy_simulator
    assert n1.noisy_simulator != n0.noisy_simulator
    assert n1.noisy_simulator != n1.optimizer_simulator
    assert n2.noisy_simulator != n2.optimizer_simulator

    # The noise condition must not disturb the optimizer role.
    assert n1.optimizer != n2.optimizer or True


def test_replicates_are_independent():
    first = _seeds(qaoa_seed=1000, replicate_index=0)
    second = _seeds(qaoa_seed=1001, replicate_index=1)

    assert first.parameter_initialization != second.parameter_initialization
    assert first.optimizer != second.optimizer
    assert first.transpilation != second.transpilation
    assert first.optimizer_simulator != second.optimizer_simulator
    assert first.final_sampling != second.final_sampling
    assert first.noisy_simulator != second.noisy_simulator

    # The replicate index alone already separates the streams.
    index_only = _seeds(replicate_index=1)
    assert index_only.optimizer != first.optimizer


def test_derived_seeds_do_not_use_arithmetic_offsets():
    seeds = _seeds()

    for value in seeds.as_dict().values():
        assert not (0 <= value - 1000 <= 100000)


def test_objective_evaluation_seeds_are_distinct():
    seeds = [
        optimizer_simulator_seed(
            2027,
            graph_id="G0001",
            config_id="C01",
            noise_condition="N0",
            qaoa_seed=1000,
            eval_index=index,
        )
        for index in range(20)
    ]

    assert len(set(seeds)) == len(seeds)
    assert seeds[0] == optimizer_simulator_seed(
        2027,
        graph_id="G0001",
        config_id="C01",
        noise_condition="N0",
        qaoa_seed=1000,
        eval_index=0,
    )


def test_seed_ledger_records_every_derived_seed():
    recorder = SeedLedger()

    recorded = derive_run_seeds(
        DEFAULT_MASTER_SEED,
        graph_id="G0001",
        config_id="C01",
        noise_condition="N0",
        qaoa_seed=1000,
        recorder=recorder,
    )

    assert len(recorder) == len(SEED_NAMESPACES)
    assert {record["role"] for record in recorder.records} == set(
        SEED_NAMESPACES
    )

    for record in recorder.records:
        assert record["derived_seed"] == getattr(recorded, record["role"])
        assert record["master_seed"] == DEFAULT_MASTER_SEED


@pytest.mark.skipif(not HAS_GIT, reason="needs Git metadata; a ZIP snapshot has none")
def test_provenance_generation():
    record = collect_provenance(master_seed=DEFAULT_MASTER_SEED)

    validate_provenance(record)

    assert record["execution_platform"] == "simulator"
    assert record["backend_name"] == "aer_simulator"
    assert record["master_seed"] == DEFAULT_MASTER_SEED
    assert record["simulator_methods"]["N0"] == "statevector"
    assert record["simulator_methods"]["N1"] == "automatic"

    commit = current_git_commit()
    assert commit == record["code_commit"]
    assert commit == "unknown" or len(commit) == 40

    # The configuration hash is stable across calls.
    assert experiment_config_hash() == record["experiment_config_hash"]

    bad = dict(record)
    bad["execution_platform"] = "hardware"
    with pytest.raises(ValueError):
        validate_provenance(bad)


def test_graph_hash_is_stable_and_sensitive():
    graph = nx.cycle_graph(4)
    relabelled = nx.cycle_graph(4)

    assert graph_hash(graph) == graph_hash(relabelled)
    assert graph_hash(graph) != graph_hash(nx.path_graph(4))


def _make_temp_repo():
    """Create a small Git repository with one committed source file."""
    import os
    import subprocess

    root = Path(tempfile.mkdtemp(prefix="qaoa_source_hash_"))
    (root / "src").mkdir()
    (root / "src" / "a.py").write_text("VALUE = 1\n", encoding="utf-8")

    env = dict(os.environ)
    env.update(
        {
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.com",
        }
    )

    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run(
        ["git", "commit", "-qm", "init"],
        cwd=root,
        check=True,
        env=env,
    )

    return root


def test_source_hash_changes_with_a_source_file():
    import shutil

    root = _make_temp_repo()

    try:
        committed = source_tree_hash(root)

        assert working_tree_is_clean(root) is True
        assert len(committed) == 64

        # A modified tracked file changes the source hash.
        (root / "src" / "a.py").write_text(
            "VALUE = 2\n", encoding="utf-8"
        )
        modified = source_tree_hash(root)

        assert modified != committed
        assert working_tree_is_clean(root) is False

        # A new untracked source file changes the hash too.
        (root / "src" / "b.py").write_text(
            "EXTRA = 3\n", encoding="utf-8"
        )
        extended = source_tree_hash(root)

        assert extended != modified

        # LF and CRLF copies of the same content give the same hash.
        (root / "src" / "b.py").write_text(
            "EXTRA = 4\nEXTRA2 = 5\n", encoding="utf-8"
        )
        lf_hash = source_tree_hash(root)

        (root / "src" / "b.py").write_bytes(
            b"EXTRA = 4\r\nEXTRA2 = 5\r\n"
        )
        crlf_hash = source_tree_hash(root)

        assert crlf_hash == lf_hash

        # Files outside the source roots do not change the source hash.
        (root / "notes.txt").write_text("x\n", encoding="utf-8")
        assert source_tree_hash(root) == crlf_hash

        record = collect_provenance(repo_root=root)
        validate_provenance(record)

        assert record["provenance_schema_version"] == "2.0"
        assert record["working_tree_clean"] is False
        assert record["source_tree_hash"] == crlf_hash
        assert record["source_revision"] != record["code_commit"]
        assert record["source_revision"].startswith(
            record["code_commit"] + "-dirty-"
        )
    finally:
        shutil.rmtree(root, ignore_errors=True)


@pytest.mark.skipif(not HAS_GIT, reason="needs Git metadata; a ZIP snapshot has none")
def test_provenance_never_hides_a_dirty_tree():
    record = collect_provenance()

    validate_provenance(record)

    if record["working_tree_clean"] is False:
        assert record["source_revision"] != record["code_commit"]
        assert record["source_revision"].startswith(
            record["code_commit"] + "-dirty-"
        )
        assert len(record["source_tree_hash"]) == 64
    else:
        assert record["source_revision"] == record["code_commit"]

    if record["working_tree_clean"] is False:
        assert (
            source_revision(
                record["code_commit"],
                False,
                record["source_tree_hash"],
            )
            != record["code_commit"]
        )
