"""Context-sensitive tests for the M2 family-and-size rule."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.revision_ml import fixed_choices, rule_choices


def _make_graphs():
    # 3 training graphs in two distinct (family, size) groups.
    configs = ["C01", "C02"]
    shots = {"C01": 256, "C02": 512}
    rows = []
    # Group A: erdos_renyi / 10 nodes -> best C01
    for gi in range(3):
        gid = f"ER10_{gi}"
        for cfg in configs:
            for noise in ["N0", "N1", "N2"]:
                q = 0.9 if cfg == "C01" else 0.5
                rows.append({
                    "graph_id": gid, "graph_family": "erdos_renyi",
                    "num_nodes": 10, "num_edges": 17, "shots": shots[cfg],
                    "config_id": cfg, "noise_condition": noise,
                    "mean_expected_approximation_ratio": q,
                })
    # Group B: random_regular / 12 nodes -> best C02
    for gi in range(3):
        gid = f"RR12_{gi}"
        for cfg in configs:
            for noise in ["N0", "N1", "N2"]:
                q = 0.5 if cfg == "C01" else 0.95
                rows.append({
                    "graph_id": gid, "graph_family": "random_regular",
                    "num_nodes": 12, "num_edges": 24, "shots": shots[cfg],
                    "config_id": cfg, "noise_condition": noise,
                    "mean_expected_approximation_ratio": q,
                })
    return pd.DataFrame(rows)


def test_rule_choices_context_sensitive():
    train = _make_graphs()
    # Prospective test graphs, one per group.
    test = pd.DataFrame([
        {"graph_id": "P_ER", "graph_family": "erdos_renyi", "num_nodes": 10,
         "num_edges": 17, "shots": 256, "config_id": "C01", "noise_condition": "N0",
         "mean_expected_approximation_ratio": 0.0},
        {"graph_id": "P_ER", "graph_family": "erdos_renyi", "num_nodes": 10,
         "num_edges": 17, "shots": 512, "config_id": "C02", "noise_condition": "N0",
         "mean_expected_approximation_ratio": 0.0},
        {"graph_id": "P_RR", "graph_family": "random_regular", "num_nodes": 12,
         "num_edges": 24, "shots": 256, "config_id": "C01", "noise_condition": "N0",
         "mean_expected_approximation_ratio": 0.0},
        {"graph_id": "P_RR", "graph_family": "random_regular", "num_nodes": 12,
         "num_edges": 24, "shots": 512, "config_id": "C02", "noise_condition": "N0",
         "mean_expected_approximation_ratio": 0.0},
    ])
    # repeat for N1,N2 and B512 budget coverage: add N1,N2 rows
    extra = []
    for gid, fam, nodes, edges in [("P_ER", "erdos_renyi", 10, 17), ("P_RR", "random_regular", 12, 24)]:
        for noise in ["N1", "N2"]:
            for cfg, sh in [("C01", 256), ("C02", 512)]:
                extra.append({"graph_id": gid, "graph_family": fam, "num_nodes": nodes,
                             "num_edges": edges, "shots": sh, "config_id": cfg,
                             "noise_condition": noise, "mean_expected_approximation_ratio": 0.0})
    test = pd.concat([test, pd.DataFrame(extra)], ignore_index=True)

    choices = rule_choices(train, test, min_graphs=1)
    # P_ER -> C01 ; P_RR -> C02 for N0 B256 (budget filter: C01 feasible)
    # choices has no budget column? It does (KEY+selected). KEY = graph_id,noise_condition,budget. yes.
    er = choices[(choices["graph_id"] == "P_ER") & (choices["noise_condition"] == "N0") & (choices["budget"] == "B256")]
    rr = choices[(choices["graph_id"] == "P_RR") & (choices["noise_condition"] == "N0") & (choices["budget"] == "B512")]
    assert er.iloc[0]["selected_config_id"] == "C01"
    assert rr.iloc[0]["selected_config_id"] == "C02"
    # Different families -> different choices
    assert er.iloc[0]["selected_config_id"] != rr.iloc[0]["selected_config_id"]


def test_rule_fallback_to_fixed():
    train = _make_graphs()
    # Prospective graph with unseen family/size -> should fall back to M1.
    test = pd.DataFrame([{
        "graph_id": "P_NEW", "graph_family": "barabasi_albert", "num_nodes": 99,
        "num_edges": 10, "shots": 256, "config_id": "C01", "noise_condition": "N0",
        "mean_expected_approximation_ratio": 0.0,
    }, {
        "graph_id": "P_NEW", "graph_family": "barabasi_albert", "num_nodes": 99,
        "num_edges": 10, "shots": 512, "config_id": "C02", "noise_condition": "N0",
        "mean_expected_approximation_ratio": 0.0,
    }])
    # add N1,N2
    extra = []
    for noise in ["N1", "N2"]:
        for cfg, sh in [("C01", 256), ("C02", 512)]:
            extra.append({"graph_id": "P_NEW", "graph_family": "barabasi_albert",
                         "num_nodes": 99, "num_edges": 10, "shots": sh,
                         "config_id": cfg, "noise_condition": noise,
                         "mean_expected_approximation_ratio": 0.0})
    test = pd.concat([test, pd.DataFrame(extra)], ignore_index=True)

    choices = rule_choices(train, test, min_graphs=1)
    fixed = fixed_choices(train, test)
    # For unseen cell, rule should equal fixed.
    merged = choices.merge(fixed, on=["graph_id", "noise_condition", "budget"], suffixes=("_rule", "_fixed"))
    assert (merged["selected_config_id_rule"] == merged["selected_config_id_fixed"]).all()


def test_rule_deterministic():
    train = _make_graphs()
    test = pd.DataFrame([{
        "graph_id": "P_ER", "graph_family": "erdos_renyi", "num_nodes": 10,
        "num_edges": 17, "shots": 256, "config_id": "C01", "noise_condition": "N0",
        "mean_expected_approximation_ratio": 0.0,
    }, {
        "graph_id": "P_ER", "graph_family": "erdos_renyi", "num_nodes": 10,
        "num_edges": 17, "shots": 512, "config_id": "C02", "noise_condition": "N0",
        "mean_expected_approximation_ratio": 0.0,
    }])
    extra = []
    for noise in ["N1", "N2"]:
        for cfg, sh in [("C01", 256), ("C02", 512)]:
            extra.append({"graph_id": "P_ER", "graph_family": "erdos_renyi",
                         "num_nodes": 10, "num_edges": 17, "shots": sh,
                         "config_id": cfg, "noise_condition": noise,
                         "mean_expected_approximation_ratio": 0.0})
    test = pd.concat([test, pd.DataFrame(extra)], ignore_index=True)
    c1 = rule_choices(train, test, min_graphs=1)
    c2 = rule_choices(train, test, min_graphs=1)
    pd.testing.assert_frame_equal(c1.sort_values(list(c1.columns)).reset_index(drop=True),
                                 c2.sort_values(list(c2.columns)).reset_index(drop=True))
