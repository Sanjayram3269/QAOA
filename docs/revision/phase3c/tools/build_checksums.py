"""Write CHECKSUMS.sha256 for the Phase 3C package.

The checksum file lists every package file except itself and the generated
verification result, whose content changes each time the verifier runs.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from src.provenance import canonical_sha256_file

PHASE = ROOT / "docs" / "revision" / "phase3c"
OUTPUT = PHASE / "CHECKSUMS.sha256"
# The manifest never lists itself: a self-referential checksum is mutable and
# cannot be verified. Every other package file is listed, including the
# deterministic protocol-verification result.
SKIP = {OUTPUT.resolve()}

lines = []
for path in sorted(PHASE.rglob("*")):
    if not path.is_file() or path.resolve() in SKIP:
        continue
    if "__pycache__" in path.parts:
        continue
    digest = canonical_sha256_file(path)
    minutes = path.relative_to(ROOT).as_posix()
    lines.append(f"{digest}  {minutes}")

OUTPUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print(f"wrote {len(lines)} entries")
