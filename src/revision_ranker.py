"""Train-only pairwise logistic baseline for revision experiments.

This is a fixed-specification baseline, not a search over models or C values.
It never uses outcomes for the graph being scored.
"""

from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from .ml_selector import FEATURE_SETS, GRAPH_FEATURES, TARGET
from .revision_ml import _candidate_table, _predictions_to_choices


@dataclass(frozen=True)
class RankerFitReport:
    training_graphs: int
    training_contexts: int
    unordered_pairs: int
    excluded_exact_ties: int
    augmented_rows: int
    feature_columns: int
    fit_seconds: float
    converged: bool


class PairwiseLogisticRanker:
    """Linear utility learned with a symmetric logistic pairwise loss.

    Configuration-specific graph/noise/family interactions prevent the graph
    descriptors from cancelling out of pair differences. All preprocessing is
    fitted to training graphs. Unknown family at prediction has zero family
    indicator but still contributes its structural graph descriptors.
    """

    def __init__(self, seed: int = 2027, C: float = 1.0, max_iter: int = 1000):
        if C != 1.0:
            raise ValueError("This prespecified baseline fixes C=1.0")
        self.seed = seed
        self.C = C
        self.max_iter = max_iter

    def _fit_encoder(self, train: pd.DataFrame) -> None:
        graphs = train[["graph_id", *GRAPH_FEATURES]].drop_duplicates("graph_id")
        if graphs[GRAPH_FEATURES].isna().any().any():
            raise ValueError("Missing pre-execution graph descriptors")
        self.scaler_ = StandardScaler().fit(graphs[GRAPH_FEATURES])
        self.config_ids_ = tuple(sorted(train["config_id"].unique()))
        self.noise_labels_ = tuple(sorted(train["noise_condition"].unique()))
        self.families_ = tuple(sorted(train["graph_family"].unique()))
        if len(self.config_ids_) != 12 or len(self.noise_labels_) != 3:
            raise ValueError("Expected 12 configurations and 3 noise settings")

    def _encode(self, data: pd.DataFrame) -> sparse.csr_matrix:
        n = len(data)
        config_to_index = {name: i for i, name in enumerate(self.config_ids_)}
        if not set(data["config_id"]).issubset(config_to_index):
            raise ValueError("Unknown configuration in evaluation")
        if not set(data["noise_condition"]).issubset(self.noise_labels_):
            raise ValueError("Unknown noise condition in evaluation")
        if data[GRAPH_FEATURES].isna().any().any():
            raise ValueError("Missing graph descriptors in evaluation")

        positions = data["config_id"].map(config_to_index).to_numpy(dtype=int)
        config = sparse.csr_matrix(
            (np.ones(n), (np.arange(n), positions)), shape=(n, len(self.config_ids_))
        )
        scaled = self.scaler_.transform(data[GRAPH_FEATURES])
        blocks = [config]
        blocks.extend(config.multiply(scaled[:, i, None]) for i in range(len(GRAPH_FEATURES)))
        blocks.extend(
            config.multiply(data["noise_condition"].eq(label).to_numpy()[:, None])
            for label in self.noise_labels_
        )
        blocks.extend(
            config.multiply(data["graph_family"].eq(family).to_numpy()[:, None])
            for family in self.families_
        )
        return sparse.hstack(blocks, format="csr")

    def fit(self, train: pd.DataFrame) -> "PairwiseLogisticRanker":
        required = {"graph_id", "noise_condition", "graph_family", "config_id", TARGET, *GRAPH_FEATURES}
        if not required.issubset(train):
            raise ValueError(f"Missing training fields: {sorted(required - set(train))}")
        if train.duplicated(["graph_id", "noise_condition", "config_id"]).any():
            raise ValueError("Duplicate training candidate")
        train = train.reset_index(drop=True)
        self._fit_encoder(train)
        encoded = self._encode(train)
        left, right = [], []
        contexts = train.groupby(["graph_id", "noise_condition"], sort=True).indices
        for _, indices in contexts.items():
            if len(indices) != 12:
                raise ValueError("Incomplete training candidate context")
            ordered = train.iloc[indices].sort_values("config_id").index.to_numpy()
            a, b = np.triu_indices(len(ordered), k=1)
            left.extend(ordered[a]); right.extend(ordered[b])
        left, right = np.asarray(left, dtype=int), np.asarray(right, dtype=int)
        outcomes = train[TARGET].to_numpy(dtype=float)
        if not np.isfinite(outcomes).all():
            raise ValueError("Non-finite training outcomes")
        differences = outcomes[left] - outcomes[right]
        non_ties = differences != 0
        excluded = int((~non_ties).sum())
        left, right, differences = left[non_ties], right[non_ties], differences[non_ties]
        if not len(differences):
            raise ValueError("No non-tied training pairs")

        pair_features = encoded[left] - encoded[right]
        X = sparse.vstack([pair_features, -pair_features], format="csr")
        labels = (differences > 0).astype(int)
        y = np.concatenate([labels, 1 - labels])
        self.model_ = LogisticRegression(
            C=self.C, solver="lbfgs", fit_intercept=False,
            max_iter=self.max_iter, random_state=self.seed,
        )
        start = perf_counter()
        self.model_.fit(X, y)
        seconds = perf_counter() - start
        self.fit_report_ = RankerFitReport(
            training_graphs=train["graph_id"].nunique(),
            training_contexts=len(contexts), unordered_pairs=len(differences),
            excluded_exact_ties=excluded, augmented_rows=len(y),
            feature_columns=X.shape[1], fit_seconds=seconds,
            converged=bool(self.model_.n_iter_[0] < self.max_iter),
        )
        return self

    def utilities(self, candidates: pd.DataFrame) -> np.ndarray:
        if not hasattr(self, "model_"):
            raise ValueError("Fit on training graphs before prediction")
        return self.model_.decision_function(self._encode(candidates))

    def choose(self, test: pd.DataFrame) -> pd.DataFrame:
        """Select feasible top utility; no target quality is used in prediction."""
        scores = test[["graph_id", "noise_condition", "config_id"]].copy()
        scores["predicted_quality"] = self.utilities(test)
        return _predictions_to_choices(_candidate_table(test), scores)
