"""Check release asset names, minimal archive layout and SHA-256 integrity."""
import hashlib
import sys
import tarfile
import zipfile
from pathlib import Path, PurePosixPath


COMMON = {"LICENSE", "THIRD_PARTY_NOTICES.md", "START_HERE.txt", "third-party-licenses"}


def verify_archive(path):
    is_tar = path.name.endswith(".tar.gz")
    root = path.name[:-7] if is_tar else path.stem
    mac = "-macos-" in root
    binary = "ExpenseTracker.app" if mac else "ExpenseTracker" if is_tar else "ExpenseTracker.exe"
    if is_tar:
        with tarfile.open(path, "r:gz") as archive:
            entries = [(member.name, member.isfile()) for member in archive]
    else:
        with zipfile.ZipFile(path) as archive:
            entries = [(member.filename, not member.is_dir()) for member in archive.infolist()]
    top = set()
    files = set()
    for name, regular in entries:
        parts = PurePosixPath(name).parts
        if mac and parts and parts[0] == "__MACOSX":
            continue  # Apple's ditto resource metadata, not end-user documents.
        if not parts or parts[0] != root or ".." in parts:
            raise ValueError(f"Unexpected archive path in {path.name}: {name}")
        if len(parts) > 1:
            top.add(parts[1])
            if regular:
                files.add("/".join(parts[1:]))
    expected = COMMON | {binary}
    if top != expected:
        raise ValueError(f"Invalid layout in {path.name}: missing {expected-top}; unexpected {top-expected}")
    required_files = {"LICENSE", "THIRD_PARTY_NOTICES.md", "START_HERE.txt",
                      binary + "/Contents/MacOS/ExpenseTracker" if mac else binary}
    if not required_files <= files:
        raise ValueError(f"Missing required files in {path.name}: {required_files-files}")
    if not any(name.startswith("third-party-licenses/") for name in files):
        raise ValueError(f"Missing runtime license files in {path.name}")


def main():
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
        verify_archive(path)
        h = hashlib.sha256()
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        lines.append(f"{h.hexdigest()}  {name}")
    (folder / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
