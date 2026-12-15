"""Phase 3C.7 prospective execution writer and provenance integration.

This module writes *planned* prospective execution identity records. It never
executes QAOA and never reads or writes a holdout outcome. It records run
identities, attempt identities, retry slots, noise lineage (N0 parent for
N1/N2) and explicit provenance for every execution, in an isolated output
directory.

The records produced here are the scaffolding that a later, separately
approved execution step will fill with measured quality values. They contain
no quality, approximation-ratio or oracle columns.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

import pandas as pd

from .configurations import CONFIGURATIONS
from .prospective import ProspectiveValidationError
from .provenance import (
    DATASET_VERSION,
    collect_provenance,
    lf_normalise_bytes,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SEEDS: tuple[int, ...] = (1000, 1001, 1002)
REPLICATE_INDEX: dict[int, int] = {1000: 0, 1001: 1, 1002: 2}
NOISE_CONDITIONS: tuple[str, ...] = ("N0", "N1", "N2")
MAX_ATTEMPTS: int = 2

CONFIG_IDS: tuple[str, ...] = tuple(c.config_id for c in CONFIGURATIONS)

# Columns of an execution identity record. No outcome columns are allowed.
EXECUTION_RECORD_COLUMNS: tuple[str, ...] = (
    "dataset_version",
    "code_commit",
    "source_tree_hash",
    "provenance_schema_version",
    "run_id",
    "parent_run_id",
    "attempt_order",
    "attempt_id",
    "graph_id",
    "graph_hash",
    "config_id",
    "noise_condition",
    "qaoa_seed",
    "replicate_index",
    "execution_status",
    "created_utc",
)

# Cost ledger skeleton columns (measured fields stay zero until execution).
COST_SKELETON_COLUMNS: tuple[str, ...] = (
    "run_id",
    "parent_run_id",
    "attempt_order",
    "graph_id",
    "config_id",
    "noise_condition",
    "qaoa_seed",
    "replicate_index",
    "optimizer_evaluations",
    "circuit_executions",
    "shots_per_circuit",
    "recorded_shot_budget",
    "total_executed_shots",
    "wall_seconds",
    "run_status",
)

FORBIDDEN_OUTCOME_COLUMNS: frozenset[str] = frozenset(
    {
        "expected_cut",
        "best_sampled_cut",
        "exact_optimum",
        "expected_approximation_ratio",
        "mean_expected_approximation_ratio",
        "best_sampled_approximation_ratio",
        "approximation_ratio",
        "oracle_config_id",
        "oracle_quality",
        "selected_quality",
        "regret",
        "quality",
    }
)

# Paths that must never receive writer output (holdout / historical protection).
PROTECTED_PATH_SEGMENTS: tuple[str, ...] = (
    "data/prospective",  # holdout interface: never create this
)

PROTECTED_ROOTS: tuple[str, ...] = (
    "data/ml/freeze",  # frozen baseline artifacts
    "data/raw",
    "data/results",
    "results",
)


class ProspectiveWriterError(ValueError):
    """Raised when a prospective execution record violates its contract."""


# ---------------------------------------------------------------------------
# Identity helpers
# ---------------------------------------------------------------------------


def run_id_for(
    *,
    graph_id: str,
    config_id: str,
    noise_condition: str,
    qaoa_seed: int,
    attempt_order: int,
) -> str:
    """Return a deterministic, unique run id for one attempt."""
    seed = int(qaoa_seed)
    if seed not in REPLICATE_INDEX:
        raise ProspectiveWriterError(
            f"qaoa_seed outside the prescribed set: {seed}"
        )
    return (
        f"PEX-{graph_id}-{config_id}-{noise_condition}"
        f"-S{seed}-R{REPLICATE_INDEX[seed]}"
        f"-A{int(attempt_order)}"
    )


def attempt_id_for(run_id: str) -> str:
    """Return the attempt identity derived from a run id."""
    return f"ATT-{run_id}"


def parent_run_id_for(
    *,
    graph_id: str,
    config_id: str,
    noise_condition: str,
    qaoa_seed: int,
    attempt_order: int,
) -> str:
    """Return the parent (N0) run id for a noise condition.

    N0 has no parent (empty string). N1 and N2 point at the matching N0
    attempt with the same graph, config, seed and attempt_order.
    """
    if noise_condition == "N0":
        return ""
    if noise_condition not in ("N1", "N2"):
        raise ProspectiveWriterError(
            f"Unknown noise condition for lineage: {noise_condition}"
        )
    return run_id_for(
        graph_id=graph_id,
        config_id=config_id,
        noise_condition="N0",
        qaoa_seed=qaoa_seed,
        attempt_order=attempt_order,
    )


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def _require_columns(frame: pd.DataFrame, required: tuple[str, ...], what: str) -> None:
    missing = set(required) - set(frame.columns)
    if missing:
        raise ProspectiveWriterError(
            f"{what} is missing required columns: {sorted(missing)}"
        )


def validate_seeds(frame: pd.DataFrame) -> None:
    """Validate that every row uses a prescribed seed and replicate index."""
    if "qaoa_seed" not in frame.columns:
        raise ProspectiveWriterError("Missing qaoa_seed column")
    bad_seeds = set(pd.to_numeric(frame["qaoa_seed"], errors="coerce").dropna().astype(int)) - set(SEEDS)
    # also catch non-numeric
    coerced = pd.to_numeric(frame["qaoa_seed"], errors="coerce")
    if coerced.isna().any():
        raise ProspectiveWriterError("qaoa_seed contains non-numeric values")
    if bad_seeds:
        raise ProspectiveWriterError(
            f"Seed outside the prescribed set: {sorted(bad_seeds)}"
        )
    if "replicate_index" in frame.columns:
        coerced_r = pd.to_numeric(frame["replicate_index"], errors="coerce")
        if coerced_r.isna().any():
            raise ProspectiveWriterError("replicate_index contains non-numeric values")
        for row in frame.itertuples():
            seed = int(row.qaoa_seed)
            if seed not in REPLICATE_INDEX:
                continue
            if int(row.replicate_index) != REPLICATE_INDEX[seed]:
                raise ProspectiveWriterError(
                    "replicate_index does not match the prescribed seed mapping"
                )


def validate_graphs(frame: pd.DataFrame, graph_ids: list[str] | None = None) -> None:
    """Validate that every row references a known prospective graph id."""
    if "graph_id" not in frame.columns:
        raise ProspectiveWriterError("Missing graph_id column")
    if graph_ids is None:
        # validate against explicit v2 manifest loaded from docs/revision/phase3c/graphs/prospective_graph_manifest_v2.csv
        # only graph_ids present in the manifest are accepted
        # G0131 is accepted, G0101 is rejected (manifest is authoritative)
        try:
            manifest_df = pd.read_csv(
                "docs/revision/phase3c/graphs/prospective_graph_manifest_v2.csv"
            )
            graph_ids = manifest_df["graph_id"].astype(str).tolist()
        except FileNotFoundError:
            # fallback: G0101..G0130 if manifest not found
            graph_ids = [f"G{i:04d}" for i in range(101, 131)]
    unknown = set(frame["graph_id"].astype(str)) - set(graph_ids)
    if unknown:
        raise ProspectiveWriterError(
            f"Unknown graph_id values: {sorted(unknown)[:5]}"
        )


def detect_duplicate_runs(frame: pd.DataFrame) -> None:
    """Raise if any run_id is duplicated."""
    if "run_id" not in frame.columns:
        raise ProspectiveWriterError("Missing run_id column")
    if frame["run_id"].astype(str).str.strip().eq("").any():
        raise ProspectiveWriterError("Empty run_id detected")
    if frame["run_id"].duplicated().any():
        duplicated = sorted(set(frame.loc[frame["run_id"].duplicated(), "run_id"].astype(str)))
        raise ProspectiveWriterError(
            f"Duplicate run identity: {duplicated[:5]}"
        )


def validate_provenance_records(frame: pd.DataFrame) -> None:
    """Raise if any record is missing provenance fields."""
    required = ("dataset_version", "code_commit", "source_tree_hash")
    _require_columns(frame, required, "Execution record")
    for col in required:
        if frame[col].astype(str).str.strip().eq("").any() or frame[col].isna().any():
            raise ProspectiveWriterError(f"Missing provenance value in column: {col}")
        # reject placeholder unknowns where a real provenance was expected
        if (frame[col].astype(str).str.strip().str.lower() == "unknown").any():
            # allow unknown only if explicitly permitted; default: reject
            raise ProspectiveWriterError(
                f"Provenance column '{col}' contains 'unknown' values"
            )


def validate_noise_lineage(frame: pd.DataFrame) -> None:
    """Validate N0 parent references and N1/N2 -> N0 linkage."""
    _require_columns(frame, ("run_id", "parent_run_id", "noise_condition"), "Execution record")
    frame = frame.copy()
    frame["run_id"] = frame["run_id"].astype(str).str.strip()
    frame["parent_run_id"] = frame["parent_run_id"].fillna("").astype(str).str.strip()
    frame["noise_condition"] = frame["noise_condition"].astype(str).str.strip()

    known_runs = set(frame["run_id"])

    # N0 must have no parent
    n0_rows = frame[frame["noise_condition"] == "N0"]
    bad_n0 = n0_rows[n0_rows["parent_run_id"] != ""]
    if not bad_n0.empty:
        raise ProspectiveWriterError(
            f"N0 run(s) must not have a parent_run_id: {sorted(bad_n0['run_id'])[:5]}"
        )

    # N1/N2 must have a parent
    noisy = frame[frame["noise_condition"].isin(("N1", "N2"))]
    missing_parent = noisy[noisy["parent_run_id"] == ""]
    if not missing_parent.empty:
        raise ProspectiveWriterError(
            f"{sorted(missing_parent['noise_condition'].unique())} run(s) missing parent_run_id: "
            f"{sorted(missing_parent['run_id'])[:5]}"
        )

    # parent must exist and be N0 with matching identity
    # Build a lookup from run_id to row for graph/config/seed/attempt
    lookup = {row.run_id: row for row in frame.itertuples()}
    for row in noisy.itertuples():
        parent = str(row.parent_run_id)
        if parent not in known_runs:
            raise ProspectiveWriterError(
                f"{row.noise_condition} run {row.run_id} references unknown parent {parent}"
            )
        parent_row = lookup[parent]
        if str(parent_row.noise_condition) != "N0":
            raise ProspectiveWriterError(
                f"Parent run {parent} of {row.run_id} is not an N0 run"
            )
        # matching graph/config/seed/attempt
        if (
            str(parent_row.graph_id) != str(row.graph_id)
            or str(parent_row.config_id) != str(row.config_id)
            or int(parent_row.qaoa_seed) != int(row.qaoa_seed)
            or int(parent_row.attempt_order) != int(row.attempt_order)
        ):
            raise ProspectiveWriterError(
                f"Parent-N0 association mismatch for {row.run_id}: "
                f"parent {parent} does not match graph/config/seed/attempt"
            )


def validate_retry_consistency(frame: pd.DataFrame) -> None:
    """Validate attempt_order contiguity and max-attempt policy per cell."""
    _require_columns(
        frame,
        ("graph_id", "config_id", "noise_condition", "qaoa_seed", "attempt_order", "run_id"),
        "Execution record",
    )
    cell_keys = ["graph_id", "config_id", "noise_condition", "qaoa_seed"]
    attempt_keys = cell_keys + ["attempt_order"]
    if frame.duplicated(attempt_keys).any():
        dup = frame.loc[frame.duplicated(attempt_keys, keep=False), attempt_keys]
        raise ProspectiveWriterError(
            "Candidate cell has duplicate attempt_order: "
            f"{dup.head(3).to_dict('records')}"
        )
    for cell, group in frame.groupby(cell_keys, dropna=False):
        orders = sorted(int(v) for v in group["attempt_order"])
        if orders != list(range(1, len(orders) + 1)):
            raise ProspectiveWriterError(
                f"Non-contiguous attempt_order for candidate cell {cell}: {orders}"
            )
        if len(orders) > MAX_ATTEMPTS:
            raise ProspectiveWriterError(
                f"Candidate cell {cell} exceeds the one-retry limit ({MAX_ATTEMPTS})"
            )


def validate_execution_records(
    frame: pd.DataFrame,
    *,
    graph_ids: list[str] | None = None,
) -> None:
    """Full validation of a prospective execution record table."""
    if frame is None or frame.empty:
        raise ProspectiveWriterError("Execution record table is empty")
    _require_columns(frame, EXECUTION_RECORD_COLUMNS, "Execution record")
    # forbidden outcome columns must not be present
    leaked = FORBIDDEN_OUTCOME_COLUMNS & set(frame.columns)
    if leaked:
        raise ProspectiveWriterError(
            f"Execution records contain outcome-derived columns: {sorted(leaked)}"
        )
    validate_graphs(frame, graph_ids)
    validate_seeds(frame)
    detect_duplicate_runs(frame)
    validate_provenance_records(frame)
    validate_noise_lineage(frame)
    validate_retry_consistency(frame)
    # run_id must match deterministic scheme
    for row in frame.itertuples():
        expected = run_id_for(
            graph_id=str(row.graph_id),
            config_id=str(row.config_id),
            noise_condition=str(row.noise_condition),
            qaoa_seed=int(row.qaoa_seed),
            attempt_order=int(row.attempt_order),
        )
        if str(row.run_id) != expected:
            raise ProspectiveWriterError(
                f"run_id does not match deterministic scheme: {row.run_id} != {expected}"
            )
        if str(row.attempt_id) != attempt_id_for(str(row.run_id)):
            raise ProspectiveWriterError(
                f"attempt_id mismatch for run {row.run_id}"
            )
        if str(row.parent_run_id) != parent_run_id_for(
            graph_id=str(row.graph_id),
            config_id=str(row.config_id),
            noise_condition=str(row.noise_condition),
            qaoa_seed=int(row.qaoa_seed),
            attempt_order=int(row.attempt_order),
        ):
            raise ProspectiveWriterError(
                f"parent_run_id mismatch for run {row.run_id}"
            )


# ---------------------------------------------------------------------------
# Building records
# ---------------------------------------------------------------------------


def _load_graph_manifest(path: str | Path) -> pd.DataFrame:
    frame = pd.read_csv(path)
    if "graph_id" not in frame.columns or "graph_hash" not in frame.columns:
        raise ProspectiveWriterError("Graph manifest missing graph_id/graph_hash")
    return frame


def _load_seed_manifest(path: str | Path) -> pd.DataFrame:
    frame = pd.read_csv(path)
    required = {"graph_id", "graph_hash", "qaoa_seed", "replicate_index"}
    missing = required - set(frame.columns)
    if missing:
        raise ProspectiveWriterError(
            f"Seed manifest missing columns: {sorted(missing)}"
        )
    return frame


def build_execution_records(
    *,
    graph_manifest_path: str | Path,
    seed_manifest_path: str | Path | None = None,
    configs: tuple[str, ...] | None = None,
    provenance: Mapping[str, Any] | None = None,
    attempt_orders: tuple[int, ...] = (1,),
    execution_status: str = "planned",
    created_utc: str | None = None,
) -> pd.DataFrame:
    """Build a planned prospective execution record table.

    One row per (graph, config, noise, seed, attempt_order). No quality or
    outcome columns are produced.
    """
    if configs is None:
        configs = CONFIG_IDS
    graph_manifest = _load_graph_manifest(graph_manifest_path)
    graph_hash_map = dict(
        zip(graph_manifest["graph_id"].astype(str), graph_manifest["graph_hash"].astype(str))
    )
    graph_ids = list(graph_manifest["graph_id"].astype(str))

    # replicate index lookup: from seed manifest if provided, else default map
    replicate_lookup: dict[tuple[str, int], int] = {}
    if seed_manifest_path is not None:
        seed_manifest = _load_seed_manifest(seed_manifest_path)
        for row in seed_manifest.itertuples():
            replicate_lookup[(str(row.graph_id), int(row.qaoa_seed))] = int(row.replicate_index)

    if provenance is None:
        provenance = collect_provenance()
    provenance = dict(provenance)

    from datetime import datetime, timezone

    if created_utc is None:
        created_utc = datetime.now(timezone.utc).isoformat()

    rows: list[dict[str, Any]] = []
    for graph_id in graph_ids:
        graph_hash = str(graph_hash_map[graph_id])
        for config_id in configs:
            for noise in NOISE_CONDITIONS:
                for seed in SEEDS:
                    replicate_index = replicate_lookup.get(
                        (graph_id, int(seed)), REPLICATE_INDEX[int(seed)]
                    )
                    for attempt_order in attempt_orders:
                        rid = run_id_for(
                            graph_id=graph_id,
                            config_id=config_id,
                            noise_condition=noise,
                            qaoa_seed=int(seed),
                            attempt_order=int(attempt_order),
                        )
                        rows.append(
                            {
                                "dataset_version": DATASET_VERSION,
                                "code_commit": provenance.get("code_commit", "unknown"),
                                "source_tree_hash": provenance.get("source_tree_hash", "unknown"),
                                "provenance_schema_version": provenance.get(
                                    "provenance_schema_version", "2.0"
                                ),
                                "run_id": rid,
                                "parent_run_id": parent_run_id_for(
                                    graph_id=graph_id,
                                    config_id=config_id,
                                    noise_condition=noise,
                                    qaoa_seed=int(seed),
                                    attempt_order=int(attempt_order),
                                ),
                                "attempt_order": int(attempt_order),
                                "attempt_id": attempt_id_for(rid),
                                "graph_id": graph_id,
                                "graph_hash": graph_hash,
                                "config_id": config_id,
                                "noise_condition": noise,
                                "qaoa_seed": int(seed),
                                "replicate_index": int(replicate_index),
                                "execution_status": execution_status,
                                "created_utc": created_utc,
                            }
                        )

    frame = pd.DataFrame(rows, columns=list(EXECUTION_RECORD_COLUMNS))
    # deterministic sort
    frame = frame.sort_values(
        ["graph_id", "config_id", "noise_condition", "qaoa_seed", "attempt_order"],
        kind="mergesort",
    ).reset_index(drop=True)
    return frame


def build_cost_skeleton(records: pd.DataFrame) -> pd.DataFrame:
    """Build a cost-ledger skeleton (measured fields zero) from records."""
    rows: list[dict[str, Any]] = []
    for row in records.itertuples():
        rows.append(
            {
                "run_id": row.run_id,
                "parent_run_id": row.parent_run_id,
                "attempt_order": int(row.attempt_order),
                "graph_id": row.graph_id,
                "config_id": row.config_id,
                "noise_condition": row.noise_condition,
                "qaoa_seed": int(row.qaoa_seed),
                "replicate_index": int(row.replicate_index),
                "optimizer_evaluations": 0,
                "circuit_executions": 0,
                "shots_per_circuit": 0,
                "recorded_shot_budget": 0,
                "total_executed_shots": 0,
                "wall_seconds": 0.0,
                "run_status": "planned",
            }
        )
    frame = pd.DataFrame(rows, columns=list(COST_SKELETON_COLUMNS))
    frame = frame.sort_values(
        ["graph_id", "config_id", "noise_condition", "qaoa_seed", "attempt_order"],
        kind="mergesort",
    ).reset_index(drop=True)
    return frame


# ---------------------------------------------------------------------------
# Output isolation
# ---------------------------------------------------------------------------


def _is_protected(path: Path, repo_root: Path) -> bool:
    try:
        rel = path.resolve().relative_to(repo_root.resolve()).as_posix()
    except ValueError:
        # outside repo: not our concern for protected roots, but still check segments
        rel = path.as_posix()
    # holdout interface: any path containing data/prospective
    if "data/prospective" in rel or rel == "data/prospective":
        return True
    for seg in PROTECTED_PATH_SEGMENTS:
        if rel == seg or rel.startswith(seg + "/"):
            return True
    for root in PROTECTED_ROOTS:
        if rel == root or rel.startswith(root + "/"):
            return True
    return False


def ensure_output_isolation(output_dir: str | Path, repo_root: str | Path | None = None) -> Path:
    """Validate and return a safe output directory. Raises on protected paths."""
    out = Path(output_dir)
    root = Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[1]
    if _is_protected(out, root):
        raise ProspectiveWriterError(
            f"Output path is protected (holdout/historical): {out}"
        )
    return out


def write_execution_records(
    output_dir: str | Path,
    records: pd.DataFrame,
    *,
    cost_skeleton: pd.DataFrame | None = None,
    provenance: Mapping[str, Any] | None = None,
    force: bool = False,
    repo_root: str | Path | None = None,
) -> dict[str, Path]:
    """Write execution records to an isolated directory.

    Refuses to overwrite existing files unless force=True. Refuses protected
    paths. Writes deterministic CSV (LF endings) and a manifest with hashes.
    """
    out = ensure_output_isolation(output_dir, repo_root)
    out.mkdir(parents=True, exist_ok=True)

    # overwrite guard
    targets = [out / "execution_records.csv", out / "provenance_report.json", out / "execution_manifest.json"]
    if cost_skeleton is not None:
        targets.append(out / "cost_ledger_skeleton.csv")
    if not force:
        existing = [p for p in targets if p.exists()]
        if existing:
            raise ProspectiveWriterError(
                f"Refusing to overwrite existing files: {[str(p) for p in existing]}"
            )

    # validate before writing
    validate_execution_records(records)

    records_path = out / "execution_records.csv"
    records.to_csv(records_path, index=False, lineterminator="\n")

    paths: dict[str, Path] = {"execution_records": records_path}

    if cost_skeleton is not None:
        cost_path = out / "cost_ledger_skeleton.csv"
        cost_skeleton.to_csv(cost_path, index=False, lineterminator="\n")
        paths["cost_ledger_skeleton"] = cost_path

    prov = dict(provenance) if provenance is not None else None
    if prov is None:
        prov = collect_provenance()
    prov_path = out / "provenance_report.json"
    prov_path.write_text(
        json.dumps(prov, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    paths["provenance_report"] = prov_path

    # manifest with hashes
    manifest = {
        "files": {},
        "record_count": int(len(records)),
        "graph_count": int(records["graph_id"].nunique()),
        "seed_count": int(records["qaoa_seed"].nunique()),
    }
    for name, p in paths.items():
        manifest["files"][p.name] = _canonical_sha256(p)
    manifest_path = out / "execution_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    paths["execution_manifest"] = manifest_path

    return paths


def _canonical_sha256(path: Path) -> str:
    data = path.read_bytes()
    data = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return hashlib.sha256(data).hexdigest()


@dataclass
class WriteResult:
    output_dir: Path
    paths: dict[str, Path]
    record_count: int


def write_prospective_execution(
    output_dir: str | Path,
    *,
    graph_manifest_path: str | Path,
    seed_manifest_path: str | Path | None = None,
    configs: tuple[str, ...] | None = None,
    attempt_orders: tuple[int, ...] = (1,),
    execution_status: str = "planned",
    include_cost_skeleton: bool = True,
    force: bool = False,
    repo_root: str | Path | None = None,
    provenance: Mapping[str, Any] | None = None,
) -> WriteResult:
    """High-level writer: build + validate + write prospective execution records."""
    prov = dict(provenance) if provenance is not None else collect_provenance()
    records = build_execution_records(
        graph_manifest_path=graph_manifest_path,
        seed_manifest_path=seed_manifest_path,
        configs=configs,
        provenance=prov,
        attempt_orders=attempt_orders,
        execution_status=execution_status,
    )
    validate_execution_records(records)
    cost = build_cost_skeleton(records) if include_cost_skeleton else None
    paths = write_execution_records(
        output_dir,
        records,
        cost_skeleton=cost,
        provenance=prov,
        force=force,
        repo_root=repo_root,
    )
    return WriteResult(
        output_dir=Path(output_dir),
        paths=paths,
        record_count=int(len(records)),
    )
