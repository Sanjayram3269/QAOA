"""Build the incident-closure v2 review Git bundle and ZIP package.

The ZIP contains every tracked file at HEAD plus the v1 and v2 freeze
artifacts. Timestamps are fixed so repeated builds of the same tree are
byte-identical.

Usage:
    python scripts/build_closure_v2_package.py --bundle PATH --zip PATH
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

BRANCH = "feature/phase3c9-incident-closure-v2"
FREEZE_DIRS = [Path("data/ml/freeze"), Path("data/ml/freeze_v2")]
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
SKIP_PARTS = {"__pycache__", ".pytest_cache"}


def tracked_files() -> list[str]:
    completed = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
    )
    return [line for line in completed.stdout.splitlines() if line.strip()]


def frozen_files() -> list[str]:
    paths: list[str] = []
    for freeze_dir in FREEZE_DIRS:
        base = ROOT / freeze_dir
        if not base.exists():
            continue
        for path in sorted(base.rglob("*")):
            if path.is_file() and not (SKIP_PARTS & set(path.parts)):
                paths.append(path.relative_to(ROOT).as_posix())
    return paths


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--zip", type=Path, required=True)
    args = parser.parse_args()

    status = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    if status:
        print("Refusing to build from a dirty tree:")
        print(status)
        return 1

    args.bundle.parent.mkdir(parents=True, exist_ok=True)
    args.zip.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "git",
            "-c",
            "pack.threads=1",
            "bundle",
            "create",
            str(args.bundle),
            BRANCH,
        ],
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
