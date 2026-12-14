"""Minimal prospective QAOA execution orchestration.

This module orchestrates existing components (evaluation, QAOA engine,
prospective writer, adapter validation). It does not duplicate QAOA logic.
It refuses to run without an explicit authorization reference.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping

import pandas as pd

from src.configurations import CONFIGURATIONS, CONFIG_BY_ID
from src.evaluation import evaluate_graph, evaluate_noisy_graph
from src.prospective import (
    ATTEMPT_COLUMNS,
    MAX_ATTEMPTS,
    REPLICATE_INDEX,
    SEEDS,
    validate_attempts,
)
from src.prospective_writer import (
    CONFIG_IDS,
    NOISE_CONDITIONS,
    PROTECTED_PATH_SEGMENTS,
    PROTECTED_ROOTS,
    build_execution_records,
    ensure_output_isolation,
    run_id_for,
    write_prospective_execution,
)
from src.provenance import collect_provenance, DATASET_VERSION, graph_hash as compute_graph_hash
from src.reproducibility import DEFAULT_MASTER_SEED


class AuthorizationError(PermissionError):
    """Raised when prospective execution is not explicitly authorized."""


class RunnerError(RuntimeError):
    """Raised for runner-level failures."""


class GraphIntegrityError(RunnerError):
    """Raised when a graph fails integrity verification."""


class PersistenceError(RunnerError):
    """Raised when an execution record cannot be persisted."""


MANIFEST_SCHEMA_VERSION = "1.0"
DEFAULT_AUTH_ENV = "NQCOMP_PROSPECTIVE_EXECUTION_AUTHORIZED"


def require_authorization(
    authorization_ref: str | Path | None,
    *,
    env_var: str = DEFAULT_AUTH_ENV,
) -> dict[str, Any]:
    """Require explicit authorization before any prospective execution.

    Dry-run mode must not call this function.
    """
    if os.environ.get(env_var) not in {"1", "true", "TRUE", "yes", "YES"}:
        raise AuthorizationError(
            f"Prospective execution requires {env_var}=1 in the environment."
        )
    if authorization_ref is None:
        raise AuthorizationError("An authorization reference is required.")
    path = Path(authorization_ref)
    if not path.is_file():
        raise AuthorizationError(
            f"Authorization reference not found: {path}"
        )
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        raise AuthorizationError("Authorization reference is empty.")
    return {
        "authorization_ref": str(path.resolve()),
        "authorization_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "authorized_at_utc": datetime.now(timezone.utc).isoformat(),
    }


def is_protected_path(path: str | Path, repo_root: str | Path | None = None) -> bool:
    """Reuse writer protection rules."""
    root = Path(repo_root).resolve() if repo_root is not None else Path.cwd().resolve()
    target = Path(path)
    try:
        rel = target.resolve().relative_to(root).as_posix()
    except ValueError:
        rel = target.as_posix()
    if "data/prospective" in rel or rel == "data/prospective":
        return True
    for seg in PROTECTED_PATH_SEGMENTS:
        if rel == seg or rel.startswith(seg + "/"):
            return True
    for protected in PROTECTED_ROOTS:
        if rel == protected or rel.startswith(protected + "/"):
            return True
    return False


def verify_graph_integrity(graph, manifest_row: Any) -> dict[str, Any]:
    """Verify a generated graph against its frozen manifest row.

    Checks graph id (via manifest row), node count, edge list and graph hash.
    Raises GraphIntegrityError on any mismatch. Returns evidence dict.
    """
    gid = str(manifest_row["graph_id"])
    expected_nodes = int(manifest_row["num_nodes"])
    expected_hash = str(manifest_row["graph_hash"])
    edge_list_str = str(manifest_row["edge_list"])

    expected_edges = []
    for part in edge_list_str.split(";"):
        part = part.strip()
        if not part:
            continue
        u_str, v_str = part.split("-")
        u, v = int(u_str), int(v_str)
        expected_edges.append((min(u, v), max(u, v)))
    expected_edges_sorted = sorted(expected_edges)

    actual_nodes = int(graph.number_of_nodes())
    actual_edges_sorted = sorted(
        (min(int(u), int(v)), max(int(u), int(v))) for u, v in graph.edges()
    )
    edge_text = ";".join(f"{u}-{v}" for u, v in actual_edges_sorted)
    payload = f"nqcomp2027-maxcut-graph-v1|n={actual_nodes}|edges={edge_text}"
    actual_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()

    errors = []
    if actual_nodes != expected_nodes:
        errors.append(
            f"node count mismatch: actual {actual_nodes} != expected {expected_nodes}"
        )
    if actual_edges_sorted != expected_edges_sorted:
        errors.append("edge list mismatch")
    if actual_hash != expected_hash:
        errors.append(
            f"graph hash mismatch: actual {actual_hash} != expected {expected_hash}"
        )
    if errors:
        raise GraphIntegrityError(
            f"Graph integrity verification failed for {gid}: " + "; ".join(errors)
        )
    return {
        "graph_id": gid,
        "verified": True,
        "node_count": actual_nodes,
        "edge_count": len(actual_edges_sorted),
        "graph_hash": actual_hash,
    }


def _cell_key(graph_id: str, config_id: str, noise: str, seed: int) -> tuple:
    return (str(graph_id), str(config_id), str(noise), int(seed))


def completed_cells(attempts: pd.DataFrame | None) -> set[tuple]:
    if attempts is None or attempts.empty:
        return set()
    cells = set()
    for row in attempts.itertuples():
        cells.add(_cell_key(row.graph_id, row.config_id, row.noise_condition, int(row.qaoa_seed)))
    return cells


def expected_cells(graph_ids: list[str]) -> set[tuple]:
    cells = set()
    for gid in graph_ids:
        for cfg in CONFIG_IDS:
            for noise in NOISE_CONDITIONS:
                for seed in SEEDS:
                    cells.add(_cell_key(gid, cfg, noise, int(seed)))
    return cells


def raw_to_attempts(
    raw: pd.DataFrame,
    *,
    graph_hash_map: dict[str, str],
    attempt_order: int = 1,
) -> pd.DataFrame:
    """Convert raw QAOA results into the prospective attempt schema."""
    if raw is None or raw.empty:
        raise RunnerError("No raw results to convert.")
    frame = raw.copy()
    frame["graph_hash"] = frame["graph_id"].astype(str).map(graph_hash_map)
    frame["qaoa_seed"] = frame["run_seed"].astype(int)
    frame["replicate_index"] = frame["qaoa_seed"].map(REPLICATE_INDEX)
    frame["run_id"] = [
        run_id_for(
            graph_id=str(r.graph_id),
            config_id=str(r.config_id),
            noise_condition=str(r.noise_condition),
            qaoa_seed=int(r.run_seed),
            attempt_order=attempt_order,
        )
        for r in frame.itertuples()
    ]
    frame["attempt_order"] = int(attempt_order)
    frame["success"] = (frame["run_status"].astype(str) == "success").astype(int)
    out = pd.DataFrame(
        {
            "dataset_version": frame["dataset_version"].astype(str),
            "graph_id": frame["graph_id"].astype(str),
            "graph_hash": frame["graph_hash"].astype(str),
            "config_id": frame["config_id"].astype(str),
            "noise_condition": frame["noise_condition"].astype(str),
            "qaoa_seed": frame["qaoa_seed"].astype(int),
            "replicate_index": frame["replicate_index"].astype(int),
            "run_id": frame["run_id"].astype(str),
            "attempt_order": frame["attempt_order"].astype(int),
            "run_status": frame["run_status"].astype(str),
            "success": frame["success"].astype(int),
            "expected_approximation_ratio": frame["expected_approximation_ratio"],
        }
    )
    graph_ids = sorted(set(out["graph_id"].astype(str)))
    graph_hashes = {gid: str(graph_hash_map[gid]) for gid in graph_ids}
    return validate_attempts(out, graph_ids=graph_ids, graph_hashes=graph_hashes)


def load_attempts(path: Path) -> pd.DataFrame | None:
    if not path.exists():
        return None
    try:
        return pd.read_csv(path)
    except Exception:
        return None


def save_attempts(path: Path, frame: pd.DataFrame) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, lineterminator="\n")


def merge_attempts(existing: pd.DataFrame | None, new: pd.DataFrame) -> pd.DataFrame:
    if existing is None or existing.empty:
        combined = new.copy()
    else:
        combined = pd.concat([existing, new], ignore_index=True)
    if combined.empty:
        return combined
    combined = combined.drop_duplicates(subset=["run_id"], keep="last")
    return combined.sort_values(
        ["graph_id", "config_id", "noise_condition", "qaoa_seed", "attempt_order"],
        kind="mergesort",
    ).reset_index(drop=True)


def backup_file(source: Path, backup_dir: Path) -> Path:
    backup_dir.mkdir(parents=True, exist_ok=True)
    target = backup_dir / source.name
    target.write_bytes(source.read_bytes())
    sidecar = backup_dir / (source.name + ".sha256")
    sidecar.write_text(hashlib.sha256(source.read_bytes()).hexdigest() + "\n", encoding="utf-8")
    return target


def verify_backup(source: Path, backup: Path) -> bool:
    if not source.exists() or not backup.exists():
        return False
    sidecar = backup.parent / (backup.name + ".sha256")
    if not sidecar.exists():
        return False
    expected = sidecar.read_text(encoding="utf-8").strip()
    actual = hashlib.sha256(backup.read_bytes()).hexdigest()
    if expected != actual:
        return False
    return hashlib.sha256(source.read_bytes()).hexdigest() == hashlib.sha256(backup.read_bytes()).hexdigest()


def build_manifest(
    *,
    output_dir: Path,
    graph_manifest_path: Path,
    seed_manifest_path: Path | None,
    authorization: dict[str, Any] | None,
    dry_run: bool,
) -> dict[str, Any]:
    prov = collect_provenance()
    import pandas as pd

    graph_manifest = pd.read_csv(graph_manifest_path)
    config_hash_input = json.dumps(
        [{"config_id": c.config_id, "depth": c.depth, "optimizer": c.optimizer, "shots": c.shots} for c in CONFIGURATIONS],
        sort_keys=True,
    )
    config_hash = hashlib.sha256(config_hash_input.encode("utf-8")).hexdigest()
    graph_spec_hash = hashlib.sha256(graph_manifest.to_csv(index=False).encode("utf-8")).hexdigest()
    seed_manifest_hash = None
    if seed_manifest_path is not None and Path(seed_manifest_path).exists():
        sm = pd.read_csv(seed_manifest_path)
        seed_manifest_hash = hashlib.sha256(sm.to_csv(index=False).encode("utf-8")).hexdigest()

    manifest = {
        "manifest_schema_version": MANIFEST_SCHEMA_VERSION,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "dry_run": bool(dry_run),
        "git_commit": prov.get("code_commit"),
        "source_tree_hash": prov.get("source_tree_hash"),
        "dataset_version": DATASET_VERSION,
        "config_registry": [
            {"config_id": c.config_id, "depth": c.depth, "optimizer": c.optimizer, "shots": c.shots}
            for c in CONFIGURATIONS
        ],
        "config_hash": config_hash,
        "graph_manifest_path": str(graph_manifest_path),
        "graph_manifest_sha256": hashlib.sha256(Path(graph_manifest_path).read_bytes()).hexdigest(),
        "graph_spec_hash": graph_spec_hash,
        "graph_count": int(graph_manifest["graph_id"].nunique()),
        "seed_manifest_path": str(seed_manifest_path) if seed_manifest_path else None,
        "seed_manifest_hash": seed_manifest_hash,
        "seeds": list(SEEDS),
        "noise_conditions": list(NOISE_CONDITIONS),
        "optimizer_settings": {
            "max_circuit_executions": 80,
            "master_seed": DEFAULT_MASTER_SEED,
        },
        "shot_settings": sorted({c.shots for c in CONFIGURATIONS}),
        "dependencies": prov.get("package_versions", {}),
        "backend": {
            "backend_name": prov.get("backend_name"),
            "device": prov.get("device"),
            "execution_platform": prov.get("execution_platform"),
        },
        "execution_scope": {
            "graphs": int(graph_manifest["graph_id"].nunique()),
            "configs": len(CONFIGURATIONS),
            "noises": len(NOISE_CONDITIONS),
            "seeds": len(SEEDS),
            "expected_attempts": int(graph_manifest["graph_id"].nunique()) * len(CONFIGURATIONS) * len(NOISE_CONDITIONS) * len(SEEDS),
        },
        "output_location": str(output_dir),
        "governance_authorization": authorization,
        "retry_policy_status": "PENDING_D31",
    }
    return manifest


def run_prospective(
    *,
    graph_manifest_path: str | Path,
    seed_manifest_path: str | Path | None = None,
    output_dir: str | Path,
    dry_run: bool = True,
    authorization_ref: str | Path | None = None,
    resume: bool = True,
    repo_root: str | Path | None = None,
    executor: Callable[[str, Any], Any] | None = None,
    backup_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Orchestrate prospective execution.

    dry_run=True produces planned identity records only (no QAOA outcomes).
    dry_run=False requires authorization and runs QAOA through existing
    evaluation functions.
    """
    graph_manifest_path = Path(graph_manifest_path)
    seed_manifest_path = Path(seed_manifest_path) if seed_manifest_path else None
    output_dir = Path(output_dir)
    repo_root = Path(repo_root).resolve() if repo_root is not None else Path.cwd().resolve()

    if is_protected_path(output_dir, repo_root):
        raise RunnerError(f"Output path is protected: {output_dir}")
    ensure_output_isolation(output_dir, repo_root)

    authorization = None
    if not dry_run:
        authorization = require_authorization(authorization_ref)

    output_dir.mkdir(parents=True, exist_ok=True)

    # Dry run: planned records only, no QAOA outcomes.
    if dry_run:
        result = write_prospective_execution(
            output_dir,
            graph_manifest_path=graph_manifest_path,
            seed_manifest_path=seed_manifest_path,
            execution_status="planned",
            force=False,
            repo_root=repo_root,
        )
        manifest = build_manifest(
            output_dir=output_dir,
            graph_manifest_path=graph_manifest_path,
            seed_manifest_path=seed_manifest_path,
            authorization=authorization,
            dry_run=True,
        )
        manifest_path = output_dir / "execution_manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return {
            "dry_run": True,
            "record_count": result.record_count,
            "output_dir": str(output_dir),
            "manifest_path": str(manifest_path),
        }

    # Authorized execution path.
    import pandas as pd
    from src.graph_generation import GraphSpec, generate_graph
    from src.ledger import ExecutionLedger, append_ledger_csv

    graph_manifest = pd.read_csv(graph_manifest_path)
    graph_hash_map = dict(
        zip(graph_manifest["graph_id"].astype(str), graph_manifest["graph_hash"].astype(str))
    )
    graph_ids = list(graph_manifest["graph_id"].astype(str))

    attempts_path = output_dir / "attempts.csv"
    ledger_path = output_dir / "execution_ledger.csv"

    existing_attempts = load_attempts(attempts_path) if resume else None
    done = completed_cells(existing_attempts)

    attempts_out = existing_attempts

    existing_ledger_df = None
    if resume and ledger_path.exists():
        try:
            existing_ledger_df = pd.read_csv(ledger_path)
        except Exception:
            existing_ledger_df = None

    ledger = ExecutionLedger(provenance=collect_provenance())

    verified_graphs: list[dict[str, Any]] = []

    for gid in graph_ids:
        graph_row = graph_manifest[graph_manifest["graph_id"].astype(str) == gid].iloc[0]
        family = str(graph_row["family"])
        num_nodes = int(graph_row["num_nodes"])
        graph_seed = int(graph_row["graph_seed"])
        if family == "erdos_renyi":
            prob = float(graph_row.get("probability", 0.35))
            spec = GraphSpec(graph_id=gid, family=family, num_nodes=num_nodes, seed=graph_seed, probability=prob, degree=None)
        else:
            degree = int(graph_row.get("degree", 3))
            spec = GraphSpec(graph_id=gid, family=family, num_nodes=num_nodes, seed=graph_seed, probability=None, degree=degree)
        graph = generate_graph(spec)

        # Graph integrity verification before any engine invocation.
        evidence = verify_graph_integrity(graph, graph_row)
        verified_graphs.append(evidence)

        # Skip graph if all cells already present.
        graph_cells = {c for c in expected_cells([gid])}
        if graph_cells.issubset(done):
            continue

        # Attempt 1
        n0_raw_1 = evaluate_graph(
            graph=graph,
            graph_id=gid,
            graph_family=family,
            graph_seed=graph_seed,
            noise_condition="N0",
            run_seeds=SEEDS,
            max_circuit_executions=80,
            master_seed=DEFAULT_MASTER_SEED,
            ledger=ledger,
            attempt_order=1,
        )
        n0_attempts_1 = raw_to_attempts(n0_raw_1, graph_hash_map=graph_hash_map, attempt_order=1)

        n1_raw_1 = evaluate_noisy_graph(
            graph=graph,
            graph_id=gid,
            graph_family=family,
            graph_seed=graph_seed,
            noise_condition="N1",
            n0_results=n0_raw_1,
            run_seeds=SEEDS,
            max_circuit_executions=80,
            master_seed=DEFAULT_MASTER_SEED,
            ledger=ledger,
            parent_run_id=None,
            attempt_order=1,
        )
        n1_attempts_1 = raw_to_attempts(n1_raw_1, graph_hash_map=graph_hash_map, attempt_order=1)

        n2_raw_1 = evaluate_noisy_graph(
            graph=graph,
            graph_id=gid,
            graph_family=family,
            graph_seed=graph_seed,
            noise_condition="N2",
            n0_results=n0_raw_1,
            run_seeds=SEEDS,
            max_circuit_executions=80,
            master_seed=DEFAULT_MASTER_SEED,
            ledger=ledger,
            parent_run_id=None,
            attempt_order=1,
        )
        n2_attempts_1 = raw_to_attempts(n2_raw_1, graph_hash_map=graph_hash_map, attempt_order=1)

        new_attempts_1 = pd.concat(
            [n0_attempts_1, n1_attempts_1, n2_attempts_1], ignore_index=True
        )

        # Identify failed cells from attempt 1.
        failed_cells = set()
        if "success" in new_attempts_1.columns:
            for row in new_attempts_1.itertuples():
                if int(row.success) == 0:
                    failed_cells.add(
                        (str(row.graph_id), str(row.config_id), str(row.noise_condition), int(row.qaoa_seed))
                    )

        # Retry pass: attempt 2 for failed cells only.
        retry_attempts_list = []
        if failed_cells:
            n0_raw_2 = evaluate_graph(
                graph=graph,
                graph_id=gid,
                graph_family=family,
                graph_seed=graph_seed,
                noise_condition="N0",
                run_seeds=SEEDS,
                max_circuit_executions=80,
                master_seed=DEFAULT_MASTER_SEED,
                ledger=ledger,
                attempt_order=2,
            )
            n0_attempts_2 = raw_to_attempts(n0_raw_2, graph_hash_map=graph_hash_map, attempt_order=2)
            n0_attempts_2 = n0_attempts_2[
                n0_attempts_2.apply(
                    lambda r: (str(r.graph_id), str(r.config_id), str(r.noise_condition), int(r.qaoa_seed)) in failed_cells,
                    axis=1,
                )
            ]
            retry_attempts_list.append(n0_attempts_2)

            n1_raw_2 = evaluate_noisy_graph(
                graph=graph,
                graph_id=gid,
                graph_family=family,
                graph_seed=graph_seed,
                noise_condition="N1",
                n0_results=n0_raw_1,
                run_seeds=SEEDS,
                max_circuit_executions=80,
                master_seed=DEFAULT_MASTER_SEED,
                ledger=ledger,
                parent_run_id=None,
                attempt_order=2,
            )
            n1_attempts_2 = raw_to_attempts(n1_raw_2, graph_hash_map=graph_hash_map, attempt_order=2)
            n1_attempts_2 = n1_attempts_2[
                n1_attempts_2.apply(
                    lambda r: (str(r.graph_id), str(r.config_id), str(r.noise_condition), int(r.qaoa_seed)) in failed_cells,
                    axis=1,
                )
            ]
            retry_attempts_list.append(n1_attempts_2)

            n2_raw_2 = evaluate_noisy_graph(
                graph=graph,
                graph_id=gid,
                graph_family=family,
                graph_seed=graph_seed,
                noise_condition="N2",
                n0_results=n0_raw_1,
                run_seeds=SEEDS,
                max_circuit_executions=80,
                master_seed=DEFAULT_MASTER_SEED,
                ledger=ledger,
                parent_run_id=None,
                attempt_order=2,
            )
            n2_attempts_2 = raw_to_attempts(n2_raw_2, graph_hash_map=graph_hash_map, attempt_order=2)
            n2_attempts_2 = n2_attempts_2[
                n2_attempts_2.apply(
                    lambda r: (str(r.graph_id), str(r.config_id), str(r.noise_condition), int(r.qaoa_seed)) in failed_cells,
                    axis=1,
                )
            ]
            retry_attempts_list.append(n2_attempts_2)

        new_attempts = new_attempts_1
        if retry_attempts_list:
            retry_df = pd.concat(retry_attempts_list, ignore_index=True)
            if not retry_df.empty:
                new_attempts = pd.concat([new_attempts, retry_df], ignore_index=True)

        attempts_out = merge_attempts(attempts_out, new_attempts)
        save_attempts(attempts_path, attempts_out)
        done = completed_cells(attempts_out)

        # Backup after graph completion.
        if backup_dir is not None:
            backup_file(attempts_path, Path(backup_dir))

    # Identity records (planned; no outcome claims).
    write_prospective_execution(
        output_dir,
        graph_manifest_path=graph_manifest_path,
        seed_manifest_path=seed_manifest_path,
        execution_status="planned",
        force=True,
        repo_root=repo_root,
    )

    # Persist ledger.
    new_ledger_df = ledger.as_dataframe()
    if existing_ledger_df is not None and not existing_ledger_df.empty:
        combined_ledger = pd.concat([existing_ledger_df, new_ledger_df], ignore_index=True)
        combined_ledger = combined_ledger.drop_duplicates(
            subset=["run_id", "execution_index"], keep="last"
        )
    else:
        combined_ledger = new_ledger_df
    combined_ledger.to_csv(ledger_path, index=False, lineterminator="\n")

    # Graph integrity evidence.
    try:
        (output_dir / "graph_verification.json").write_text(
            json.dumps(verified_graphs, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    except Exception as exc:
        raise PersistenceError(f"Failed to persist graph verification: {exc}")

    manifest = build_manifest(
        output_dir=output_dir,
        graph_manifest_path=graph_manifest_path,
        seed_manifest_path=seed_manifest_path,
        authorization=authorization,
        dry_run=False,
    )
    manifest["verified_graphs"] = verified_graphs
    manifest_path = output_dir / "execution_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    return {
        "dry_run": False,
        "attempt_count": int(len(attempts_out)) if attempts_out is not None else 0,
        "output_dir": str(output_dir),
        "manifest_path": str(manifest_path),
        "authorization": authorization,
    }
