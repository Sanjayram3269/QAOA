"""Build the review Git bundle and the review ZIP.

The ZIP contains every tracked file at HEAD plus the untracked freeze
artifacts under data/ml/freeze/. Timestamps are fixed so repeated builds of the
same tree are byte-identical.

Usage:
    python scripts/build_phase3c_package.py [--bundle PATH] [--zip PATH]
"""

from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.provenance import canonical_sha256_file  # noqa: E402

BRANCH = "revision/nqcomp-2027"
FREEZE_DIR = Path("data/ml/freeze")
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
SKIP_PARTS = {"__pycache__", ".pytest_cache"}


def tracked_files() -> list[str]:
    completed = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
    )
    return [line for line in completed.stdout.splitlines() if line.strip()]


def frozen_files() -> list[str]:
    return [
        path.relative_to(ROOT).as_posix()
        for path in sorted((ROOT / FREEZE_DIR).rglob("*"))
        if path.is_file() and not (SKIP_PARTS & set(path.parts))
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bundle", type=Path, default=ROOT / "phase3c_review_bundle.bundle")
    parser.add_argument("--zip", type=Path, default=ROOT / "phase3c_review_package.zip")
    args = parser.parse_args()

    status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.strip()
    if status:
        print("Refusing to build from a dirty tree:")
        print(status)
        return 1

    subprocess.run(
        # One pack thread keeps the bundle bytes identical across rebuilds.
        ["git", "-c", "pack.threads=1", "bundle", "create", str(args.bundle), BRANCH],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    names = sorted(set(tracked_files()) | set(frozen_files()))
    with zipfile.ZipFile(args.zip, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in names:
            source = ROOT / name
            if not source.is_file():
                raise FileNotFoundError(name)
            info = zipfile.ZipInfo(name, date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, source.read_bytes())

    print(f"files: {len(names)}")
    for path in (args.bundle, args.zip):
        raw = hashlib.sha256(path.read_bytes()).hexdigest()
        print(f"{path.name} sha256: {raw}")
    print(f"manifest sha256: {canonical_sha256_file(ROOT / 'docs/revision/phase3c/CHECKSUMS.sha256')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
