"""Deterministic seed derivation for the NQComp 2027 QAOA experiments.

Design
------
Every random role gets its own namespace. No role reuses the seed of
another role, and no derived seed is produced by adding a fixed number
to a base seed.

Seed derivation uses ``numpy.random.SeedSequence`` with an entropy tuple:

    (master_seed, namespace_code, replicate_index, label codes...)

Label codes come from SHA-256, not from Python's built-in ``hash()``,
because ``hash()`` is salted per interpreter process.

The historical submitted dataset (commit 44c26ad) used the raw
``run_seed`` value as the Qiskit simulator seed. This module does not
change that interpretation. It defines the seed method for new runs only.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Iterator

import numpy as np

DEFAULT_MASTER_SEED = 2027

# One fixed namespace code per random role. The codes never change once
# published, because a change would break run-to-run reproducibility.
SEED_NAMESPACES: dict[str, int] = {
    "graph": 1,
    "parameter_initialization": 2,
    "optimizer": 3,
    "transpilation": 4,
    "optimizer_simulator": 5,
    "final_sampling": 6,
    "noisy_simulator": 7,
    "ml": 8,
}

# Qiskit accepts simulator seeds in [0, 2**63 - 1].
_MAX_SEED = 2**63


def _label_code(label: str) -> int:
    """Return a stable 64-bit code for a text label."""
    digest = hashlib.sha256(str(label).encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big")


def _entropy(
    master_seed: int,
    role: str,
    labels: tuple[str, ...],
    replicate_index: int,
) -> tuple[int, ...]:
    if role not in SEED_NAMESPACES:
        raise ValueError(f"Unknown seed namespace: {role}")

    if int(replicate_index) < 0:
        raise ValueError("replicate_index must be non-negative")

    entropy = [
        int(master_seed),
        SEED_NAMESPACES[role],
        int(replicate_index),
    ]
    entropy.extend(_label_code(label) for label in labels)
    return tuple(entropy)


def derive_seed(
    master_seed: int,
    role: str,
    *labels: str,
    replicate_index: int = 0,
) -> int:
    """Derive one deterministic seed for a named random role.

    The result depends only on the arguments. Calling this function with
    the same arguments always returns the same integer.
    """
    sequence = np.random.SeedSequence(
        entropy=_entropy(master_seed, role, labels, replicate_index)
    )
    state = int(sequence.generate_state(1, dtype=np.uint64)[0])
    # Drop the top bit so the seed fits Qiskit's signed 64-bit range.
    return state >> 1


def derive_rng(
    master_seed: int,
    role: str,
    *labels: str,
    replicate_index: int = 0,
) -> np.random.Generator:
    """Return a NumPy generator with an independent, deterministic stream."""
    sequence = np.random.SeedSequence(
        entropy=_entropy(master_seed, role, labels, replicate_index)
    )
    return np.random.default_rng(sequence)


@dataclass(frozen=True)
class RunSeeds:
    """All derived seeds of one QAOA run."""

    master_seed: int
    replicate_index: int
    graph_id: str
    config_id: str
    noise_condition: str
    qaoa_seed: int
    graph: int
    parameter_initialization: int
    optimizer: int
    transpilation: int
    optimizer_simulator: int
    final_sampling: int
    noisy_simulator: int
    ml: int

    def as_dict(self) -> dict[str, int]:
        """Return the derived seeds as a plain dictionary."""
        return {
            role: getattr(self, role)
            for role in SEED_NAMESPACES
        }


class SeedLedger:
    """Collect every seed that a run derives.

    The local seed ledger makes the derivation traceable. It is separate
    from the execution ledger in ``src.ledger``.
    """

    def __init__(self) -> None:
        self._records: list[dict] = []

    def derive(
        self,
        master_seed: int,
        role: str,
        *labels: str,
        replicate_index: int = 0,
    ) -> int:
        seed = derive_seed(
            master_seed,
            role,
            *labels,
            replicate_index=replicate_index,
        )
        self._records.append(
            {
                "master_seed": int(master_seed),
                "role": role,
                "replicate_index": int(replicate_index),
                "labels": list(labels),
                "derived_seed": int(seed),
            }
        )
        return seed

    @property
    def records(self) -> list[dict]:
        return list(self._records)

    def __len__(self) -> int:
        return len(self._records)

    def __iter__(self) -> Iterator[dict]:
        return iter(self.records)


def derive_run_seeds(
    master_seed: int,
    *,
    graph_id: str,
    config_id: str,
    noise_condition: str,
    qaoa_seed: int,
    replicate_index: int = 0,
    recorder: SeedLedger | None = None,
) -> RunSeeds:
    """Derive every seed of one QAOA run with independent namespaces."""
    graph_label = str(graph_id)
    config_label = str(config_id)
    run_labels = (
        graph_label,
        config_label,
        str(noise_condition),
        str(qaoa_seed),
    )

    def make(role: str, *labels: str) -> int:
        if recorder is not None:
            return recorder.derive(
                master_seed,
                role,
                *labels,
                replicate_index=replicate_index,
            )
        return derive_seed(
            master_seed,
            role,
            *labels,
            replicate_index=replicate_index,
        )

    return RunSeeds(
        master_seed=int(master_seed),
        replicate_index=int(replicate_index),
        graph_id=graph_label,
        config_id=config_label,
        noise_condition=str(noise_condition),
        qaoa_seed=int(qaoa_seed),
        graph=make("graph", graph_label),
        parameter_initialization=make(
            "parameter_initialization", *run_labels
        ),
        optimizer=make("optimizer", *run_labels),
        transpilation=make("transpilation", *run_labels),
        optimizer_simulator=make("optimizer_simulator", *run_labels),
        final_sampling=make("final_sampling", *run_labels),
        noisy_simulator=make("noisy_simulator", *run_labels),
        ml=make("ml", graph_label, config_label),
    )


def seed_replicate_map(seeds) -> dict[int, int]:
    """Map each QAOA seed to a stable replicate index.

    The index is the rank of the seed in sorted order, not its position
    in the supplied tuple. The same set of seeds therefore gives the
    same association in any tuple order, for N0 and for N1/N2.

    Raises ValueError for a duplicate seed or for an empty list.
    """
    values = [int(seed) for seed in seeds]

    if not values:
        raise ValueError("At least one QAOA seed is required")

    if len(set(values)) != len(values):
        duplicate = sorted(
            {value for value in values if values.count(value) > 1}
        )
        raise ValueError(
            f"Duplicate QAOA seeds in the replicate list: {duplicate}"
        )

    return {
        seed: index
        for index, seed in enumerate(sorted(values))
    }


def duplicate_roles(seeds: RunSeeds) -> list[str]:
    """Return the roles whose derived seed equals another role's seed."""
    seen: dict[int, str] = {}
    duplicates: list[str] = []

    for role, seed in seeds.as_dict().items():
        if seed in seen:
            duplicates.extend([seen[seed], role])
        else:
            seen[seed] = role

    return duplicates


def optimizer_simulator_seed(
    master_seed: int,
    *,
    graph_id: str,
    config_id: str,
    noise_condition: str,
    qaoa_seed: int,
    eval_index: int,
    replicate_index: int = 0,
) -> int:
    """Return the simulator seed for one optimizer objective evaluation."""
    return derive_seed(
        master_seed,
        "optimizer_simulator",
        str(graph_id),
        str(config_id),
        str(noise_condition),
        str(qaoa_seed),
        f"eval:{int(eval_index)}",
        replicate_index=replicate_index,
    )
