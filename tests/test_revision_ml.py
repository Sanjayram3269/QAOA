from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.ml_selector import GRAPH_FEATURES, TARGET
from scripts.revision_ml_evaluation import normalized_digest, validate_frozen_revision_input
from src.revision_ml import evaluate, graph_folds, nearest_choices, rule_choices, score_choices, validate_population


def tiny_data(graphs=10):
    rows = []
    for g in range(graphs):
        for noise in ("N0", "N1", "N2"):
            for config in range(1, 13):
                row = {"graph_id": f"G{g:02}", "graph_family": "erdos_renyi",
                       "num_nodes": 10, "noise_condition": noise, "config_id": f"C{config:02}",
                       "depth": (config - 1) // 4 + 1,
                       "optimizer": "COBYLA" if config % 4 < 2 else "SPSA",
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


def test_nearest_tie_is_resolved_by_training_graph_id():
    data = tiny_data(3)
    data.loc[data.graph_id == "G01", TARGET] = 1 - data.loc[data.graph_id == "G01", TARGET]
    for feature in GRAPH_FEATURES:
        if feature != "num_nodes":
            data[feature] = 0.0
    train, test = data[data.graph_id.isin(["G00", "G01"])], data[data.graph_id == "G02"]
    choices = nearest_choices(train, test, k=1)
    assert choices.loc[(choices.noise_condition == "N0") & (choices.budget == "B256"),
                       "selected_config_id"].iloc[0] == "C06"


def test_score_rejects_infeasible_choice():
    data = tiny_data(1)
    choices = pd.DataFrame([{"graph_id": "G00", "noise_condition": "N0", "budget": "B256", "selected_config_id": "C12"}])
    with pytest.raises(ValueError, match="infeasible"):
        score_choices(data, choices, "bad")


def test_population_rejects_missing_candidate():
    with pytest.raises(ValueError, match="36 candidate"):
        validate_population(tiny_data().iloc[1:])


def test_frozen_population_rejects_89_graph_input():
    with pytest.raises(ValueError, match="100-graph"):
        validate_frozen_revision_input(tiny_data())


def test_normalized_hash_ignores_line_endings(tmp_path):
    lf, crlf = tmp_path / "lf.csv", tmp_path / "crlf.csv"
    lf.write_bytes(b"a,b\n1,2\n")
    crlf.write_bytes(b"a,b\r\n1,2\r\n")
    assert normalized_digest(lf) == normalized_digest(crlf)


def test_ranker_joins_existing_grouped_folds_and_records_seeds():
    cases, folds, summary, assignments, provenance = evaluate(
        tiny_data(), n_splits=2, repeats=1, trees=10, include_ranker=True
    )
    assert set(summary.method) == {"fixed", "rule", "nearest", "extra_trees", "pairwise_logistic"}
    assert len(cases) == 10 * 3 * 2 * 5
    assert len(folds) == 2 * 5
    assert assignments.groupby("graph_id").size().eq(1).all()
    assert provenance.model_seed.tolist() == [2027, 2028]
    assert provenance.ranker_converged.all()
    assert cases.regret.ge(-1e-12).all()


def test_negative_regret_is_rejected(monkeypatch):
    import src.revision_ml as module

    data = tiny_data(1)
    choices = pd.DataFrame([{"graph_id": "G00", "noise_condition": "N0",
                             "budget": "B512", "selected_config_id": "C12"}])
    def wrong_oracle(feasible, score_column):
        part = feasible[(feasible.graph_id == "G00") &
                        (feasible.noise_condition == "N0") &
                        (feasible.budget == "B512") &
                        (feasible.config_id == "C01")]
        return part[module.KEY + ["config_id"]].rename(columns={"config_id": "selected_config_id"})
    monkeypatch.setattr(module, "_best", wrong_oracle)
    with pytest.raises(ValueError, match="exceeds feasible oracle"):
        score_choices(data, choices, "bad_oracle")
