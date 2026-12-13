"""Exploratory, graph-grouped evaluation for the major-revision ML work."""

from __future__ import annotations

import hashlib
from time import perf_counter

import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from sklearn.metrics import mean_squared_error
from sklearn.model_selection import RepeatedStratifiedKFold, train_test_split
from sklearn.preprocessing import StandardScaler

from .ml_selector import BUDGETS, FEATURE_SETS, GRAPH_FEATURES, TARGET, make_model

KEY = ["graph_id", "noise_condition", "budget"]
GRAPH_CONTEXT = ["graph_family", "num_nodes"]


def validate_population(data: pd.DataFrame) -> None:
    required = {"graph_id", "config_id", "noise_condition", "shots", "graph_family", "num_nodes", TARGET, *GRAPH_FEATURES}
    missing = required - set(data)
    if missing:
        raise ValueError(f"Missing revision columns: {sorted(missing)}")
    if data[list(required)].isna().any().any():
        raise ValueError("Missing candidate outcomes or pre-execution features")
    if data.duplicated(["graph_id", "noise_condition", "config_id"]).any():
        raise ValueError("Duplicate graph/noise/config candidate")
    if data.groupby("graph_id").size().ne(36).any():
        raise ValueError("Every graph must have 36 candidate rows")
    if data.groupby(["graph_id", "noise_condition"])["config_id"].nunique().ne(12).any():
        raise ValueError("Every graph/noise context must have 12 configurations")
    if data.groupby("graph_id")[GRAPH_CONTEXT].nunique().gt(1).any().any():
        raise ValueError("Inconsistent graph metadata")
    if not set(data["noise_condition"]) == {"N0", "N1", "N2"}:
        raise ValueError("Expected N0, N1 and N2")
    if not set(data["shots"]) == {256, 512}:
        raise ValueError("Unexpected shot feasibility values")


def graph_folds(data: pd.DataFrame, n_splits: int = 5, repeats: int = 3, seed: int = 2027):
    """Stratify graph IDs by family and size; each repeat tests every graph once."""
    graphs = data[["graph_id", *GRAPH_CONTEXT]].drop_duplicates().sort_values("graph_id")
    strata = graphs["graph_family"].astype(str) + ":" + graphs["num_nodes"].astype(str)
    if strata.value_counts().min() < n_splits:
        raise ValueError("Too few graphs per family/size stratum for grouped folds")
    cv = RepeatedStratifiedKFold(n_splits=n_splits, n_repeats=repeats, random_state=seed)
    ids = graphs["graph_id"].to_numpy()
    for fold_index, (train_idx, test_idx) in enumerate(cv.split(ids, strata)):
        train_ids, test_ids = set(ids[train_idx]), set(ids[test_idx])
        if train_ids & test_ids:
            raise AssertionError("Graph leakage")
        yield fold_index // n_splits, fold_index % n_splits, train_ids, test_ids


def _best(feasible: pd.DataFrame, score_column: str) -> pd.DataFrame:
    return feasible.sort_values(
        KEY + [score_column, "config_id"],
        ascending=[True, True, True, False, True],
        kind="mergesort",
    ).drop_duplicates(KEY)[KEY + ["config_id"]].rename(columns={"config_id": "selected_config_id"})


def _candidate_table(data: pd.DataFrame) -> pd.DataFrame:
    parts = []
    for budget, limit in BUDGETS.items():
        part = data.loc[data["shots"] <= limit, ["graph_id", "noise_condition", "config_id", "shots", TARGET, *GRAPH_CONTEXT]].copy()
        part["budget"] = budget
        parts.append(part)
    return pd.concat(parts, ignore_index=True)


def _predictions_to_choices(candidates: pd.DataFrame, scores: pd.DataFrame) -> pd.DataFrame:
    scored = candidates.merge(scores, on=["graph_id", "noise_condition", "config_id"], validate="many_to_one")
    return _best(scored, "predicted_quality")


def fixed_choices(train: pd.DataFrame, test: pd.DataFrame) -> pd.DataFrame:
    table = _candidate_table(train)
    scores = table.groupby(["noise_condition", "budget", "config_id"], as_index=False)[TARGET].mean()
    chosen = scores.sort_values(
        ["noise_condition", "budget", TARGET, "config_id"],
        ascending=[True, True, False, True], kind="mergesort",
    ).drop_duplicates(["noise_condition", "budget"])
    contexts = _candidate_table(test)[KEY].drop_duplicates()
    return contexts.merge(
        chosen[["noise_condition", "budget", "config_id"]].rename(columns={"config_id": "selected_config_id"}),
        on=["noise_condition", "budget"], validate="many_to_one",
    )


def rule_choices(train: pd.DataFrame, test: pd.DataFrame, min_graphs: int = 3) -> pd.DataFrame:
    """Train-only family/size lookup rule, falling back to train-only fixed."""
    train_table = _candidate_table(train)
    cells = train_table.groupby(GRAPH_CONTEXT + ["noise_condition", "budget", "config_id"], as_index=False).agg(
        train_quality=(TARGET, "mean"), train_graphs=("graph_id", "nunique")
    )
    cells = cells[cells["train_graphs"] >= min_graphs]
    cells = cells.sort_values(
        GRAPH_CONTEXT + ["noise_condition", "budget", "train_quality", "config_id"],
        ascending=[True, True, True, True, False, True], kind="mergesort",
    ).drop_duplicates(GRAPH_CONTEXT + ["noise_condition", "budget"])
    contexts = _candidate_table(test)[KEY + GRAPH_CONTEXT].drop_duplicates()
    choices = contexts.merge(
        cells[GRAPH_CONTEXT + ["noise_condition", "budget", "config_id"]].rename(columns={"config_id": "selected_config_id"}),
        on=GRAPH_CONTEXT + ["noise_condition", "budget"], how="left", validate="many_to_one",
    )
    fallback = fixed_choices(train, test).rename(columns={"selected_config_id": "fallback_config_id"})
    choices = choices.merge(fallback, on=KEY, validate="one_to_one")
    choices["selected_config_id"] = choices["selected_config_id"].fillna(choices["fallback_config_id"])
    return choices[KEY + ["selected_config_id"]]


def nearest_choices(train: pd.DataFrame, test: pd.DataFrame, k: int = 5) -> pd.DataFrame:
    """Scale on training graphs; resolve equal distances by graph ID."""
    train_graphs = train[["graph_id", *GRAPH_FEATURES]].drop_duplicates("graph_id").sort_values("graph_id")
    test_graphs = test[["graph_id", *GRAPH_FEATURES]].drop_duplicates("graph_id").sort_values("graph_id")
    scaler = StandardScaler().fit(train_graphs[GRAPH_FEATURES])
    distances = cdist(
        scaler.transform(test_graphs[GRAPH_FEATURES]),
        scaler.transform(train_graphs[GRAPH_FEATURES]),
        metric="euclidean",
    )
    # NearestNeighbors may return arbitrary graph IDs for exact/near-exact
    # distance ties. The rounded-distance rule is fixed before outcome lookup.
    ids = train_graphs["graph_id"].to_numpy(dtype=str)
    indices = np.asarray([
        np.lexsort((ids, np.round(row, 12)))[:min(k, len(ids))]
        for row in distances
    ])
    lookup = pd.DataFrame({
        "graph_id": np.repeat(test_graphs["graph_id"].to_numpy(), indices.shape[1]),
        "neighbor_graph_id": train_graphs["graph_id"].to_numpy()[indices.ravel()],
    })
    train_quality = train[["graph_id", "noise_condition", "config_id", TARGET]].rename(
        columns={"graph_id": "neighbor_graph_id"}
    )
    predicted = lookup.merge(train_quality, on="neighbor_graph_id", validate="many_to_many")
    predicted = predicted.groupby(["graph_id", "noise_condition", "config_id"], as_index=False)[TARGET].mean().rename(
        columns={TARGET: "predicted_quality"}
    )
    return _predictions_to_choices(_candidate_table(test), predicted)


def ml_choices(train: pd.DataFrame, test: pd.DataFrame, seed: int = 2027, trees: int = 500) -> pd.DataFrame:
    """Predeclared ExtraTrees model; no outer-fold outcomes used in tuning."""
    features = FEATURE_SETS["full"].columns
    model = make_model("extra_trees", FEATURE_SETS["full"], seed)
    model.named_steps["model"].set_params(n_estimators=trees)
    model.fit(train[features], train[TARGET])
    predicted = test[["graph_id", "noise_condition", "config_id"]].copy()
    predicted["predicted_quality"] = model.predict(test[features])
    return _predictions_to_choices(_candidate_table(test), predicted)


def score_choices(test: pd.DataFrame, choices: pd.DataFrame, method: str) -> pd.DataFrame:
    feasible = _candidate_table(test)
    selected = choices.merge(
        feasible[KEY + ["config_id", TARGET]].rename(columns={"config_id": "selected_config_id", TARGET: "quality"}),
        on=KEY + ["selected_config_id"], validate="one_to_one",
    )
    if len(selected) != len(choices):
        raise ValueError(f"{method} selected an infeasible or unknown configuration")
    oracle = _best(feasible.rename(columns={TARGET: "predicted_quality"}), "predicted_quality")
    oracle = oracle.merge(feasible[KEY + ["config_id", TARGET]].rename(
        columns={"config_id": "selected_config_id", TARGET: "oracle_quality"}),
        on=KEY + ["selected_config_id"], validate="one_to_one",
    )[KEY + ["oracle_quality"]]
    selected = selected.merge(oracle, on=KEY, validate="one_to_one")
    selected["method"] = method
    selected["regret"] = selected["oracle_quality"] - selected["quality"]
    if (selected["regret"] < -1e-12).any():
        raise ValueError(f"{method} selected quality exceeds feasible oracle")
    return selected


def _graph_ids_sha256(ids: set[str]) -> str:
    return hashlib.sha256(("\n".join(sorted(ids)) + "\n").encode("utf-8")).hexdigest()


def evaluate(data: pd.DataFrame, n_splits: int = 5, repeats: int = 3, seed: int = 2027,
             trees: int = 500, include_ranker: bool = False):
    validate_population(data)
    cases, assignments, provenance = [], [], []
    for repeat, fold, train_ids, test_ids in graph_folds(data, n_splits, repeats, seed):
        train = data[data["graph_id"].isin(train_ids)]
        test = data[data["graph_id"].isin(test_ids)]
        model_seed = seed + repeat * n_splits + fold
        assignments.extend({"repeat": repeat, "fold": fold, "graph_id": graph,
                            "model_seed": model_seed} for graph in sorted(test_ids))
        fold_record = {
            "repeat": repeat, "fold": fold, "split_seed": seed, "model_seed": model_seed,
            "train_graphs": len(train_ids), "test_graphs": len(test_ids),
            "train_graph_ids_sha256": _graph_ids_sha256(train_ids),
            "test_graph_ids_sha256": _graph_ids_sha256(test_ids),
            "train_graph_ids": ";".join(sorted(train_ids)),
            "test_graph_ids": ";".join(sorted(test_ids)),
        }
        methods = {
            "fixed": fixed_choices(train, test),
            "rule": rule_choices(train, test),
            "nearest": nearest_choices(train, test),
            "extra_trees": ml_choices(train, test, model_seed, trees),
        }
        if include_ranker:
            # Local import avoids a circular dependency with the ranker's
            # shared feasibility/choice helpers.
            from .revision_ranker import PairwiseLogisticRanker

            ranker = PairwiseLogisticRanker(seed=model_seed)
            started = perf_counter()
            ranker.fit(train)
            fold_record["ranker_total_fit_seconds"] = perf_counter() - started
            fold_record["ranker_model_fit_seconds"] = ranker.fit_report_.fit_seconds
            fold_record["ranker_augmented_pair_rows"] = ranker.fit_report_.augmented_rows
            fold_record["ranker_exact_ties_excluded"] = ranker.fit_report_.excluded_exact_ties
            fold_record["ranker_converged"] = ranker.fit_report_.converged
            methods["pairwise_logistic"] = ranker.choose(test)
        provenance.append(fold_record)
        for name, choices in methods.items():
            scored = score_choices(test, choices, name)
            scored["repeat"], scored["fold"] = repeat, fold
            cases.append(scored)
    case_frame = pd.concat(cases, ignore_index=True)
    fold_frame = case_frame.groupby(["repeat", "fold", "method"], as_index=False).agg(
        graphs=("graph_id", "nunique"), cases=("quality", "size"),
        quality=("quality", "mean"), regret=("regret", "mean"),
    )
    summary = fold_frame.groupby("method", as_index=False).agg(
        mean_quality=("quality", "mean"), mean_regret=("regret", "mean"),
        fold_quality_sd=("quality", "std"), fold_regret_sd=("regret", "std"), folds=("fold", "size"),
    )
    return case_frame, fold_frame, summary, pd.DataFrame(assignments), pd.DataFrame(provenance)


def paired_graph_summary(cases: pd.DataFrame, seed: int = 2027, bootstrap_repetitions: int = 2000) -> pd.DataFrame:
    """Descriptive graph-clustered CIs; repeated folds are not new graphs."""
    graph_means = cases.groupby(["graph_id", "method"])["quality"].mean().unstack("method")
    rows = []
    comparisons = [("extra_trees", baseline) for baseline in ("fixed", "rule", "nearest")]
    if "pairwise_logistic" in graph_means:
        comparisons.extend(("pairwise_logistic", baseline) for baseline in
                           ("fixed", "rule", "nearest", "extra_trees"))
    for offset, (method, baseline) in enumerate(comparisons):
        differences = (graph_means[method] - graph_means[baseline]).to_numpy()
        rng = np.random.default_rng(seed + offset)
        samples = differences[rng.integers(0, len(differences), (bootstrap_repetitions, len(differences)))].mean(axis=1)
        rows.append({"comparison": f"{method}_minus_{baseline}", "graphs": len(differences),
                     "mean_paired_difference": differences.mean(), "graph_sd": differences.std(ddof=1),
                     "descriptive_ci95_low": np.quantile(samples, .025), "descriptive_ci95_high": np.quantile(samples, .975)})
    return pd.DataFrame(rows)


def seed_sensitivity(cases: pd.DataFrame, seed_rows: pd.DataFrame) -> pd.DataFrame:
    required = {"graph_id", "noise_condition", "config_id", "run_seed", "expected_approximation_ratio"}
    if not required <= set(seed_rows):
        raise ValueError("Seed-level table lacks required keys")
    if seed_rows.duplicated(["graph_id", "noise_condition", "config_id", "run_seed"]).any():
        raise ValueError("Duplicate seed-level outcomes")
    joined = cases.merge(seed_rows.rename(columns={"config_id": "selected_config_id"}),
                         on=["graph_id", "noise_condition", "selected_config_id"], validate="many_to_many")
    if len(joined) != len(cases) * seed_rows["run_seed"].nunique():
        raise ValueError("Incomplete seed-level join")
    return joined.groupby(["method", "run_seed"], as_index=False).agg(
        quality=("expected_approximation_ratio", "mean"), cases=("quality", "size")
    )


def leakage_diagnostic(data: pd.DataFrame, seed: int = 2027, trees: int = 500) -> pd.DataFrame:
    """Row prediction diagnostic only; row split cannot form complete selection cases."""
    features = FEATURE_SETS["full"].columns
    graphs = data["graph_id"].drop_duplicates().sort_values().to_numpy()
    graph_train, graph_test = train_test_split(graphs, test_size=.3, random_state=seed)
    indices = np.arange(len(data))
    row_train, row_test = train_test_split(indices, test_size=.3, random_state=seed)
    rows = []
    for name, train, test in [
        ("graph_wise", data[data["graph_id"].isin(graph_train)], data[data["graph_id"].isin(graph_test)]),
        ("row_wise", data.iloc[row_train], data.iloc[row_test]),
    ]:
        model = make_model("extra_trees", FEATURE_SETS["full"], seed)
        model.named_steps["model"].set_params(n_estimators=trees)
        model.fit(train[features], train[TARGET])
        rows.append({"split": name, "split_seed": seed, "model_seed": seed,
                     "extra_trees_estimators": trees, "train_rows": len(train), "test_rows": len(test),
                     "train_graphs": train["graph_id"].nunique(), "test_graphs": test["graph_id"].nunique(),
                     "overlapping_graphs": len(set(train["graph_id"]) & set(test["graph_id"])),
                     "row_rmse": mean_squared_error(test[TARGET], model.predict(test[features])) ** .5})
    return pd.DataFrame(rows)
