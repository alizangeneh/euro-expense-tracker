import hashlib
import sys
from pathlib import Path

folder = Path(sys.argv[1])
version = (Path(__file__).resolve().parents[1] / "VERSION").read_text().strip()
base = f"Euro-Expense-Tracker-v{version}-"
expected = {base + suffix for suffix in ("windows-x64.zip", "linux-x64.tar.gz", "macos-x64.zip", "macos-arm64.zip")}
files = {p.name for p in folder.iterdir() if p.is_file()}
if files != expected:
    raise SystemExit(f"Missing: {expected-files}; unexpected: {files-expected}")
lines = []
for name in sorted(expected):
    path = folder / name
    if not path.stat().st_size:
        raise SystemExit(f"Empty release asset: {name}")
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    lines.append(f"{h.hexdigest()}  {name}")
(folder / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="ascii")
