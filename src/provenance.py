"""Provenance capture for the NQComp 2027 QAOA experiments.

Every run in this project uses the Aer simulator. This module records
that fact. It never reports hardware execution.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Mapping

import networkx as nx

from .configurations import CONFIGURATIONS
from .noise import NOISE_CONDITIONS

REPO_ROOT = Path(__file__).resolve().parents[1]

PROVENANCE_SCHEMA_VERSION = "2.0"

# Source paths that define the implementation state. Data and paper
# outputs are excluded on purpose.
SOURCE_DIRECTORIES = ("src", "scripts", "tests", "config")
SOURCE_FILES = ("requirements.txt",)

EXECUTION_PLATFORM = "simulator"
SIMULATOR_BACKEND_NAME = "aer_simulator"

# Methods used by src.qaoa._make_simulator().
SIMULATOR_METHODS = {
    "N0": "statevector",
    "N1": "automatic",
    "N2": "automatic",
}

DATASET_VERSION = "nqcomp-2027-v1"


def lf_normalise_bytes(data: bytes) -> bytes:
    """Normalise CRLF and standalone CR line endings to LF.

    The canonical package digest is the SHA-256 of these normalised bytes.
    Normalisation is used only for digest calculation; distributed file bytes
    are never rewritten by this function.
    """
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def canonical_sha256_bytes(data: bytes) -> str:
    """Return the canonical (LF-normalised) SHA-256 of a byte string."""
    return hashlib.sha256(lf_normalise_bytes(data)).hexdigest()


def canonical_sha256_file(path: str | Path) -> str:
    """Return the canonical (LF-normalised) SHA-256 of a file."""
    return canonical_sha256_bytes(Path(path).read_bytes())

PACKAGE_NAMES = (
    "numpy",
    "networkx",
    "scipy",
    "pandas",
    "qiskit",
    "qiskit-aer",
)


def package_version(name: str) -> str:
    """Return an installed package version, or 'unknown'."""
    try:
        return version(name)
    except PackageNotFoundError:
        return "unknown"


def package_versions() -> dict[str, str]:
    """Return the versions of the packages that affect the results."""
    return {name: package_version(name) for name in PACKAGE_NAMES}


def current_git_commit(repo_root: str | Path | None = None) -> str:
    """Return the current Git commit hash, or 'unknown' outside Git."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT

    try:
        completed = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return "unknown"

    if completed.returncode != 0:
        return "unknown"

    commit = completed.stdout.strip()

    if len(commit) != 40 or any(c not in "0123456789abcdef" for c in commit):
        return "unknown"

    return commit


def working_tree_is_clean(
    repo_root: str | Path | None = None,
) -> bool | None:
    """Return True for a clean tree, False for a dirty tree, else None."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT

    try:
        completed = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None

    if completed.returncode != 0:
        return None

    return not completed.stdout.strip()


def _source_paths(repo_root: Path) -> list[str] | None:
    """Return the tracked and untracked source files of a Git tree."""
    try:
        completed = subprocess.run(
            [
                "git",
                "ls-files",
                "-z",
                "--cached",
                "--others",
                "--exclude-standard",
            ],
            cwd=str(repo_root),
            capture_output=True,
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None

    if completed.returncode != 0:
        return None

    entries = completed.stdout.decode(
        "utf-8", "surrogateescape"
    ).split("\0")

    relevant: set[str] = set()

    for entry in entries:
        if not entry:
            continue

        path = entry.replace("\\", "/")

        if path in SOURCE_FILES:
            relevant.add(path)
        elif any(
            path.startswith(f"{directory}/")
            for directory in SOURCE_DIRECTORIES
        ):
            relevant.add(path)

    return sorted(relevant)


def source_tree_hash(repo_root: str | Path | None = None) -> str:
    """Hash the exact working source state of the repository.

    The hash covers tracked and untracked source files, so it changes
    for both committed changes and uncommitted edits. Line endings are
    normalised to LF so a Windows checkout gives the same hash as a
    POSIX checkout of the same content.
    """
    root = Path(repo_root) if repo_root is not None else REPO_ROOT

    paths = _source_paths(root)

    if paths is None:
        return "unknown"

    digest = hashlib.sha256()

    for relative_path in paths:
        digest.update(relative_path.encode("utf-8"))
        digest.update(b"\0")

        file_path = root / relative_path

        if not file_path.is_file():
            # A tracked but deleted file still changes the source state.
            digest.update(b"<missing>")
            digest.update(b"\0")
            continue

        content = lf_normalise_bytes(file_path.read_bytes())
        digest.update(hashlib.sha256(content).digest())
        digest.update(b"\0")

    return digest.hexdigest()


def source_revision(
    commit: str,
    clean: bool | None,
    tree_hash: str,
) -> str:
    """Return a label that never hides uncommitted source changes."""
    if commit == "unknown":
        return "unknown"

    if clean is None:
        return commit

    if clean:
        return commit

    suffix = tree_hash[:12] if tree_hash != "unknown" else "dirty"
    return f"{commit}-dirty-{suffix}"


def graph_hash(graph: nx.Graph) -> str:
    """Return a stable SHA-256 hash of a graph's structure."""
    payload = json.dumps(
        {
            "num_nodes": graph.number_of_nodes(),
            "edges": sorted(
                (int(u), int(v)) for u, v in graph.edges()
            ),
        },
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def circuit_hash(circuit) -> str:
    """Return a stable SHA-256 hash of a circuit.

    Qiskit 2 removed ``QuantumCircuit.qasm()``, so the hash uses the
    OpenQASM 3 exporter and falls back to the circuit data text.
    """
    try:
        from qiskit import qasm3

        text = qasm3.dumps(circuit)
    except Exception:
        text = repr(circuit.data)

    # Windows tools can add carriage returns. Hash the logical text only.
    normalised = text.replace("\r\n", "\n").replace("\r", "\n")
    return hashlib.sha256(normalised.encode("utf-8")).hexdigest()


def experiment_config_hash() -> str:
    """Return a stable hash of the configuration and noise definitions."""
    payload = {
        "dataset_version": DATASET_VERSION,
        "configurations": [
            {
                "config_id": config.config_id,
                "depth": config.depth,
                "optimizer": config.optimizer,
                "shots": config.shots,
            }
            for config in CONFIGURATIONS
        ],
        "noise_conditions": {
            key: {
                "single_qubit_error": condition.single_qubit_error,
                "two_qubit_error": condition.two_qubit_error,
                "readout_error": condition.readout_error,
            }
            for key, condition in NOISE_CONDITIONS.items()
        },
    }
    encoded = json.dumps(payload, sort_keys=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def configured_device() -> str:
    """Return the configured Aer device, defaulting to CPU."""
    device = os.getenv("QAOA_DEVICE", "CPU").upper()
    if device not in {"CPU", "GPU"}:
        raise ValueError("QAOA_DEVICE must be CPU or GPU")
    return device


def describe_simulator(noise_condition: str, device: str) -> dict[str, str]:
    """Return the backend, method and device of a noise condition."""
    if noise_condition not in SIMULATOR_METHODS:
        raise ValueError(f"Unknown noise condition: {noise_condition}")

    return {
        "backend_name": SIMULATOR_BACKEND_NAME,
        "simulator_method": SIMULATOR_METHODS[noise_condition],
        "device": str(device).upper(),
    }


def collect_provenance(
    *,
    master_seed: int | None = None,
    repo_root: str | Path | None = None,
) -> dict:
    """Return a provenance record for the current environment.

    The record separates the Git commit from the exact working source
    state. An uncommitted tree is never described as the bare commit.
    """
    versions = package_versions()
    commit = current_git_commit(repo_root)
    clean = working_tree_is_clean(repo_root)
    tree_hash = source_tree_hash(repo_root)

    return {
        "provenance_schema_version": PROVENANCE_SCHEMA_VERSION,
        "code_commit": commit,
        "working_tree_clean": clean,
        "source_tree_hash": tree_hash,
        "source_revision": source_revision(commit, clean, tree_hash),
        "python_version": platform.python_version(),
        "numpy_version": versions["numpy"],
        "networkx_version": versions["networkx"],
        "scipy_version": versions["scipy"],
        "pandas_version": versions["pandas"],
        "qiskit_version": versions["qiskit"],
        "qiskit_aer_version": versions["qiskit-aer"],
        "backend_name": SIMULATOR_BACKEND_NAME,
        "simulator_methods": dict(SIMULATOR_METHODS),
        "device": configured_device(),
        "execution_platform": EXECUTION_PLATFORM,
        "experiment_config_hash": experiment_config_hash(),
        "package_versions": versions,
        "master_seed": None if master_seed is None else int(master_seed),
    }


def save_provenance(record: Mapping, path: str | Path) -> None:
    """Write a provenance record to a JSON file."""
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(dict(record), indent=2, sort_keys=True),
        encoding="utf-8",
    )
