"""Verify the closure v2 checksum manifest and artifact manifest."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PHASE = ROOT / "docs" / "revision" / "phase3c"
CHECKSUMS = PHASE / "CHECKSUMS_V2.sha256"
ARTIFACTS = PHASE / "ARTIFACT_MANIFEST_V2.json"


def canonical_sha(path: Path) -> str:
    digest = hashlib.sha256()
    pending_cr = False
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(1024 * 1024)
            if not chunk:
                break
            if pending_cr:
                chunk = b"\r" + chunk
                pending_cr = False
            if chunk.endswith(b"\r"):
                chunk = chunk[:-1]
                pending_cr = True
            chunk = chunk.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
            digest.update(chunk)
    if pending_cr:
        digest.update(b"\n")
    return digest.hexdigest()


def main() -> int:
    failures: list[str] = []
    entries = 0
    if not CHECKSUMS.exists():
        print("FAIL checksum manifest is missing")
        return 1
    for number, line in enumerate(
        CHECKSUMS.read_text(encoding="utf-8").splitlines(), start=1
    ):
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 2:
            failures.append(f"line {number}: malformed entry")
            continue
        digest, relative = parts
        if relative == "docs/revision/phase3c/CHECKSUMS_V2.sha256":
            failures.append("manifest lists itself")
            continue
        target = ROOT / relative
        if not target.exists():
            failures.append(f"missing file: {relative}")
            continue
        if canonical_sha(target) != digest:
            failures.append(f"digest mismatch: {relative}")
        entries += 1

    artifacts = 0
    if not ARTIFACTS.exists():
        failures.append("artifact manifest is missing")
    else:
        manifest = json.loads(ARTIFACTS.read_text(encoding="utf-8"))
        for group in manifest.get("artifacts", {}).values():
            if not isinstance(group, list):
                continue
            for entry in group:
                artifacts += 1
                target = ROOT / entry["path"]
                if not target.exists():
                    failures.append(f"missing artifact: {entry['path']}")
                elif canonical_sha(target) != entry["sha256"]:
                    failures.append(f"artifact digest mismatch: {entry['path']}")
    for failure in failures:
        print(f"FAIL {failure}")
    print(
        f"{entries}/{entries} v2 package entries verified; "
        f"{artifacts} artifacts checked; {len(failures)} failure(s)"
    )
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
