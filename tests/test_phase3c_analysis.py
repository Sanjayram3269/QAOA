"""Synthetic tests for the Phase 3C prospective analysis pipeline."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from scripts.analyze_phase3c import (
    holm,
    primary_analysis,
    signflip_pvalues,
)


def _complete_frame():
    graphs = [f"G{i:04d}" for i in range(1, 5)]
    rows = []
    for g in graphs:
        for method in ["M1_fixed", "M2_rule", "M3_nearest", "M4_extra_trees", "M5_pairwise_logistic"]:
            # M2 +0.05, M3 +0.02, M4 +0.10, M5 +0.01 over baseline 0.5
            base = 0.5
            delta = {"M1_fixed": 0.0, "M2_rule": 0.05, "M3_nearest": 0.02,
                     "M4_extra_trees": 0.10, "M5_pairwise_logistic": 0.01}[method]
            rows.append({"graph_id": g, "method": method,
                         "selected_quality": base + delta})
    return pd.DataFrame(rows).pivot(index="graph_id", columns="method",
                                   values="selected_quality")


def test_primary_analysis_known_differences():
    complete = _complete_frame()
    out = primary_analysis(complete)
    assert set(out["method"]) == {"M2_rule", "M3_nearest", "M4_extra_trees", "M5_pairwise_logistic"}
    diff_map = dict(zip(out["method"], out["mean_paired_difference"]))
    assert abs(diff_map["M2_rule"] - 0.05) < 1e-12
    assert abs(diff_map["M4_extra_trees"] - 0.10) < 1e-12
    # CI contains the true difference
    for _, r in out.iterrows():
        assert r["ci95_low"] <= r["mean_paired_difference"] <= r["ci95_high"]
    assert (out["n_graphs"] == 4).all()
    assert (out["complete_case_threshold_met"] == False).all()  # 4 < 24


def test_signflip_deterministic():
    diffs = np.array([0.1, 0.2, 0.15, 0.05])
    p1 = signflip_pvalues(diffs, 1000, 123)
    p2 = signflip_pvalues(diffs, 1000, 123)
    assert p1 == p2
    assert 0.0 < p1 <= 1.0


def test_holm_monotonic():
    pvals = [0.01, 0.04, 0.03, 0.20]
    adj = holm(pvals)
    # adjusted >= raw
    for raw, a in zip(pvals, adj):
        assert a >= raw - 1e-12
    assert max(adj) <= 1.0


def test_holm_ordering():
    adj = holm([0.5, 0.5, 0.5, 0.5])
    assert all(abs(a - 1.0) < 1e-12 for a in adj)
