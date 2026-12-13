"""Write CHECKSUMS.sha256 for the Phase 3C package.

The checksum file lists every package file except itself and the generated
verification result, whose content changes each time the verifier runs.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PHASE = ROOT / "docs" / "revision" / "phase3c"
OUTPUT = PHASE / "CHECKSUMS.sha256"
SKIP = {
    OUTPUT.resolve(),
    (PHASE / "verification" / "verification_results.json").resolve(),
}

lines = []
for path in sorted(PHASE.rglob("*")):
    if not path.is_file() or path.resolve() in SKIP:
        continue
    if "__pycache__" in path.parts:
        continue
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    minutes = path.relative_to(ROOT).as_posix()
    lines.append(f"{digest}  {minutes}")

OUTPUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print(f"wrote {len(lines)} entries")
