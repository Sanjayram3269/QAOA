from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.ml_selector import GRAPH_FEATURES, TARGET
from src.revision_ranker import PairwiseLogisticRanker


def miniature(graphs: int = 8) -> pd.DataFrame:
    rows = []
    for g in range(graphs):
        for noise in ("N0", "N1", "N2"):
            for config in range(1, 13):
                row = {"graph_id": f"G{g:02}", "graph_family": "erdos_renyi",
                       "num_nodes": 10, "noise_condition": noise,
                       "config_id": f"C{config:02}", "shots": 256 if config <= 6 else 512,
                       TARGET: (config if g % 2 else 13 - config) / 20 + g / 1000}
                row.update({feature: float(g + 1) for feature in GRAPH_FEATURES if feature not in row})
                rows.append(row)
    return pd.DataFrame(rows)


def test_ranker_has_pair_counts_and_feasible_choices():
    data = miniature()
    train, test = data[data.graph_id < "G06"], data[data.graph_id >= "G06"]
    ranker = PairwiseLogisticRanker().fit(train)
    report = ranker.fit_report_
    assert report.training_graphs == 6
    assert report.training_contexts == 18
    assert report.unordered_pairs == 18 * 66
    assert report.augmented_rows == 18 * 66 * 2
    assert report.converged
    choices = ranker.choose(test)
    assert len(choices) == 2 * 3 * 2
    shots = choices.merge(test[["graph_id", "noise_condition", "config_id", "shots"]].rename(
        columns={"config_id": "selected_config_id"}), on=["graph_id", "noise_condition", "selected_config_id"])
    assert shots.loc[shots.budget == "B256", "shots"].eq(256).all()


def test_test_graph_outcomes_are_not_used_to_choose():
    data = miniature()
    train, test = data[data.graph_id < "G06"], data[data.graph_id >= "G06"]
    ranker = PairwiseLogisticRanker().fit(train)
    changed = test.copy()
    changed[TARGET] = 1 - changed[TARGET]
    assert ranker.choose(test).equals(ranker.choose(changed))


def test_reverse_pair_augmented_and_unknown_family_is_frozen():
    data = miniature()
    ranker = PairwiseLogisticRanker().fit(data[data.graph_id < "G06"])
    candidate = data[data.graph_id == "G06"].copy()
    unknown = candidate.copy()
    unknown["graph_family"] = "new_family"
    assert np.isfinite(ranker.utilities(unknown)).all()
    encoded = ranker._encode(candidate.iloc[:2])
    forward = ranker.model_.decision_function(encoded[0] - encoded[1])[0]
    backward = ranker.model_.decision_function(encoded[1] - encoded[0])[0]
    assert forward == pytest.approx(-backward)
    with pytest.raises(ValueError, match="C=1"):
        PairwiseLogisticRanker(C=0.1)


def test_incomplete_training_context_is_rejected():
    data = miniature().iloc[1:]
    with pytest.raises(ValueError, match="Incomplete"):
        PairwiseLogisticRanker().fit(data)
