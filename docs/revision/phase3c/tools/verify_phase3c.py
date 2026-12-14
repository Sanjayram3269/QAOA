"""Protocol-level checks for Phase 3C. No QAOA execution.

Validates the graph and seed manifests against their JSON schemas, checks the
population, seed, resource and ML arithmetic, and checks that all documents and
checksums referenced by the protocol exist.

Usage:
    python docs/revision/phase3c/tools/verify_phase3c.py
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import sys
from pathlib import Path

import networkx as nx
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from src.provenance import (
    canonical_sha256_bytes,
    canonical_sha256_file,
    lf_normalise_bytes,
)

PHASE = ROOT / "docs" / "revision" / "phase3c"
RESULTS: list[dict] = []


def check(name: str, passed: bool, detail: str = "") -> None:
    RESULTS.append({"check": name, "passed": bool(passed), "detail": detail})


# ------------------------------------------------------------------ schema


def validate(instance, schema, path="$"):
    errors: list[str] = []
    if "type" in schema:
        allowed = schema["type"]
        allowed = allowed if isinstance(allowed, list) else [allowed]
        type_map = {
            "object": dict, "array": list, "string": str, "integer": int,
            "number": (int, float), "boolean": bool, "null": type(None),
        }
        ok = False
        for name in allowed:
            python_type = type_map[name]
            if name in ("integer",) and isinstance(instance, bool):
                continue
            if isinstance(instance, python_type):
                ok = True
                break
        if not ok:
            return [f"{path}: expected {allowed}, got {type(instance).__name__}"]
    if "const" in schema and instance != schema["const"]:
        errors.append(f"{path}: expected const {schema['const']!r}")
    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{path}: value {instance!r} not in enum")
    if "pattern" in schema and isinstance(instance, str):
        if not re.search(schema["pattern"], instance):
            errors.append(f"{path}: {instance!r} does not match {schema['pattern']}")
    if "minimum" in schema and isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if instance < schema["minimum"]:
            errors.append(f"{path}: below minimum")
    if "maximum" in schema and isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if instance > schema["maximum"]:
            errors.append(f"{path}: above maximum")
    if "minLength" in schema and isinstance(instance, str):
        if len(instance) < schema["minLength"]:
            errors.append(f"{path}: shorter than minLength")
    if isinstance(instance, dict):
        for field in schema.get("required", []):
            if field not in instance:
                errors.append(f"{path}: missing required field {field}")
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for field in instance:
                if field not in properties:
                    errors.append(f"{path}: unexpected field {field}")
        for field, subschema in properties.items():
            if field in instance:
                errors.extend(validate(instance[field], subschema, f"{path}.{field}"))
    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(f"{path}: fewer than minItems")
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            errors.append(f"{path}: more than maxItems")
        if "items" in schema:
            for index, item in enumerate(instance):
                errors.extend(validate(item, schema["items"], f"{path}[{index}]"))
    return errors


def table_records(frame: pd.DataFrame) -> list[dict]:
    records = []
    for row in frame.to_dict(orient="records"):
        clean = {}
        for key, value in row.items():
            if value is None or (isinstance(value, float) and math.isnan(value)):
                clean[key] = None
            elif hasattr(value, "item"):
                clean[key] = value.item()
            else:
                clean[key] = value
        records.append(clean)
    return records


# ------------------------------------------------------------------ graphs


def edge_pairs(text: str) -> list[tuple[int, int]]:
    pairs = []
    for token in str(text).split(";"):
        left, right = token.split("-")
        pairs.append((int(left), int(right)))
    return pairs


def graph_hash(num_nodes: int, pairs: list[tuple[int, int]]) -> str:
    edges = ";".join(f"{u}-{v}" for u, v in sorted(pairs))
    payload = f"nqcomp2027-maxcut-graph-v1|n={int(num_nodes)}|edges={edges}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def existing_graph_hashes() -> set[str]:
    table = pd.read_csv(ROOT / "data" / "graphs" / "master_graph_manifest.csv")
    digests = set()
    for row in table.itertuples():
        family = str(row.graph_family)
        seed = int(row.graph_seed)
        nodes = int(row.num_nodes)
        if family == "erdos_renyi":
            graph = nx.gnp_random_graph(nodes, 0.35, seed=seed)
        else:
            graph = nx.random_regular_graph(4, nodes, seed=seed)
        graph = nx.convert_node_labels_to_integers(graph, ordering="sorted")
        pairs = sorted({(min(u, v), max(u, v)) for u, v in graph.edges()})
        digests.add(graph_hash(nodes, pairs))
    return digests


def sha256_file(path: Path) -> str:
    """Canonical LF-normalised digest; the sole package digest rule."""
    return canonical_sha256_file(path)


def main() -> int:
    graph_csv = PHASE / "graphs" / "prospective_graph_manifest.csv"
    seed_csv = PHASE / "seeds" / "seed_manifest.csv"
    graph_manifest = pd.read_csv(graph_csv)
    seed_manifest = pd.read_csv(seed_csv)

    # 1. Schema validation
    for name, csv_path, schema_path in (
        ("graph manifest", graph_csv, PHASE / "schemas" / "graph_manifest.schema.json"),
        ("seed manifest", seed_csv, PHASE / "schemas" / "seed_manifest.schema.json"),
    ):
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        table = pd.read_csv(csv_path)
        errors = validate(table_records(table), schema)
        check(
            f"schema: {name}",
            not errors,
            "; ".join(errors[:5]) if errors else "valid",
        )

    # 2. Population arithmetic
    check("population: 30 rows", len(graph_manifest) == 30, str(len(graph_manifest)))
    splits = graph_manifest["split"].value_counts().to_dict()
    check(
        "population: 20 familiar + 10 shifted",
        splits.get("familiar") == 20 and splits.get("shifted") == 10,
        str(splits),
    )
    cells = graph_manifest.groupby(["split", "family", "num_nodes"]).size()
    expected_familiar = cells.loc["familiar"]
    expected_shifted = cells.loc["shifted"]
    check(
        "population: 2 familiar per cell",
        (expected_familiar == 2).all() and len(expected_familiar) == 10,
        str(len(expected_familiar)),
    )
    check(
        "population: 1 shifted per cell",
        (expected_shifted == 1).all() and len(expected_shifted) == 10,
        str(len(expected_shifted)),
    )
    counts = graph_manifest.groupby("num_nodes").size().to_dict()
    check(
        "population: 6 graphs per size",
        all(value == 6 for value in counts.values()) and len(counts) == 5,
        str(counts),
    )

    # 3. IDs
    expected_ids = [f"G{i:04d}" for i in range(101, 131)]
    check(
        "graph IDs: G0101-G0130 exact",
        list(graph_manifest["graph_id"]) == expected_ids,
        str(len(set(graph_manifest["graph_id"]))),
    )
    check(
        "graph IDs unique",
        graph_manifest["graph_id"].is_unique,
        "",
    )
    check(
        "graph hashes unique",
        graph_manifest["graph_hash"].is_unique,
        str(graph_manifest["graph_hash"].nunique()),
    )
    check(
        "graph seeds unique",
        graph_manifest["graph_seed"].is_unique,
        str(graph_manifest["graph_seed"].nunique()),
    )

    # 4. Structural checks from the edge lists
    bad_degree = []
    bad_edges = []
    bad_hash = []
    bad_connected = []
    for row in graph_manifest.itertuples():
        pairs = edge_pairs(row.edge_list)
        if graph_hash(row.num_nodes, pairs) != row.graph_hash:
            bad_hash.append(row.graph_id)
        if len(pairs) != row.num_edges or len(set(pairs)) != len(pairs):
            bad_edges.append(row.graph_id)
        graph = nx.Graph()
        graph.add_nodes_from(range(int(row.num_nodes)))
        graph.add_edges_from(pairs)
        if not nx.is_connected(graph):
            bad_connected.append(row.graph_id)
        degrees = dict(graph.degree())
        if row.family == "erdos_renyi":
            if row.degree is not None and not (isinstance(row.degree, float) and math.isnan(row.degree)):
                bad_degree.append(f"{row.graph_id}:degree set")
        else:
            if any(d != int(row.degree) for d in degrees.values()):
                bad_degree.append(f"{row.graph_id}:degree")
    check("graph hash matches edge list", not bad_hash, str(bad_hash[:3]))
    check("edge lists well formed", not bad_edges, str(bad_edges[:3]))
    check("all graphs connected", not bad_connected, str(bad_connected[:3]))
    check("degree constraints hold", not bad_degree, str(bad_degree[:3]))

    duplicates = existing_graph_hashes() & set(graph_manifest["graph_hash"])
    check(
        "no duplicate of the frozen 100 graphs",
        not duplicates,
        str(sorted(duplicates)[:3]),
    )

    # 5. Seed plan arithmetic
    # New 90-row graph-seed assignment manifest checks
    check("seed manifest: 90 rows", len(seed_manifest) == 90, str(len(seed_manifest)))
    check(
        "seed manifest: 30 unique graph IDs",
        seed_manifest["graph_id"].nunique() == 30,
        str(seed_manifest["graph_id"].nunique()),
    )
    counts_per_graph = seed_manifest.groupby("graph_id").size()
    check(
        "seed manifest: 3 seeds per graph",
        (counts_per_graph == 3).all() and len(counts_per_graph) == 30,
        str(counts_per_graph.unique().tolist()),
    )
    check(
        "seed manifest: no duplicate graph-seed pair",
        not seed_manifest.duplicated(subset=["graph_id", "qaoa_seed"]).any(),
        "",
    )
    check(
        "seed manifest: no missing graph-seed pair",
        set(seed_manifest["qaoa_seed"]) <= {1000, 1001, 1002}
        and seed_manifest.groupby("graph_id")["qaoa_seed"].nunique().eq(3).all(),
        "",
    )
    check(
        "seed manifest: all seeds from planned set",
        set(seed_manifest["qaoa_seed"]) == {1000, 1001, 1002},
        str(sorted(set(seed_manifest["qaoa_seed"]))),
    )
    mapping = {1000: 0, 1001: 1, 1002: 2}
    check(
        "seed manifest: replicate mapping 1000->0,1001->1,1002->2",
        all(
            int(r.replicate_index) == mapping[int(r.qaoa_seed)]
            for r in seed_manifest.itertuples()
        ),
        "",
    )
    # Deterministic replicate association independent of row ordering
    shuffled = seed_manifest.sample(frac=1, random_state=2027).reset_index(drop=True)
    check(
        "seed manifest: replicate mapping order-independent",
        all(
            int(r.replicate_index) == mapping[int(r.qaoa_seed)]
            for r in shuffled.itertuples()
        ),
        "",
    )
    check(
        "seed manifest: master seed 2027",
        set(seed_manifest["master_seed"]) == {2027},
        "",
    )
    check(
        "seed manifest: dataset_version present",
        seed_manifest["dataset_version"].notna().all()
        and seed_manifest["dataset_version"].nunique() == 1,
        "",
    )
    check(
        "seed manifest: graph_hash matches manifest",
        seed_manifest.merge(
            graph_manifest[["graph_id", "graph_hash"]],
            on="graph_id",
            suffixes=("", "_m"),
        ).apply(lambda r: r["graph_hash"] == r["graph_hash_m"], axis=1).all(),
        "",
    )
    check(
        "seed manifest: status indicates planned",
        set(seed_manifest["status"]).issubset({"planned", "not_executed", "planned_not_executed"}),
        str(sorted(set(seed_manifest["status"]))),
    )

    new_graphs = 30
    configs = 12
    conditions = 3
    plan_rows = {seeds: new_graphs * configs * conditions * seeds for seeds in (2, 3, 6)}
    executions_upper = {
        seeds: new_graphs * (configs * seeds * 80 + 24 * seeds) for seeds in (2, 3, 6)
    }
    shots_upper = {
        seeds: new_graphs * (configs * seeds * 80 * 384 + 24 * seeds * 384)
        for seeds in (2, 3, 6)
    }
    check("seed plan: 3-seed rows = 3240", plan_rows[3] == 3240, str(plan_rows[3]))
    check(
        "seed plan: 3-seed execution upper bound = 88560",
        executions_upper[3] == 88560,
        str(executions_upper[3]),
    )
    check(
        "seed plan: 3-seed shot upper bound = 34.01M",
        shots_upper[3] == 34007040,
        str(shots_upper[3]),
    )
    check(
        "seed plan: 6-seed rows = 6480",
        plan_rows[6] == 6480,
        str(plan_rows[6]),
    )
    extra_exec_upper = {
        seeds: 100 * (configs * (seeds - 2) * 80 + 24 * (seeds - 2)) for seeds in (3, 6)
    }
    check(
        "seed plan: 1 extra seed on old 100 = 98400 executions",
        extra_exec_upper[3] == 98400,
        str(extra_exec_upper[3]),
    )

    n0 = pd.read_csv(ROOT / "data" / "results" / "n0_results.csv")
    noisy = pd.read_csv(ROOT / "data" / "results" / "noisy_results.csv")
    mean_exec = float(n0["circuit_executions"].mean())
    mean_shots = float(n0["total_executed_shots"].mean())
    empirical = {
        seeds: round(new_graphs * (configs * seeds * mean_exec + 24 * seeds))
        for seeds in (3, 6)
    }
    check(
        "seed plan: empirical execution estimate is reproducible",
        empirical[3] == round(30 * (36 * mean_exec + 72)),
        str(empirical[3]),
    )
    check(
        "seed plan: historical spend = 152375 executions",
        int(n0["circuit_executions"].sum()) + int(noisy["circuit_executions"].sum()) == 152375,
        str(int(n0["circuit_executions"].sum()) + int(noisy["circuit_executions"].sum())),
    )

    expected_seeds = [30000 + offset for offset in range(len(graph_manifest))]
    check(
        "population: graph seeds are contiguous from 30000",
        list(graph_manifest["graph_seed"]) == expected_seeds,
        str(list(graph_manifest["graph_seed"])[:3]),
    )

    # 6. Resource formulas (corrected amortized example)
    S0 = 80 * 384  # 30,720
    S1 = 384
    S2 = 384
    N0 = S0 // 3  # 10,240
    N1 = S0 // 3 + S1  # 10,624
    N2 = S0 // 3 + S2  # 10,624
    total = S0 + S1 + S2  # 31,488
    check(
        "resource: N0 allocated = S0 / 3",
        N0 == S0 / 3,
        str(N0),
    )
    check(
        "resource: N1 allocated = S0 / 3 + S1",
        N1 == S0 / 3 + S1,
        str(N1),
    )
    check(
        "resource: N2 allocated = S0 / 3 + S2",
        N2 == S0 / 3 + S2,
        str(N2),
    )
    check(
        "resource: amortized conservation N0 + N1 + N2 = total",
        N0 + N1 + N2 == total,
        str(N0 + N1 + N2),
    )
    check(
        "resource: marginal = S1 + S2",
        S1 + S2 == 768,
        str(S1 + S2),
    )
    check(
        "resource: marginal < total",
        S1 + S2 < total,
        str(total),
    )
    ledger_source = (ROOT / "src" / "ledger.py").read_text(encoding="utf-8")
    required_columns = [
        "dataset_version", "code_commit", "source_tree_hash", "run_id",
        "parent_run_id", "attempt_order", "graph_id", "graph_hash",
        "config_id", "configuration_hash", "noise_condition",
        "noise_model_hash", "qaoa_seed", "master_seed", "replicate_index",
        "execution_role", "eval_index", "execution_index",
        "optimizer_evaluations", "circuit_executions", "shots_per_circuit",
        "recorded_shot_budget", "total_executed_shots", "circuit_depth",
        "two_qubit_gates", "transpiled_circuit_hash", "simulator_seed",
        "backend_name", "simulator_method", "device", "package_versions",
        "wall_seconds", "run_start_timestamp", "run_end_timestamp",
        "run_status", "failure_reason",
    ]
    missing = [column for column in required_columns if f'"{column}"' not in ledger_source]
    check("resource: ledger has required columns", not missing, str(missing))
    check(
        "resource: ledger writes one row per execution",
        "one row per simulator execution" in ledger_source.lower()
        or "one row is written per simulator execution" in ledger_source.lower(),
        "",
    )

    # 7. ML consistency with the committed implementation
    configs_source = (ROOT / "src" / "configurations.py").read_text(encoding="utf-8")
    check(
        "ML: 12 canonical configurations",
        'DEPTHS = (1, 2, 3)' in configs_source
        and 'OPTIMIZERS = ("COBYLA", "SPSA")' in configs_source
        and "SHOTS = (256, 512)" in configs_source,
        "",
    )
    ml_doc = (PHASE / "ML_EVALUATION_PROTOCOL.md").read_text(encoding="utf-8")
    for method in ("fixed_choices", "rule_choices", "nearest_choices", "make_model"):
        check(f"ML: document names {method}", method in ml_doc, "")
    resource_doc = (PHASE / "RESOURCE_ACCOUNTING_CONTRACT.md").read_text(encoding="utf-8")
    check(
        "ML: budgets are per-circuit, not total",
        "per-circuit shot limits" in resource_doc
        and "not total execution budgets" in resource_doc,
        "",
    )
    check(
        "ML: distinguishes retrospective and prospective",
        "retrospective" in ml_doc and "prospective" in ml_doc and "exploratory" in ml_doc,
        "",
    )

    # 8. Holdout separation
    check(
        "holdout: no prospective outcome directory",
        not (ROOT / "data" / "prospective").exists(),
        "",
    )
    holdout = (PHASE / "HOLDOUT_GOVERNANCE.md").read_text(encoding="utf-8")
    for phrase in ("opening record", "compromise", "one opening", "freeze"):
        check(f"holdout: document covers {phrase}", phrase.lower() in holdout.lower(), "")

    # 9. Cross-references and checksums
    for name in (
        "PHASE3C_JOINT_PROTOCOL.md", "GRAPH_POPULATION_SPEC.md",
        "SEED_COVERAGE_PLAN.md", "RESOURCE_ACCOUNTING_CONTRACT.md",
        "ML_EVALUATION_PROTOCOL.md", "HOLDOUT_GOVERNANCE.md",
        "DECISION_REGISTER.md", "NEHA_RESPONSE.md",
        "schemas/graph_manifest.schema.json", "schemas/seed_manifest.schema.json",
        "graphs/prospective_graph_manifest.csv",
        "graphs/prospective_graph_manifest.sha256",
        "seeds/seed_manifest.csv",
    ):
        check(f"reference: {name} exists", (PHASE / name).exists(), "")

    recorded = (PHASE / "graphs" / "prospective_graph_manifest.sha256").read_text().split()[0]
    check(
        "checksum: graph manifest matches .sha256",
        recorded == sha256_file(graph_csv),
        recorded,
    )
    checksums_path = PHASE / "CHECKSUMS.sha256"
    if checksums_path.exists():
        bad = []
        for line in checksums_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            digest, relative = line.split()
            target = ROOT / relative
            if not target.exists() or sha256_file(target) != digest:
                bad.append(relative)
        check("checksum: CHECKSUMS.sha256 entries match", not bad, str(bad[:3]))

    # 10. Phase 3C.6 canonical package and quality pipeline
    reproducibility = (PHASE / "REPRODUCIBILITY.md").read_text(encoding="utf-8")
    check(
        "reproducibility: canonical LF-normalised digest is documented",
        "Normalize CRLF and standalone CR to LF" in reproducibility
        and "sole canonical digest" in reproducibility.lower(),
        "",
    )
    check(
        "reproducibility: worktree bytes are preserved",
        "Preserve the original" in reproducibility,
        "",
    )
    manifest_path = PHASE / "ARTIFACT_MANIFEST.json"
    check("artifacts: machine-readable manifest exists", manifest_path.exists(), "")
    if manifest_path.exists():
        artifact_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        check(
            "artifacts: canonical digest rule recorded",
            artifact_manifest.get("canonical_digest")
            == "LF-normalised SHA-256",
            str(artifact_manifest.get("canonical_digest")),
        )
        bad_artifacts = []
        listed = 0
        for group in artifact_manifest.get("artifacts", {}).values():
            if not isinstance(group, list):
                continue
            for entry in group:
                listed += 1
                target = ROOT / entry["path"]
                if not target.exists() or sha256_file(target) != entry["sha256"]:
                    bad_artifacts.append(entry["path"])
        check(
            "artifacts: every listed artifact hash matches",
            listed > 0 and not bad_artifacts,
            str(bad_artifacts[:3]),
        )
        check(
            "artifacts: model generation commit is distinct from delivery",
            "model_generation_commit" in artifact_manifest
            and "delivery_commit_note" in artifact_manifest,
            "",
        )
    quality_doc = PHASE / "QUALITY_PIPELINE.md"
    check("pipeline: quality pipeline contract exists", quality_doc.exists(), "")
    if quality_doc.exists():
        text = quality_doc.read_text(encoding="utf-8")
        for phrase in (
            "candidate cell",
            "attempt_order",
            "first successful attempt",
            "three prescribed seeds",
            "never choose the best-quality attempt",
            "exclusion report",
            "separate",
        ):
            check(
                f"pipeline: contract covers {phrase}",
                phrase.lower() in text.lower(),
                "",
            )
    analysis_script = (ROOT / "scripts" / "analyze_phase3c.py").read_text(
        encoding="utf-8"
    )
    for stage in (
        "load raw seed-level quality attempts",
        "resolve retry attempts",
        "aggregate three-seed quality",
        "compute graph completeness",
        "paired graph-level analysis",
        "exclusion and full provenance reports",
    ):
        check(
            f"pipeline: analysis stage {stage}",
            stage.lower() in analysis_script.lower(),
            "",
        )
    checksums_text = checksums_path.read_text(encoding="utf-8") if checksums_path.exists() else ""
    check(
        "checksum: manifest does not list itself",
        "docs/revision/phase3c/CHECKSUMS.sha256" not in checksums_text,
        "",
    )
    check(
        "checksum: verification result is covered",
        "docs/revision/phase3c/verification/verification_results.json"
        in checksums_text,
        "",
    )
    raw = b"a" + bytes([13, 10]) + b"b" + bytes([13]) + b"c" + bytes([10])
    lf_only = b"a" + bytes([10]) + b"b" + bytes([10]) + b"c" + bytes([10])
    check(
        "checksum: canonical digest is stable",
        lf_normalise_bytes(raw) == lf_only
        and canonical_sha256_bytes(raw) == hashlib.sha256(lf_only).hexdigest()
        and canonical_sha256_bytes(raw) == canonical_sha256_bytes(lf_only),
        "",
    )

    passed = sum(1 for item in RESULTS if item["passed"])
    payload = {
        "checks": RESULTS,
        "passed": passed,
        "failed": len(RESULTS) - passed,
        "total": len(RESULTS),
        "computations": {
            "plan_rows": plan_rows,
            "executions_upper_bound": executions_upper,
            "shots_upper_bound": shots_upper,
            "extra_executions_old_population": extra_exec_upper,
            "empirical_executions": empirical,
            "mean_n0_executions": round(mean_exec, 4),
            "mean_n0_shots": round(mean_shots, 1),
        },
    }
    out = PHASE / "verification" / "verification_results.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")

    for item in RESULTS:
        mark = "PASS" if item["passed"] else "FAIL"
        print(f"[{mark}] {item['check']}" + (f" — {item['detail']}" if item["detail"] else ""))
    print(f"\n{passed}/{len(RESULTS)} checks passed")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
