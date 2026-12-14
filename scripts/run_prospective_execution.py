"""Entry point for the prospective QAOA execution runner.

Dry-run is the default. Authorized execution requires an explicit
authorization reference and environment flag.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
import sys

sys.path.insert(0, str(ROOT))

from src.prospective_runner import run_prospective  # noqa: E402

MANIFEST = ROOT / "docs" / "revision" / "phase3c" / "graphs" / "prospective_graph_manifest.csv"
SEED_MANIFEST = ROOT / "docs" / "revision" / "phase3c" / "seeds" / "seed_manifest.csv"
DEFAULT_OUTPUT = ROOT / "outputs" / "prospective_execution"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph-manifest", type=Path, default=MANIFEST)
    parser.add_argument("--seed-manifest", type=Path, default=SEED_MANIFEST)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--dry-run", action="store_true", default=True)
    parser.add_argument("--execute", action="store_true", help="Run authorized execution (requires authorization).")
    parser.add_argument("--authorization-ref", type=Path, default=None)
    parser.add_argument("--no-resume", action="store_true")
    parser.add_argument("--backup-dir", type=Path, default=None)
    args = parser.parse_args(argv)

    dry_run = not args.execute
    result = run_prospective(
        graph_manifest_path=args.graph_manifest,
        seed_manifest_path=args.seed_manifest,
        output_dir=args.output,
        dry_run=dry_run,
        authorization_ref=args.authorization_ref,
        resume=not args.no_resume,
        backup_dir=args.backup_dir,
    )
    print(json.dumps({k: str(v) for k, v in result.items()}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
