"""Build, smoke-test and package a native release; never include expense data."""
import argparse
import os
import platform
import re
import shutil
import subprocess
import sys
import sysconfig
import tarfile
import tempfile
import zipfile
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
OUT = ROOT / "release"


def run(*args, **kwargs):
    subprocess.run([str(x) for x in args], cwd=ROOT, check=True, **kwargs)


def target():
    machine = platform.machine().lower()
    arch = {"amd64": "x64", "x86_64": "x64", "aarch64": "arm64", "arm64": "arm64"}.get(machine)
    if not arch:
        raise RuntimeError(f"Unsupported CPU: {machine}")
    system = {"win32": "windows", "darwin": "macos", "linux": "linux"}.get(sys.platform)
    if system not in ("windows", "linux", "macos"):
        raise RuntimeError(f"Unsupported OS: {sys.platform}")
    return f"{system}-{arch}"


def collect_notices(dest):
    dest.mkdir()
    candidates = [Path(sys.base_prefix) / "LICENSE.txt", Path(sys.base_prefix) / "LICENSE",
                  Path(sysconfig.get_path("stdlib")) / "LICENSE.txt",
                  Path(sysconfig.get_path("stdlib")) / "LICENSE"]
    for path in candidates:
        if path.is_file():
            shutil.copyfile(path, dest / "Python-LICENSE.txt")
            break
    import tkinter
    interp = tkinter.Tcl()
    tcl = Path(interp.eval("info library"))
    for base in [tcl, tcl.parent, tcl.parent / "tk8.6", tcl.parent / "tk9.0",
                 Path(sys.base_prefix) / "tcl", Path("/usr/share/doc/tcl8.6"),
                 Path("/usr/share/doc/tk8.6")]:
        if base.is_dir():
            for path in base.glob("*"):
                if path.is_file() and (path.name.lower().startswith("license") or path.name == "copyright"):
                    shutil.copyfile(path, dest / f"{base.name}-{path.name}")
    for name in ("pyinstaller", "pyinstaller-hooks-contrib", "altgraph", "packaging", "setuptools", "pefile", "pywin32-ctypes", "macholib"):
        try:
            dist = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            continue
        for i, file in enumerate(dist.files or []):
            if any(word in file.name.lower() for word in ("license", "copying", "notice")):
                path = Path(dist.locate_file(file))
                if path.is_file():
                    shutil.copyfile(path, dest / f"{name}-{i}-{path.name}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected-target")
    parser.add_argument("--skip-smoke", action="store_true", help="Local builds only; CI never skips smoke tests")
    args = parser.parse_args()
    actual = target()
    if args.expected_target and args.expected_target != actual:
        raise SystemExit(f"Expected {args.expected_target}, got {actual}")
    version = (ROOT / "VERSION").read_text().strip()
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise SystemExit("VERSION must contain X.Y.Z")
    run(sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", ROOT / "ExpenseTracker.spec")
    mac = sys.platform == "darwin"
    binary = DIST / ("ExpenseTracker.app" if mac else "ExpenseTracker.exe" if sys.platform == "win32" else "ExpenseTracker")
    launch = binary / "Contents/MacOS/ExpenseTracker" if mac else binary
    if not launch.is_file():
        raise RuntimeError(f"Missing executable: {launch}")
    if mac:
        archs = subprocess.check_output(["lipo", "-archs", str(launch)], text=True).split()
        expected = "arm64" if actual.endswith("arm64") else "x86_64"
        if archs != [expected]:
            raise RuntimeError(f"Unexpected Mach-O architecture: {archs}")
    if not args.skip_smoke:
        command = [str(launch), "--smoke-test"]
        if sys.platform == "linux" and not os.environ.get("DISPLAY"):
            command = ["xvfb-run", "-a", *command]
        run(*command, timeout=120)
    OUT.mkdir(exist_ok=True)
    name = f"Euro-Expense-Tracker-v{version}-{actual}"
    with tempfile.TemporaryDirectory() as temp:
        stage = Path(temp) / name
        stage.mkdir()
        for doc in ("LICENSE", "THIRD_PARTY_NOTICES.md", "README.md", "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md", "PRIVACY.md"):
            shutil.copy2(ROOT / doc, stage / doc)
        shutil.copytree(ROOT / "docs", stage / "docs")
        shutil.copytree(ROOT / "assets", stage / "assets")
        collect_notices(stage / "third-party-licenses")
        if mac:
            # ditto preserves app bundle symlinks, executable permissions and metadata.
            run("ditto", str(binary), str(stage / binary.name))
            run("ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", stage, OUT / (name + ".zip"))
        elif sys.platform == "win32":
            shutil.copy2(binary, stage / binary.name)
            with zipfile.ZipFile(OUT / (name + ".zip"), "w", zipfile.ZIP_DEFLATED) as z:
                for path in sorted(stage.rglob("*")):
                    if path.is_file():
                        z.write(path, path.relative_to(stage.parent))
        else:
            shutil.copy2(binary, stage / binary.name)
            with tarfile.open(OUT / (name + ".tar.gz"), "w:gz") as tar:
                tar.add(stage, arcname=name)
    print(f"Release package ready: {name}")


if __name__ == "__main__":
    main()
