"""Verify the canonical checksum manifest and the artifact manifest.

Usage:
    python docs/revision/phase3c/tools/verify_checksums.py

Uses the sole canonical digest rule: SHA-256 of LF-normalised bytes.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from src.provenance import canonical_sha256_file

PHASE = ROOT / "docs" / "revision" / "phase3c"
MANIFEST = PHASE / "CHECKSUMS.sha256"
ARTIFACTS = PHASE / "ARTIFACT_MANIFEST.json"


def main() -> int:
    failures: list[str] = []
    entries = 0

    if not MANIFEST.exists():
        print("FAIL checksum manifest is missing")
        return 1

    for number, line in enumerate(
        MANIFEST.read_text(encoding="utf-8").splitlines(), start=1
    ):
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 2:
            failures.append(f"line {number}: malformed entry")
            continue
        digest, relative = parts
        if relative == "docs/revision/phase3c/CHECKSUMS.sha256":
            failures.append("manifest lists itself")
            continue
        target = ROOT / relative
        if not target.exists():
            failures.append(f"missing file: {relative}")
            continue
        actual = canonical_sha256_file(target)
        if actual != digest:
            failures.append(f"digest mismatch: {relative}")
        entries += 1

    artifacts = 0
    if ARTIFACTS.exists():
        manifest = json.loads(ARTIFACTS.read_text(encoding="utf-8"))
        for group in manifest.get("artifacts", {}).values():
            if not isinstance(group, list):
                continue
            for entry in group:
                artifacts += 1
                target = ROOT / entry["path"]
                if not target.exists():
                    failures.append(f"missing artifact: {entry['path']}")
                elif canonical_sha256_file(target) != entry["sha256"]:
                    failures.append(f"artifact digest mismatch: {entry['path']}")
    else:
        failures.append("artifact manifest is missing")

    for failure in failures:
        print(f"FAIL {failure}")
    print(
        f"{entries}/{entries} package entries verified; "
        f"{artifacts} artifacts checked; {len(failures)} failure(s)"
    )
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
