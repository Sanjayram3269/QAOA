"""Phase 3C.7 entry point for the prospective execution writer.

This script writes planned prospective execution identity records. It does not
execute QAOA and does not access any holdout outcome.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
import sys

sys.path.insert(0, str(ROOT))

from src.prospective_writer import (  # noqa: E402
    SEEDS,
    write_prospective_execution,
)
from src.provenance import collect_provenance  # noqa: E402

MANIFEST = ROOT / "docs" / "revision" / "phase3c" / "graphs" / "prospective_graph_manifest.csv"
SEED_MANIFEST = ROOT / "docs" / "revision" / "phase3c" / "seeds" / "seed_manifest.csv"
DEFAULT_OUTPUT = ROOT / "outputs" / "prospective_execution"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph-manifest", type=Path, default=MANIFEST)
    parser.add_argument("--seed-manifest", type=Path, default=SEED_MANIFEST)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--smoke",
        action="store_true",
        help="Run a non-holdout interface smoke test on 2 graphs only.",
    )
    parser.add_argument("--n-graphs", type=int, default=None)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)

    graph_manifest = args.graph_manifest
    if args.smoke:
        # Build a tiny manifest subset in a temp file to avoid touching real data.
        import pandas as pd
        import tempfile

        full = pd.read_csv(graph_manifest).head(2)
        tmpdir = Path(tempfile.mkdtemp(prefix="phase3c7_smoke_"))
        subset_path = tmpdir / "graph_manifest_subset.csv"
        full.to_csv(subset_path, index=False, lineterminator="\n")
        graph_manifest = subset_path
        if args.output == DEFAULT_OUTPUT:
            args.output = tmpdir / "smoke_output"

    n_graphs = args.n_graphs
    if n_graphs is not None:
        import pandas as pd

        full = pd.read_csv(graph_manifest).head(n_graphs)
        tmpdir = Path(args.output).parent / "_subset"
        tmpdir.mkdir(parents=True, exist_ok=True)
        subset_path = tmpdir / "graph_manifest_subset.csv"
        full.to_csv(subset_path, index=False, lineterminator="\n")
        graph_manifest = subset_path

    result = write_prospective_execution(
        args.output,
        graph_manifest_path=graph_manifest,
        seed_manifest_path=args.seed_manifest if args.seed_manifest.exists() else None,
        force=args.force,
    )
    print(f"Wrote {result.record_count} execution records to {result.output_dir}")
    print(json.dumps({k: str(v) for k, v in result.paths.items()}, indent=2))
    if args.smoke:
        print("SMOKE OK (non-holdout interface)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
