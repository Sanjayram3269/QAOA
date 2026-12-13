"""Tests for the complete-case graph policy for primary paired comparisons."""


from src.validation import (
    complete_case_graphs,
    confirmatory_if_enough,
    excluded_graphs,
)


def test_complete_case_uses_same_graph_set() -> None:
    graphs = ["G1", "G2", "G3", "G4"]
    completeness = {"G1": True, "G2": False, "G3": True, "G4": True}
    complete = complete_case_graphs(graphs, completeness)
    assert complete == ["G1", "G3", "G4"]
    # same set reused for all four comparisons (identity of set)
    assert set(complete) == {"G1", "G3", "G4"}


def test_excluded_graphs_recorded_with_reasons() -> None:
    graphs = ["G1", "G2", "G3"]
    completeness = {"G1": True, "G2": False, "G3": True}
    reasons = {"G2": "missing N2 cell for C03"}
    excluded = excluded_graphs(graphs, completeness, reasons)
    assert excluded == [("G2", "missing N2 cell for C03")]


def test_no_imputation_or_replacement() -> None:
    graphs = ["G1", "G2"]
    completeness = {"G1": True, "G2": False}
    complete = complete_case_graphs(graphs, completeness)
    # incomplete graph not replaced by another
    assert "G2" not in complete
    assert len(complete) == 1


def test_confirmatory_threshold() -> None:
    assert confirmatory_if_enough(24) is True
    assert confirmatory_if_enough(23) is False
    assert confirmatory_if_enough(30) is True