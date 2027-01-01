"""Refresh only the explicitly named entries in the release manifest."""
import hashlib
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
manifest = root / "SHA256SUMS.txt"
lines = manifest.read_text(encoding="utf-8").splitlines()
entries = {line[66:]: i for i, line in enumerate(lines)}
if not sys.argv[1:]:
    sys.exit("Usage: python3 tests/update_hashes.py index.html media/family.css")
for name in sys.argv[1:]:
    if name not in entries:
        sys.exit(f"Not a release file: {name}")
    digest = hashlib.sha256((root / name).read_bytes()).hexdigest()
    lines[entries[name]] = f"{digest}  {name}"
manifest.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
