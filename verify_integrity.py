"""Check the frozen research release against its SHA-256 snapshot manifest."""
from pathlib import Path
import hashlib
root = Path(__file__).resolve().parent
manifest = root / "SHA256SUMS.txt"
n = 0
for line in manifest.read_text().splitlines():
    expected, name = line.split("  ", 1)
    path = root / name
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise SystemExit(f"FAIL: {name}")
    n += 1
print(f"PASS: {n} frozen files match SHA-256 manifest")
