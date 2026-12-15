"""Tests for the Phase 3C.7 prospective execution writer."""

from __future__ import annotations

import atexit
import json
import shutil
import sys
import tempfile
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests.synthetic_helpers import write_synthetic_manifests

_SYNTH_TMP = Path(tempfile.mkdtemp(prefix="nqcomp_test_writer_"))
atexit.register(shutil.rmtree, _SYNTH_TMP, True)
MANIFEST, SEED_MANIFEST, SYN_GM = write_synthetic_manifests(_SYNTH_TMP, count=2)


@pytest.fixture(autouse=True)
def _allow_synthetic_graph_ids(monkeypatch):
    import src.prospective_writer as W

    original = W.validate_graphs
    allowed = list(SYN_GM["graph_id"].astype(str))

    def _validate(frame, graph_ids=None):
        return original(frame, graph_ids=allowed if graph_ids is None else graph_ids)

    monkeypatch.setattr(W, "validate_graphs", _validate)

from src.prospective_writer import (
    COST_SKELETON_COLUMNS,
    EXECUTION_RECORD_COLUMNS,
    NOISE_CONDITIONS,
    SEEDS,
    ProspectiveWriterError,
    attempt_id_for,
    build_cost_skeleton,
    build_execution_records,
    detect_duplicate_runs,
    ensure_output_isolation,
    parent_run_id_for,
    run_id_for,
    validate_execution_records,
    validate_noise_lineage,
    validate_retry_consistency,
    validate_seeds,
    write_execution_records,
    write_prospective_execution,
)


@pytest.fixture
def small_manifest(tmp_path):
    full = pd.read_csv(MANIFEST).head(2)
    p = tmp_path / "gm.csv"
    full.to_csv(p, index=False, lineterminator="\n")
    return p


def test_run_id_deterministic_and_unique():
    r1 = run_id_for(graph_id="G0101", config_id="C01", noise_condition="N0",
                    qaoa_seed=1000, attempt_order=1)
    r2 = run_id_for(graph_id="G0101", config_id="C01", noise_condition="N0",
                    qaoa_seed=1000, attempt_order=1)
    assert r1 == r2
    r3 = run_id_for(graph_id="G0101", config_id="C01", noise_condition="N0",
                    qaoa_seed=1000, attempt_order=2)
    assert r1 != r3


def test_parent_run_id_n0_empty_and_noisy_points_to_n0():
    assert parent_run_id_for(graph_id="G0101", config_id="C02", noise_condition="N0",
                            qaoa_seed=1001, attempt_order=1) == ""
    p = parent_run_id_for(graph_id="G0101", config_id="C02", noise_condition="N1",
                          qaoa_seed=1001, attempt_order=1)
    n0 = run_id_for(graph_id="G0101", config_id="C02", noise_condition="N0",
                    qaoa_seed=1001, attempt_order=1)
    assert p == n0


def test_build_records_shape_and_columns(small_manifest):
    recs = build_execution_records(
        graph_manifest_path=small_manifest,
        seed_manifest_path=SEED_MANIFEST,
        configs=("C01", "C02"),
        attempt_orders=(1,),
    )
    assert len(recs) == 2 * 2 * 3 * 3 * 1
    assert list(recs.columns) == list(EXECUTION_RECORD_COLUMNS)
    assert set(recs["qaoa_seed"]) == set(SEEDS)
    assert set(recs["noise_condition"]) == set(NOISE_CONDITIONS)
    forbidden = {"expected_cut", "quality", "expected_approximation_ratio"}
    assert forbidden.isdisjoint(set(recs.columns))


def test_build_records_retry_slot(small_manifest):
    recs = build_execution_records(
        graph_manifest_path=small_manifest,
        configs=("C01",),
        attempt_orders=(1, 2),
    )
    assert set(recs["attempt_order"]) == {1, 2}
    validate_retry_consistency(recs)


def test_validate_seeds_rejects_bad_seed(small_manifest):
    recs = build_execution_records(graph_manifest_path=small_manifest, configs=("C01",))
    recs2 = recs.copy()
    recs2.loc[0, "qaoa_seed"] = 9999
    with pytest.raises(ProspectiveWriterError, match="Seed outside"):
        validate_seeds(recs2)


def test_detect_duplicate_runs():
    df = pd.DataFrame({"run_id": ["a", "a"]})
    with pytest.raises(ProspectiveWriterError, match="Duplicate run"):
        detect_duplicate_runs(df)


def test_noise_lineage_wrong_parent():
    import pandas as pd
    small = pd.read_csv(MANIFEST).head(1)
    p = Path("/tmp/gm.csv")
    small.to_csv(p, index=False, lineterminator="\n")
    recs = build_execution_records(graph_manifest_path=p, configs=("C01",))
    bad = recs.copy()
    mask = bad["noise_condition"] == "N1"
    n2_run = bad.loc[bad["noise_condition"] == "N2", "run_id"].iloc[0]
    bad.loc[mask, "parent_run_id"] = n2_run
    with pytest.raises(ProspectiveWriterError, match="not an N0 run|association mismatch"):
        validate_noise_lineage(bad)


def test_noise_lineage_missing_parent():
    import pandas as pd
    small = pd.read_csv(MANIFEST).head(1)
    p = Path("/tmp/gm2.csv")
    small.to_csv(p, index=False, lineterminator="\n")
    recs = build_execution_records(graph_manifest_path=p, configs=("C01",))
    bad = recs.copy()
    bad.loc[bad["noise_condition"] == "N1", "parent_run_id"] = ""
    with pytest.raises(ProspectiveWriterError, match="missing parent_run_id"):
        validate_noise_lineage(bad)


def test_retry_consistency_non_contiguous():
    import pandas as pd
    small = pd.read_csv(MANIFEST).head(1)
    p = Path("/tmp/gm3.csv")
    small.to_csv(p, index=False, lineterminator="\n")
    recs = build_execution_records(graph_manifest_path=p, configs=("C01",),
                                   attempt_orders=(1, 2))
    bad = recs.copy()
    idx = bad[(bad["config_id"] == "C01") &
              (bad["noise_condition"] == "N0") &
              (bad["qaoa_seed"] == 1000) &
              (bad["attempt_order"] == 2)].index
    bad.loc[idx, "attempt_order"] = 3
    with pytest.raises(ProspectiveWriterError, match="Non-contiguous|exceeds"):
        validate_retry_consistency(bad)


def test_retry_consistency_too_many():
    import pandas as pd
    small = pd.read_csv(MANIFEST).head(1)
    p = Path("/tmp/gm4.csv")
    small.to_csv(p, index=False, lineterminator="\n")
    recs = build_execution_records(graph_manifest_path=p, configs=("C01",),
                                   attempt_orders=(1, 2))
    extra = recs[recs["attempt_order"] == 2].copy()
    extra["attempt_order"] = 3
    bad = pd.concat([recs, extra], ignore_index=True)
    with pytest.raises(ProspectiveWriterError, match="exceeds the one-retry"):
        validate_retry_consistency(bad)


def test_provenance_missing_rejected():
    import pandas as pd
    small = pd.read_csv(MANIFEST).head(1)
    p = Path("/tmp/gm5.csv")
    small.to_csv(p, index=False, lineterminator="\n")
    recs = build_execution_records(graph_manifest_path=p, configs=("C01",))
    bad = recs.copy()
    bad.loc[0, "code_commit"] = ""
    with pytest.raises(ProspectiveWriterError, match="Missing provenance"):
        validate_execution_records(bad)


def test_provenance_unknown_rejected():
    import pandas as pd
    small = pd.read_csv(MANIFEST).head(1)
    p = Path("/tmp/gm6.csv")
    small.to_csv(p, index=False, lineterminator="\n")
    recs = build_execution_records(graph_manifest_path=p, configs=("C01",))
    bad = recs.copy()
    bad.loc[0, "source_tree_hash"] = "unknown"
    with pytest.raises(ProspectiveWriterError, match="unknown"):
        validate_execution_records(bad)


def test_output_isolation_protected_path():
    with pytest.raises(ProspectiveWriterError):
        ensure_output_isolation("data/prospective")
    with pytest.raises(ProspectiveWriterError):
        ensure_output_isolation("data/ml/freeze/foo")


def test_write_refuses_overwrite(tmp_path):
    import pandas as pd
    small = pd.read_csv(MANIFEST).head(1)
    p = tmp_path / "gm.csv"
    small.to_csv(p, index=False, lineterminator="\n")
    recs = build_execution_records(graph_manifest_path=p, configs=("C01",))
    out = tmp_path / "out"
    write_execution_records(out, recs)
    with pytest.raises(ProspectiveWriterError, match="Refusing to overwrite"):
        write_execution_records(out, recs)


def test_write_force_overwrites(tmp_path):
    import pandas as pd
    small = pd.read_csv(MANIFEST).head(1)
    p = tmp_path / "gm.csv"
    small.to_csv(p, index=False, lineterminator="\n")
    recs = build_execution_records(graph_manifest_path=p, configs=("C01",))
    out = tmp_path / "out"
    write_execution_records(out, recs)
    write_execution_records(out, recs, force=True)


def test_full_validation_roundtrip(tmp_path):
    import pandas as pd
    small = pd.read_csv(MANIFEST).head(2)
    p = tmp_path / "gm.csv"
    small.to_csv(p, index=False, lineterminator="\n")
    recs = build_execution_records(graph_manifest_path=p, seed_manifest_path=SEED_MANIFEST,
                                  configs=("C01", "C02"), attempt_orders=(1, 2))
    validate_execution_records(recs)
    out = tmp_path / "out"
    paths = write_execution_records(out, recs, cost_skeleton=build_cost_skeleton(recs))
    assert paths["execution_records"].exists()
    read = pd.read_csv(paths["execution_records"])
    assert len(read) == len(recs)
    out2 = tmp_path / "out2"
    write_execution_records(out2, recs, force=True)
    assert (out / "execution_records.csv").read_bytes() == (out2 / "execution_records.csv").read_bytes()


def test_write_prospective_execution_high_level(tmp_path):
    import pandas as pd
    small = pd.read_csv(MANIFEST).head(1)
    p = tmp_path / "gm.csv"
    small.to_csv(p, index=False, lineterminator="\n")
    result = write_prospective_execution(
        tmp_path / "out",
        graph_manifest_path=p,
        seed_manifest_path=SEED_MANIFEST,
        configs=("C01",),
    )
    assert result.record_count == 1 * 1 * 3 * 3 * 1
    assert (result.output_dir / "execution_manifest.json").exists()
    manifest = json.loads((result.output_dir / "execution_manifest.json").read_text())
    assert manifest["record_count"] == result.record_count


def test_cost_skeleton_columns():
    import pandas as pd
    small = pd.read_csv(MANIFEST).head(1)
    p = Path("/tmp/gm_cost.csv")
    small.to_csv(p, index=False, lineterminator="\n")
    recs = build_execution_records(graph_manifest_path=p, configs=("C01",))
    cost = build_cost_skeleton(recs)
    assert list(cost.columns) == list(COST_SKELETON_COLUMNS)
    assert (cost["run_status"] == "planned").all()
    assert len(cost) == len(recs)


def test_attempt_id_format():
    rid = run_id_for(graph_id="G0101", config_id="C01", noise_condition="N0",
                    qaoa_seed=1000, attempt_order=1)
    assert attempt_id_for(rid) == "ATT-" + rid


def test_run_id_mismatch_rejected():
    import pandas as pd
    small = pd.read_csv(MANIFEST).head(1)
    p = Path("/tmp/gm_rm.csv")
    small.to_csv(p, index=False, lineterminator="\n")
    recs = build_execution_records(graph_manifest_path=p, configs=("C01",))
    bad = recs.copy()
    original_first = bad.loc[0, "run_id"]
    bad.loc[0, "run_id"] = "BOGUS-RUN-ID"
    # keep lineage valid: children that pointed at original now point at bogus
    bad.loc[bad["parent_run_id"] == original_first, "parent_run_id"] = "BOGUS-RUN-ID"
    with pytest.raises(ProspectiveWriterError, match="run_id does not match"):
        validate_execution_records(bad)


def test_parent_mismatch_rejected():
    import pandas as pd
    small = pd.read_csv(MANIFEST).head(1)
    p = Path("/tmp/gm_pm.csv")
    small.to_csv(p, index=False, lineterminator="\n")
    recs = build_execution_records(graph_manifest_path=p, configs=("C01",))
    bad = recs.copy()
    mask = bad["noise_condition"] == "N1"
    wrong_parent = run_id_for(graph_id=bad.loc[mask].iloc[0, bad.columns.get_loc("graph_id")],
                             config_id="C02",
                             noise_condition="N0",
                             qaoa_seed=int(bad.loc[mask, "qaoa_seed"].iloc[0]),
                             attempt_order=1)
    bad.loc[mask, "parent_run_id"] = wrong_parent
    with pytest.raises(ProspectiveWriterError):
        validate_execution_records(bad)


def test_graphs_supported_v2_population():
    import pandas as pd
    m = pd.read_csv(
        ROOT / "docs/revision/phase3c/graphs/prospective_graph_manifest_v2.csv"
    )
    ids = list(m["graph_id"].astype(str))
    assert ids[0] == "G0131"
    assert ids[-1] == "G0130"
    assert len(ids) == 30
    assert "G0101" not in ids
