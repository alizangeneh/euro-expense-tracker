import os
import re
from pathlib import Path

version = (Path(__file__).resolve().parents[1] / "VERSION").read_text().strip()
if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
    raise SystemExit("Invalid VERSION; use X.Y.Z")
ref = os.environ.get("GITHUB_REF", "")
if ref.startswith("refs/tags/") and ref != f"refs/tags/v{version}":
    raise SystemExit(f"Tag {ref} does not match VERSION {version}")
print(f"Version verified: {version}")
