"""Regression tests for portable distribution contents (no native build required)."""
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from scripts import build_release, check_release


class PackagingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def stage(self, name):
        stage = self.root / name
        stage.mkdir()
        def notices(dest):
            dest.mkdir()
            (dest / "Python-LICENSE.txt").write_text("Test notice")
        with patch.object(build_release, "collect_notices", side_effect=notices):
            build_release.stage_distribution_files(stage)
        return stage

    def make_archive(self, platform, extra=None):
        name = f"Euro-Expense-Tracker-v1.0.1-{platform}"
        stage = self.stage(name)
        if platform.startswith("macos"):
            binary = stage / "ExpenseTracker.app/Contents/MacOS/ExpenseTracker"
            binary.parent.mkdir(parents=True)
        else:
            binary = stage / ("ExpenseTracker.exe" if platform.startswith("windows") else "ExpenseTracker")
        binary.write_bytes(b"mock executable")
        if extra:
            (stage / extra).write_text("unexpected document")
        if platform.startswith("linux"):
            path = self.root / (name + ".tar.gz")
            with tarfile.open(path, "w:gz") as archive:
                archive.add(stage, arcname=name)
        else:
            path = self.root / (name + ".zip")
            with zipfile.ZipFile(path, "w") as archive:
                for file in stage.rglob("*"):
                    if file.is_file():
                        archive.write(file, file.relative_to(self.root))
                if platform.startswith("macos"):
                    archive.writestr(f"__MACOSX/{name}/._LICENSE", "metadata")
        return path

    def test_only_required_distribution_files(self):
        stage = self.stage("stage")
        self.assertEqual({p.name for p in stage.iterdir()}, check_release.COMMON)

    def test_all_four_archive_layouts(self):
        for platform in ("windows-x64", "linux-x64", "macos-x64", "macos-arm64"):
            with self.subTest(platform=platform):
                check_release.verify_archive(self.make_archive(platform))

    def test_unexpected_docs_rejected(self):
        with self.assertRaisesRegex(ValueError, "unexpected"):
            check_release.verify_archive(self.make_archive("windows-x64", extra="README.md"))

    def test_missing_license_rejected(self):
        name = "Euro-Expense-Tracker-v1.0.1-windows-x64"
        path = self.root / (name + ".zip")
        with zipfile.ZipFile(path, "w") as archive:
            for filename in ("LICENSE", "THIRD_PARTY_NOTICES.md", "START_HERE.txt", "ExpenseTracker.exe"):
                archive.writestr(f"{name}/{filename}", "test")
        with self.assertRaises(ValueError):
            check_release.verify_archive(path)


if __name__ == "__main__":
    unittest.main()
