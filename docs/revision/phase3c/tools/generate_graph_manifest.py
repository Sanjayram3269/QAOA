"""Generate the proposed Phase 3C prospective graph manifest.

This script only builds and hashes graphs. It does not run QAOA and does
not read or write any QAOA outcome file.

Population (PROPOSED, not yet signed off):

- 20 familiar-setting graphs: 2 per family-size cell.
- 10 shifted-setting graphs: 1 per family-size cell, within the two
  existing families only.

Deterministic seed rule: the first unused seed at or above the graph's
base seed (30000 + offset) that gives a connected graph whose structural
hash is not already present in the frozen 100-graph population or in this
manifest. The used seed is recorded, so the rule is replayable.

Usage:
    python docs/revision/phase3c/tools/generate_graph_manifest.py
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import networkx as nx
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]

OUTPUT = ROOT / "docs" / "revision" / "phase3c" / "graphs"
MANIFEST_CSV = OUTPUT / "prospective_graph_manifest.csv"
MANIFEST_HASH = OUTPUT / "prospective_graph_manifest.sha256"
EXISTING_MANIFEST = ROOT / "data" / "graphs" / "master_graph_manifest.csv"

POPULATION_VERSION = "phase3c-prospective-30-v1"
GENERATOR = "nqcomp2027.generate_graph"
GENERATOR_VERSION = f"networkx-{nx.__version__}"
HASH_SCHEME = "sha256(nqcomp2027-maxcut-graph-v1|n=<n>|edges=<sorted edge list>)"

SIZES = (10, 12, 15, 18, 20)

FAMILIES = {
    "erdos_renyi": {"probability": 0.35, "degree": None},
    "random_regular": {"probability": None, "degree": 4},
}

SHIFTED_FAMILIES = {
    "erdos_renyi": {"probability": 0.50, "degree": None},
    "random_regular": {"probability": None, "degree": 6},
}

BASE_SEED = 30000
SEED_SEARCH_LIMIT = 1000


def canonical_edges(graph: nx.Graph) -> list[tuple[int, int]]:
    """Return the edge list as sorted integer pairs."""
    edges = {
        (min(int(u), int(v)), max(int(u), int(v)))
        for u, v in graph.edges()
    }
    return sorted(edges)


def edge_list_text(edges: list[tuple[int, int]]) -> str:
    return ";".join(f"{u}-{v}" for u, v in edges)


def graph_hash(num_nodes: int, edges: list[tuple[int, int]]) -> str:
    payload = (
        f"nqcomp2027-maxcut-graph-v1|n={int(num_nodes)}"
        f"|edges={edge_list_text(edges)}"
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def build_graph(family: str, num_nodes: int, seed: int) -> nx.Graph:
    settings = FAMILIES[family]
    if family == "erdos_renyi":
        graph = nx.gnp_random_graph(num_nodes, settings["probability"], seed=seed)
    elif family == "random_regular":
        graph = nx.random_regular_graph(settings["degree"], num_nodes, seed=seed)
    else:
        raise ValueError(f"Unsupported family: {family}")
    return nx.convert_node_labels_to_integers(graph, ordering="sorted")


def build_shifted_graph(family: str, num_nodes: int, seed: int) -> nx.Graph:
    settings = SHIFTED_FAMILIES[family]
    if family == "erdos_renyi":
        graph = nx.gnp_random_graph(num_nodes, settings["probability"], seed=seed)
    elif family == "random_regular":
        graph = nx.random_regular_graph(settings["degree"], num_nodes, seed=seed)
    else:
        raise ValueError(f"Unsupported family: {family}")
    return nx.convert_node_labels_to_integers(graph, ordering="sorted")


def existing_hashes() -> dict[str, str]:
    """Reconstruct the frozen 100 graphs and hash them (read-only)."""
    if not EXISTING_MANIFEST.exists():
        raise FileNotFoundError(f"Missing {EXISTING_MANIFEST}")
    table = pd.read_csv(EXISTING_MANIFEST)
    seen: dict[str, str] = {}
    for row in table.itertuples():
        family = str(row.graph_family)
        settings = FAMILIES[family]
        graph = build_graph(family, int(row.num_nodes), int(row.graph_seed))
        digest = graph_hash(graph.number_of_nodes(), canonical_edges(graph))
        seen[digest] = str(row.graph_id)
    return seen


def plan_rows() -> list[dict]:
    rows: list[dict] = []
    index = 101

    for family in ("erdos_renyi", "random_regular"):
        for size in SIZES:
            for _ in range(2):
                rows.append({
                    "graph_id": f"G{index:04d}",
                    "split": "familiar",
                    "family": family,
                    "num_nodes": size,
                    "shifted": False,
                })
                index += 1

    for family in ("erdos_renyi", "random_regular"):
        for size in SIZES:
            rows.append({
                "graph_id": f"G{index:04d}",
                "split": "shifted",
                "family": family,
                "num_nodes": size,
                "shifted": True,
            })
            index += 1

    return rows


def generate() -> pd.DataFrame:
    taken = existing_hashes()
    used_seeds: set[int] = set()
    records: list[dict] = []

    for offset, row in enumerate(plan_rows()):
        family = row["family"]
        size = row["num_nodes"]
        start = BASE_SEED + offset

        chosen = None
        for seed in range(start, start + SEED_SEARCH_LIMIT):
            if seed in used_seeds:
                continue
            graph = (
                build_shifted_graph(family, size, seed)
                if row["shifted"]
                else build_graph(family, size, seed)
            )
            edges = canonical_edges(graph)
            digest = graph_hash(size, edges)
            if digest in taken:
                continue
            if not nx.is_connected(graph):
                continue
            chosen = (seed, graph, edges, digest)
            break

        if chosen is None:
            raise RuntimeError(f"No acceptable seed for {row['graph_id']}")

        seed, graph, edges, digest = chosen
        used_seeds.add(seed)
        taken[digest] = row["graph_id"]

        settings = (
            SHIFTED_FAMILIES[family] if row["shifted"] else FAMILIES[family]
        )
        degrees = [degree for _, degree in graph.degree()]
        duplicates = len(edges) - len(set(edges))

        records.append({
            "graph_id": row["graph_id"],
            "split": row["split"],
            "family": family,
            "num_nodes": size,
            "num_edges": len(edges),
            "probability": settings["probability"],
            "degree": settings["degree"],
            "graph_seed": seed,
            "generator": GENERATOR,
            "generator_version": GENERATOR_VERSION,
            "hash_scheme": "nqcomp2027-maxcut-graph-v1",
            "graph_hash": digest,
            "edge_list": edge_list_text(edges),
            "is_connected": bool(nx.is_connected(graph)),
            "duplicate_edges": int(duplicates),
            "degree_min": min(degrees),
            "degree_max": max(degrees),
            "degree_mean": sum(degrees) / len(degrees),
            "density": nx.density(graph),
            "population_version": POPULATION_VERSION,
            "manifest_status": "PROPOSED",
        })

    return pd.DataFrame(records)


def main() -> int:
    table = generate()
    table["degree"] = table["degree"].astype("Int64")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    table.to_csv(MANIFEST_CSV, index=False, lineterminator="\n")

    digest = hashlib.sha256(MANIFEST_CSV.read_bytes()).hexdigest()
    MANIFEST_HASH.write_text(
        f"{digest}  {MANIFEST_CSV.name}\n", encoding="utf-8", newline="\n"
    )

    print(f"graphs: {len(table)}")
    print(f"familiar: {(table['split'] == 'familiar').sum()}")
    print(f"shifted: {(table['split'] == 'shifted').sum()}")
    print(f"unique hashes: {table['graph_hash'].nunique()}")
    print(f"manifest sha256: {digest}")
    for (split, family), count in table.groupby(["split", "family"]).size().items():
        print(f"{split:9s} {family:14s} {count}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
