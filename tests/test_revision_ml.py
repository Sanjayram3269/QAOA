from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.ml_selector import GRAPH_FEATURES, TARGET
from src.revision_ml import graph_folds, nearest_choices, rule_choices, score_choices, validate_population


def tiny_data(graphs=10):
    rows = []
    for g in range(graphs):
        for noise in ("N0", "N1", "N2"):
            for config in range(1, 13):
                row = {"graph_id": f"G{g:02}", "graph_family": "erdos_renyi",
                       "num_nodes": 10, "noise_condition": noise, "config_id": f"C{config:02}",
                       "shots": 256 if config <= 6 else 512,
                       TARGET: (config if g < 5 else 13 - config) / 20}
                row.update({feature: float(g) for feature in GRAPH_FEATURES if feature not in row})
                rows.append(row)
    return pd.DataFrame(rows)


def test_folds_keep_every_candidate_of_a_graph_together():
    data = tiny_data()
    assignments = []
    for repeat, fold, train, test in graph_folds(data, n_splits=5, repeats=2):
        assert not train & test
        assert len(data[data.graph_id.isin(test)]) == 36 * len(test)
        assignments.extend((repeat, graph) for graph in test)
    assert len(assignments) == 20
    assert len(set(assignments)) == 20


def test_baseline_predictions_do_not_depend_on_test_outcomes():
    data = tiny_data()
    train, test = data[data.graph_id < "G08"], data[data.graph_id >= "G08"]
    changed = test.copy()
    changed[TARGET] = 1 - changed[TARGET]
    for baseline in (rule_choices, nearest_choices):
        assert baseline(train, test).equals(baseline(train, changed))


def test_score_rejects_infeasible_choice():
    data = tiny_data(1)
    choices = pd.DataFrame([{"graph_id": "G00", "noise_condition": "N0", "budget": "B256", "selected_config_id": "C12"}])
    with pytest.raises(ValueError, match="infeasible"):
        score_choices(data, choices, "bad")


def test_population_rejects_missing_candidate():
    with pytest.raises(ValueError, match="36 candidate"):
        validate_population(tiny_data().iloc[1:])
