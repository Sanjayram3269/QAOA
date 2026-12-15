"""Generate the approved Phase 3C incident-closure v2 graph and seed manifests.

This script only builds and hashes G0131. It never runs QAOA and never writes
to a v1 manifest path. The v1 manifest and v1 seed manifest are read-only
inputs.

Approved rules (INCIDENT_CLOSURE_V2_IMPLEMENTATION_PLAN.md, IC2-04..IC2-08):
- G0101 is permanently excluded from the v2 manifest.
- G0131 replaces G0101 in the first manifest row.
- Stratum: familiar Erdos-Renyi, 10 nodes, probability 0.35.
- Seed search starts at 31000 and stops at the first admissible seed.
- Reject disconnected graphs.
- Reject structural duplicates against the 100 historical graphs, all 30 v1
  prospective graphs (including G0101), and earlier accepted v2 graphs.
- Record every tested seed and reason. Fail loudly after 1,000 attempts.

Usage:
    python docs/revision/phase3c/tools/generate_graph_manifest_v2.py
"""
from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

import networkx as nx
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
PHASE = ROOT / "docs" / "revision" / "phase3c"
V1_MANIFEST = PHASE / "graphs" / "prospective_graph_manifest.csv"
V1_SEED_MANIFEST = PHASE / "seeds" / "seed_manifest.csv"
MASTER_MANIFEST = ROOT / "data" / "graphs" / "master_graph_manifest.csv"

V2_MANIFEST = PHASE / "graphs" / "prospective_graph_manifest_v2.csv"
V2_MANIFEST_HASH = PHASE / "graphs" / "prospective_graph_manifest_v2.sha256"
V2_REJECTIONS = PHASE / "graphs" / "prospective_graph_manifest_v2_rejections.csv"
V2_SEED_MANIFEST = PHASE / "seeds" / "seed_manifest_v2.csv"
V2_SEED_MANIFEST_HASH = PHASE / "seeds" / "seed_manifest_v2.sha256"

V1_MANIFEST_SHA256 = "95e29cddaff28f52b509f869244190aff300015609843851fa0625a3028aac79"
V1_SEED_MANIFEST_SHA256 = "18117171a3e74f31a3a319010bcfea894b3a2ee42e8e28daa4d4999c4f93c68b"

POPULATION_VERSION_V1 = "phase3c-prospective-30-v1"
POPULATION_VERSION_V2 = "phase3c-prospective-30-v2"
GENERATOR = "nqcomp2027.generate_graph"
HASH_SCHEME = "nqcomp2027-maxcut-graph-v1"
GENERATOR_VERSION = f"networkx-{nx.__version__}"

G0131_FAMILY = "erdos_renyi"
G0131_SPLIT = "familiar"
G0131_NUM_NODES = 10
G0131_PROBABILITY = 0.35
SEED_START = 31000
SEED_SEARCH_LIMIT = 1000

REJECTION_COLUMNS = [
    "graph_id",
    "attempt_index",
    "graph_seed",
    "family",
    "num_nodes",
    "probability",
    "is_connected",
    "graph_hash",
    "duplicate_of_graph_id",
    "decision",
    "rejection_reason",
]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def canonical_edges(graph: nx.Graph) -> list[tuple[int, int]]:
    return sorted(
        (min(int(u), int(v)), max(int(u), int(v)))
        for u, v in graph.edges()
    )


def edge_list_text(edges: list[tuple[int, int]]) -> str:
    return ";".join(f"{u}-{v}" for u, v in edges)


def graph_hash(num_nodes: int, edges: list[tuple[int, int]]) -> str:
    payload = (
        f"{HASH_SCHEME}|n={int(num_nodes)}|edges={edge_list_text(edges)}"
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def build_familiar_er(num_nodes: int, seed: int) -> nx.Graph:
    graph = nx.gnp_random_graph(
        num_nodes,
        G0131_PROBABILITY,
        seed=seed,
    )
    return nx.convert_node_labels_to_integers(graph, ordering="sorted")


def historical_hashes() -> dict[str, str]:
    """Reconstruct the frozen 100 historical graphs and hash them read-only."""
    table = pd.read_csv(MASTER_MANIFEST)
    if len(table) != 100:
        raise RuntimeError(f"Expected 100 historical graphs, got {len(table)}")
    seen: dict[str, str] = {}
    for row in table.itertuples():
        family = str(row.graph_family)
        nodes = int(row.num_nodes)
        seed = int(row.graph_seed)
        if family == "erdos_renyi":
            graph = nx.gnp_random_graph(nodes, 0.35, seed=seed)
        elif family == "random_regular":
            graph = nx.random_regular_graph(4, nodes, seed=seed)
        else:
            raise ValueError(f"Unsupported historical family: {family}")
        graph = nx.convert_node_labels_to_integers(graph, ordering="sorted")
        edges = canonical_edges(graph)
        seen[graph_hash(graph.number_of_nodes(), edges)] = str(row.graph_id)
    return seen


def v1_prospective_hashes() -> dict[str, str]:
    """Read the v1 prospective manifest and verify each recorded hash."""
    if sha256_file(V1_MANIFEST) != V1_MANIFEST_SHA256:
        raise RuntimeError("v1 prospective manifest hash changed")
    table = pd.read_csv(V1_MANIFEST)
    if len(table) != 30 or "G0101" not in set(table["graph_id"].astype(str)):
        raise RuntimeError("Unexpected v1 prospective manifest content")
    seen: dict[str, str] = {}
    for row in table.itertuples():
        graph_id = str(row.graph_id)
        nodes = int(row.num_nodes)
        edges = [
            tuple(int(x) for x in token.split("-"))
            for token in str(row.edge_list).split(";")
            if token.strip()
        ]
        edges = sorted((min(u, v), max(u, v)) for u, v in edges)
        digest = graph_hash(nodes, edges)
        if digest != str(row.graph_hash):
            raise RuntimeError(f"v1 hash mismatch for {graph_id}")
        seen[digest] = graph_id
    return seen


def search_g0131(taken: dict[str, str]) -> tuple[dict, list[dict]]:
    records: list[dict] = []
    accepted_row: dict | None = None
    for attempt_index, seed in enumerate(
        range(SEED_START, SEED_START + SEED_SEARCH_LIMIT), start=1
    ):
        graph = build_familiar_er(G0131_NUM_NODES, seed)
        edges = canonical_edges(graph)
        digest = graph_hash(G0131_NUM_NODES, edges)
        connected = bool(nx.is_connected(graph))
        duplicate_of = taken.get(digest, "")
        decision = "rejected"
        reason = ""
        if not connected:
            reason = "disconnected"
        elif duplicate_of:
            reason = "structural_duplicate"
        else:
            decision = "accepted"
            accepted_row = {
                "graph": graph,
                "edges": edges,
                "digest": digest,
                "seed": seed,
            }
        records.append(
            {
                "graph_id": "G0131",
                "attempt_index": attempt_index,
                "graph_seed": seed,
                "family": G0131_FAMILY,
                "num_nodes": G0131_NUM_NODES,
                "probability": G0131_PROBABILITY,
                "is_connected": connected,
                "graph_hash": digest,
                "duplicate_of_graph_id": duplicate_of,
                "decision": decision,
                "rejection_reason": reason,
            }
        )
        if accepted_row is not None:
            taken[digest] = "G0131"
            break
    if accepted_row is None:
        raise RuntimeError(
            f"No admissible seed for G0131 after {SEED_SEARCH_LIMIT} attempts"
        )
    return accepted_row, records


def build_v2_manifest(accepted: dict) -> list[dict]:
    with V1_MANIFEST.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)
    if len(rows) != 30 or rows[0]["graph_id"] != "G0101":
        raise RuntimeError("Unexpected v1 manifest row layout")

    graph = accepted["graph"]
    edges = accepted["edges"]
    degrees = [degree for _, degree in graph.degree()]
    g0131 = {
        "graph_id": "G0131",
        "split": G0131_SPLIT,
        "family": G0131_FAMILY,
        "num_nodes": str(G0131_NUM_NODES),
        "num_edges": str(len(edges)),
        "probability": repr(G0131_PROBABILITY),
        "degree": "",
        "graph_seed": str(accepted["seed"]),
        "generator": GENERATOR,
        "generator_version": GENERATOR_VERSION,
        "hash_scheme": HASH_SCHEME,
        "graph_hash": accepted["digest"],
        "edge_list": edge_list_text(edges),
        "is_connected": "True",
        "duplicate_edges": "0",
        "degree_min": str(min(degrees)),
        "degree_max": str(max(degrees)),
        "degree_mean": repr(sum(degrees) / len(degrees)),
        "density": repr(float(nx.density(graph))),
        "population_version": POPULATION_VERSION_V2,
        "manifest_status": "APPROVED",
    }

    v2_rows: list[dict] = []
    for index, row in enumerate(rows):
        if index == 0:
            v2_rows.append(g0131)
            continue
        if row["graph_id"] == "G0101":
            raise RuntimeError("G0101 occurs more than once in v1 manifest")
        retained = dict(row)
        retained["population_version"] = POPULATION_VERSION_V2
        retained["manifest_status"] = "APPROVED"
        v2_rows.append(retained)

    if len(v2_rows) != 30:
        raise RuntimeError("v2 manifest must contain 30 rows")
    if any(row["graph_id"] == "G0101" for row in v2_rows):
        raise RuntimeError("G0101 must not appear in the v2 manifest")
    if [row["graph_id"] for row in v2_rows] != (
        ["G0131"] + [f"G{index:04d}" for index in range(102, 131)]
    ):
        raise RuntimeError("Unexpected v2 manifest graph order")
    return v2_rows


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=fieldnames, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)


def build_v2_seed_manifest(
    v2_manifest_rows: list[dict], accepted_seed: int
) -> list[dict]:
    with V1_SEED_MANIFEST.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)
    if len(rows) != 90:
        raise RuntimeError("Expected 90 v1 seed rows")

    v2_hash = {
        row["graph_id"]: row["graph_hash"] for row in v2_manifest_rows
    }
    g0101_template = next(row for row in rows if row["graph_id"] == "G0101")
    template = dict(g0101_template)
    template["graph_id"] = "G0131"
    template["graph_hash"] = v2_hash["G0131"]
    template["graph_seed_block"] = f"{SEED_START}-{accepted_seed}"
    template["used_on"] = POPULATION_VERSION_V2

    out: list[dict] = []
    for row in rows:
        if row["graph_id"] == "G0101":
            if row["qaoa_seed"] in {"1000", "1001", "1002"}:
                new_row = dict(template)
                new_row["qaoa_seed"] = row["qaoa_seed"]
                new_row["replicate_index"] = row["replicate_index"]
                out.append(new_row)
            continue
        retained = dict(row)
        retained["used_on"] = POPULATION_VERSION_V2
        out.append(retained)

    if len(out) != 90:
        raise RuntimeError("v2 seed manifest must contain 90 rows")
    if any(row["graph_id"] == "G0101" for row in out):
        raise RuntimeError("G0101 must not appear in the v2 seed manifest")
    return out


def main() -> int:
    if sha256_file(V1_SEED_MANIFEST) != V1_SEED_MANIFEST_SHA256:
        raise RuntimeError("v1 seed manifest hash changed")

    taken = historical_hashes()
    v1_hashes = v1_prospective_hashes()
    overlap = set(taken) & set(v1_hashes)
    if overlap:
        raise RuntimeError("Historical and v1 prospective hashes overlap")
    taken.update(v1_hashes)

    accepted, records = search_g0131(taken)
    v2_manifest_rows = build_v2_manifest(accepted)
    v2_seed_rows = build_v2_seed_manifest(v2_manifest_rows, accepted["seed"])

    with V1_MANIFEST.open("r", encoding="utf-8", newline="") as handle:
        manifest_fields = list(csv.DictReader(handle).fieldnames or [])
    with V1_SEED_MANIFEST.open("r", encoding="utf-8", newline="") as handle:
        seed_fields = list(csv.DictReader(handle).fieldnames or [])

    write_csv(V2_MANIFEST, v2_manifest_rows, manifest_fields)
    write_csv(V2_REJECTIONS, records, REJECTION_COLUMNS)
    write_csv(V2_SEED_MANIFEST, v2_seed_rows, seed_fields)

    V2_MANIFEST_HASH.write_text(
        f"{sha256_file(V2_MANIFEST)}  {V2_MANIFEST.name}\n",
        encoding="utf-8",
        newline="\n",
    )
    V2_SEED_MANIFEST_HASH.write_text(
        f"{sha256_file(V2_SEED_MANIFEST)}  {V2_SEED_MANIFEST.name}\n",
        encoding="utf-8",
        newline="\n",
    )

    print(f"G0131 accepted seed: {accepted['seed']}")
    print(f"G0131 graph hash: {accepted['digest']}")
    print(f"G0131 edges: {edge_list_text(accepted['edges'])}")
    print(f"attempts recorded: {len(records)}")
    print(f"rejected: {sum(r['decision'] == 'rejected' for r in records)}")
    print(f"v2 manifest sha256: {sha256_file(V2_MANIFEST)}")
    print(f"v2 seed manifest sha256: {sha256_file(V2_SEED_MANIFEST)}")
    print(f"rejections sha256: {sha256_file(V2_REJECTIONS)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
