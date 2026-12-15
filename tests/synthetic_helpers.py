"""Shared synthetic, non-prospective graph/seed fixtures for tests.

These helpers never read a prospective manifest and never use a prospective
graph ID. They build a small deterministic manifest row and matching seed
manifest rows in a caller-provided temporary directory.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import networkx as nx
import pandas as pd

MANIFEST_COLUMNS = [
    "graph_id",
    "split",
    "family",
    "num_nodes",
    "num_edges",
    "probability",
    "degree",
    "graph_seed",
    "generator",
    "generator_version",
    "hash_scheme",
    "graph_hash",
    "edge_list",
    "is_connected",
    "duplicate_edges",
    "degree_min",
    "degree_max",
    "degree_mean",
    "density",
    "population_version",
    "manifest_status",
]

SEED_COLUMNS = [
    "dataset_version",
    "graph_id",
    "graph_hash",
    "qaoa_seed",
    "replicate_index",
    "plan_designation",
    "status",
    "master_seed",
    "derivation_version",
    "namespaces",
    "graph_seed_block",
    "used_on",
    "notes",
]


def graph_hash(num_nodes: int, edges: list[tuple[int, int]]) -> str:
    edge_text = ";".join(
        f"{min(int(u), int(v))}-{max(int(u), int(v))}"
        for u, v in sorted(edges)
    )
    payload = f"nqcomp2027-maxcut-graph-v1|n={int(num_nodes)}|edges={edge_text}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def synthetic_manifest_frame(count: int = 2) -> pd.DataFrame:
    rows = []
    for index in range(count):
        graph_id = f"SYN{index + 1:04d}"
        seed = 424200 + index
        num_nodes = 6
        graph = nx.gnp_random_graph(num_nodes, 0.5, seed=seed)
        graph = nx.convert_node_labels_to_integers(graph, ordering="sorted")
        edges = sorted((min(u, v), max(u, v)) for u, v in graph.edges())
        edge_text = ";".join(f"{u}-{v}" for u, v in edges)
        degrees = [degree for _, degree in graph.degree()]
        rows.append(
            {
                "graph_id": graph_id,
                "split": "familiar",
                "family": "erdos_renyi",
                "num_nodes": num_nodes,
                "num_edges": len(edges),
                "probability": 0.5,
                "degree": None,
                "graph_seed": seed,
                "generator": "nqcomp2027.generate_graph",
                "generator_version": f"networkx-{nx.__version__}",
                "hash_scheme": "nqcomp2027-maxcut-graph-v1",
                "graph_hash": graph_hash(num_nodes, edges),
                "edge_list": edge_text,
                "is_connected": True,
                "duplicate_edges": 0,
                "degree_min": min(degrees),
                "degree_max": max(degrees),
                "degree_mean": sum(degrees) / len(degrees),
                "density": nx.density(graph),
                "population_version": "synthetic-test-only",
                "manifest_status": "PROPOSED",
            }
        )
    return pd.DataFrame(rows, columns=MANIFEST_COLUMNS)


def synthetic_seed_frame(manifest: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for row in manifest.itertuples():
        for seed, replicate in ((1000, 0), (1001, 1), (1002, 2)):
            rows.append(
                {
                    "dataset_version": "nqcomp-2027-v1",
                    "graph_id": row.graph_id,
                    "graph_hash": row.graph_hash,
                    "qaoa_seed": seed,
                    "replicate_index": replicate,
                    "plan_designation": "plan_B",
                    "status": "planned",
                    "master_seed": 2027,
                    "derivation_version": "phase3b-seedsequence-v1",
                    "namespaces": (
                        "graph|parameter_initialization|optimizer|transpilation|"
                        "optimizer_simulator|final_sampling|noisy_simulator|ml"
                    ),
                    "graph_seed_block": f"{int(row.graph_seed)}-{int(row.graph_seed)}",
                    "used_on": "synthetic-test-only",
                    "notes": "Synthetic test fixture; not executed",
                }
            )
    return pd.DataFrame(rows, columns=SEED_COLUMNS)


def write_synthetic_manifests(
    directory: str | Path,
    *,
    count: int = 2,
    manifest_name: str = "synthetic_graph_manifest.csv",
    seed_name: str = "synthetic_seed_manifest.csv",
) -> tuple[Path, Path, pd.DataFrame]:
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    manifest = synthetic_manifest_frame(count=count)
    seeds = synthetic_seed_frame(manifest)
    manifest_path = directory / manifest_name
    seed_path = directory / seed_name
    manifest.to_csv(manifest_path, index=False, lineterminator="\n")
    seeds.to_csv(seed_path, index=False, lineterminator="\n")
    return manifest_path, seed_path, manifest
