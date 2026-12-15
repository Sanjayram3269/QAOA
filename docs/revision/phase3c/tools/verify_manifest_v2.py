"""Verify the approved Phase 3C incident-closure v2 manifest and seed manifests.

Usage:
    python docs/revision/phase3c/tools/verify_manifest_v2.py

Reads v1 and v2 files. Writes no project files. Fails with exit code 1 on any
mismatch.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

import networkx as nx
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
PHASE = ROOT / "docs" / "revision" / "phase3c"
V1_MANIFEST = PHASE / "graphs" / "prospective_graph_manifest.csv"
V1_SEED_MANIFEST = PHASE / "seeds" / "seed_manifest.csv"
V2_MANIFEST = PHASE / "graphs" / "prospective_graph_manifest_v2.csv"
V2_MANIFEST_HASH = PHASE / "graphs" / "prospective_graph_manifest_v2.sha256"
V2_REJECTIONS = PHASE / "graphs" / "prospective_graph_manifest_v2_rejections.csv"
V2_SEED_MANIFEST = PHASE / "seeds" / "seed_manifest_v2.csv"
V2_SEED_MANIFEST_HASH = PHASE / "seeds" / "seed_manifest_v2.sha256"
MASTER_MANIFEST = ROOT / "data" / "graphs" / "master_graph_manifest.csv"

V1_MANIFEST_SHA256 = "95e29cddaff28f52b509f869244190aff300015609843851fa0625a3028aac79"
V1_SEED_MANIFEST_SHA256 = "18117171a3e74f31a3a319010bcfea894b3a2ee42e8e28daa4d4999c4f93c68b"
G1_HASH = "9272b9e70d021c9276c409901ac43e3e626d6ae8063bf78e3f0b3c4467dad560"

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


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical_edges(graph: nx.Graph) -> list[tuple[int, int]]:
    return sorted(
        (min(int(u), int(v)), max(int(u), int(v)))
        for u, v in graph.edges()
    )


def edge_list_text(edges: list[tuple[int, int]]) -> str:
    return ";".join(f"{u}-{v}" for u, v in edges)


def graph_hash(num_nodes: int, edges: list[tuple[int, int]]) -> str:
    payload = (
        f"nqcomp2027-maxcut-graph-v1|n={int(num_nodes)}"
        f"|edges={edge_list_text(edges)}"
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def read_csv_rows(path: Path) -> tuple[list[str], list[dict]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        return list(reader.fieldnames or []), list(reader)


def main() -> int:
    failures: list[str] = []

    def check(condition: bool, message: str) -> None:
        if not condition:
            failures.append(message)

    check(sha256_file(V1_MANIFEST) == V1_MANIFEST_SHA256, "v1 manifest hash changed")
    check(
        sha256_file(V1_SEED_MANIFEST) == V1_SEED_MANIFEST_SHA256,
        "v1 seed manifest hash changed",
    )
    check(V2_MANIFEST.exists(), "v2 manifest missing")
    if failures:
        for failure in failures:
            print(f"FAIL {failure}")
        return 1

    v1_fields, v1_rows = read_csv_rows(V1_MANIFEST)
    v2_fields, v2_rows = read_csv_rows(V2_MANIFEST)
    check(v2_fields == v1_fields, "v2 manifest columns differ from v1")
    check(len(v2_rows) == 30, "v2 manifest must have 30 rows")
    ids = [row["graph_id"] for row in v2_rows]
    check(ids == ["G0131"] + [f"G{i:04d}" for i in range(102, 131)], "v2 graph ID order")
    check("G0101" not in ids, "G0101 must not be in v2 manifest")
    check(len(set(ids)) == 30, "v2 graph IDs must be unique")

    v1_by_id = {row["graph_id"]: row for row in v1_rows}
    v2_by_id = {row["graph_id"]: row for row in v2_rows}
    v1_struct_fields = [
        field for field in v1_fields
        if field not in {"population_version", "manifest_status"}
    ]
    for graph_id in [f"G{i:04d}" for i in range(102, 131)]:
        for field in v1_struct_fields:
            check(
                v2_by_id[graph_id][field] == v1_by_id[graph_id][field],
                f"retained graph {graph_id} field {field} changed",
            )
        check(
            v2_by_id[graph_id]["population_version"] == "phase3c-prospective-30-v2",
            f"{graph_id} population_version",
        )
        check(
            v2_by_id[graph_id]["manifest_status"] in {"PROPOSED", "APPROVED"},
            f"{graph_id} manifest_status",
        )

    split_counts = {
        split: sum(row["split"] == split for row in v2_rows)
        for split in ("familiar", "shifted")
    }
    check(split_counts == {"familiar": 20, "shifted": 10}, "v2 split counts")

    g131 = v2_by_id["G0131"]
    check(g131["split"] == "familiar", "G0131 split")
    check(g131["family"] == "erdos_renyi", "G0131 family")
    check(int(g131["num_nodes"]) == 10, "G0131 node count")
    check(abs(float(g131["probability"]) - 0.35) < 1e-12, "G0131 probability")
    check(g131["degree"] == "", "G0131 degree must be empty")
    check(g131["generator"] == "nqcomp2027.generate_graph", "G0131 generator")
    check(
        g131["hash_scheme"] == "nqcomp2027-maxcut-graph-v1",
        "G0131 hash scheme",
    )
    check(g131["is_connected"] == "True", "G0131 connected flag")
    check(g131["duplicate_edges"] == "0", "G0131 duplicate_edges")
    check(
        g131["generator_version"] == f"networkx-{nx.__version__}",
        "G0131 generator version",
    )

    edges = [
        tuple(int(x) for x in token.split("-"))
        for token in g131["edge_list"].split(";")
        if token.strip()
    ]
    edges = sorted((min(u, v), max(u, v)) for u, v in edges)
    check(edges == sorted(set(edges)), "G0131 duplicate edges")
    recomputed_hash = graph_hash(10, edges)
    check(recomputed_hash == g131["graph_hash"], "G0131 graph hash mismatch")
    check(int(g131["num_edges"]) == len(edges), "G0131 edge count mismatch")

    graph = nx.Graph()
    graph.add_nodes_from(range(10))
    graph.add_edges_from(edges)
    check(nx.is_connected(graph), "G0131 graph is disconnected")
    degrees = [degree for _, degree in graph.degree()]
    check(int(g131["degree_min"]) == min(degrees), "G0131 degree_min")
    check(int(g131["degree_max"]) == max(degrees), "G0131 degree_max")
    check(
        abs(float(g131["degree_mean"]) - sum(degrees) / len(degrees)) < 1e-12,
        "G0131 degree_mean",
    )
    check(
        abs(float(g131["density"]) - nx.density(graph)) < 1e-12,
        "G0131 density",
    )

    seed = int(g131["graph_seed"])
    check(31000 <= seed < 32000, "G0131 seed outside search range")
    generated = nx.gnp_random_graph(10, 0.35, seed=seed)
    generated = nx.convert_node_labels_to_integers(generated, ordering="sorted")
    check(
        graph_hash(
            generated.number_of_nodes(), canonical_edges(generated)
        ) == g131["graph_hash"],
        "G0131 seed does not regenerate the graph hash",
    )
    check("edge_list" in g131, "G0131 edge_list missing")

    # Historical and v1 duplicate comparison.
    taken: dict[str, str] = {}
    master = pd.read_csv(MASTER_MANIFEST)
    for row in master.itertuples():
        family = str(row.graph_family)
        nodes = int(row.num_nodes)
        row_seed = int(row.graph_seed)
        if family == "erdos_renyi":
            g = nx.gnp_random_graph(nodes, 0.35, seed=row_seed)
        else:
            g = nx.random_regular_graph(4, nodes, seed=row_seed)
        g = nx.convert_node_labels_to_integers(g, ordering="sorted")
        taken[graph_hash(g.number_of_nodes(), canonical_edges(g))] = str(row.graph_id)
    check(len(taken) == 100, "historical hash count")
    v1_hashes = {row["graph_hash"]: row["graph_id"] for row in v1_rows}
    taken.update(v1_hashes)
    for row in v2_rows:
        row_hash = row["graph_hash"]
        if row["graph_id"] == "G0131":
            check(
                row_hash not in taken,
                f"G0131 duplicates {taken.get(row_hash)}",
            )
            check(row_hash != G1_HASH, "G0131 equals excluded G0101 hash")
        taken[row_hash] = row["graph_id"]

    v2_unique_hashes = {row["graph_hash"] for row in v2_rows}
    check(len(v2_unique_hashes) == 30, "v2 structural hashes must be unique")

    # Rejection record checks.
    check(V2_REJECTIONS.exists(), "v2 rejection record missing")
    if V2_REJECTIONS.exists():
        rej_fields, rej_rows = read_csv_rows(V2_REJECTIONS)
        check(rej_fields == REJECTION_COLUMNS, "rejection record columns")
        check(len(rej_rows) == seed - 31000 + 1, "rejection record attempt count")
        for index, row in enumerate(rej_rows):
            expected_seed = 31000 + index
            check(
                int(row["attempt_index"]) == index + 1,
                f"attempt index at seed {expected_seed}",
            )
            check(
                int(row["graph_seed"]) == expected_seed,
                f"seed sequence at {expected_seed}",
            )
            check(row["graph_id"] == "G0131", "rejection graph_id")
            if row["decision"] == "accepted":
                check(index == len(rej_rows) - 1, "only final attempt accepted")
                check(int(row["graph_seed"]) == seed, "accepted seed mismatch")
                check(
                    row["graph_hash"] == g131["graph_hash"],
                    "accepted hash mismatch",
                )
                check(row["rejection_reason"] == "", "accepted reason")
            else:
                check(row["decision"] == "rejected", "decision value")
                check(
                    row["rejection_reason"] in {
                        "disconnected", "structural_duplicate"
                    },
                    "rejection reason value",
                )
        check(
            sum(row["decision"] == "accepted" for row in rej_rows) == 1,
            "exactly one accepted seed required",
        )

    # Manifest hash file.
    check(V2_MANIFEST_HASH.exists(), "v2 manifest .sha256 missing")
    if V2_MANIFEST_HASH.exists():
        expected = V2_MANIFEST_HASH.read_text(encoding="utf-8").strip().split()[0]
        check(expected == sha256_file(V2_MANIFEST), "v2 manifest .sha256 mismatch")

    # Seed manifest checks.
    check(V2_SEED_MANIFEST.exists(), "v2 seed manifest missing")
    if V2_SEED_MANIFEST.exists():
        _, seed_rows = read_csv_rows(V2_SEED_MANIFEST)
        check(len(seed_rows) == 90, "v2 seed manifest must have 90 rows")
        seed_graph_ids = {row["graph_id"] for row in seed_rows}
        check(seed_graph_ids == set(ids), "v2 seed graph IDs")
        check("G0101" not in seed_graph_ids, "G0101 in v2 seed manifest")
        for row in seed_rows:
            check(
                row["graph_hash"] == v2_by_id[row["graph_id"]]["graph_hash"],
                f"seed graph hash for {row['graph_id']}",
            )
            check(
                row["used_on"] == "phase3c-prospective-30-v2",
                f"seed used_on for {row['graph_id']}",
            )
            check(
                int(row["qaoa_seed"]) in {1000, 1001, 1002},
                "seed qaoa_seed value",
            )
        g131_rows = [row for row in seed_rows if row["graph_id"] == "G0131"]
        check(len(g131_rows) == 3, "G0131 must have 3 seed rows")
        for row in g131_rows:
            check(
                row["graph_seed_block"] == f"31000-{seed}",
                "G0131 seed block",
            )
        check(
            V2_SEED_MANIFEST_HASH.exists(),
            "v2 seed manifest .sha256 missing",
        )
        if V2_SEED_MANIFEST_HASH.exists():
            expected = (
                V2_SEED_MANIFEST_HASH.read_text(encoding="utf-8")
                .strip().split()[0]
            )
            check(
                expected == sha256_file(V2_SEED_MANIFEST),
                "v2 seed manifest .sha256 mismatch",
            )

    # Presence of approved exclusion record.
    exclusion_json = PHASE / "incident_closure" / "G0101_EXCLUSION_RECORD.json"
    check(exclusion_json.exists(), "G0101 exclusion JSON missing")
    if exclusion_json.exists():
        exclusion = json.loads(exclusion_json.read_text(encoding="utf-8"))
        check(
            exclusion.get("excluded_graph_id") == "G0101",
            "exclusion record graph id",
        )
        check(
            exclusion.get("replacement_graph_id") == "G0131",
            "exclusion record replacement id",
        )
        check(
            exclusion.get("permanent_exclusion") is True,
            "exclusion record permanent flag",
        )

    for failure in failures:
        print(f"FAIL {failure}")
    print(
        f"manifest v2 verification: {len(failures)} failure(s); "
        f"G0131 seed={seed}; hash={g131['graph_hash']}"
    )
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
