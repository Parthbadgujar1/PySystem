import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from analyzers.duplicate_detector import find_duplicates
from analyzers.file_analyzer import analyze_folder


class FileTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "inside").mkdir()
        (self.root / "A.txt").write_bytes(b"abc")
        (self.root / "inside" / "B.TXT").write_bytes(b"abc")
        (self.root / "C").write_bytes(b"xyz")
        (self.root / "large").write_bytes(b"123456789")

    def test_verified_matches_only(self):
        result = find_duplicates(self.root)
        self.assertEqual(len(result["groups"]), 1)
        self.assertEqual(result["extra_bytes"], 3)
        self.assertEqual(len(result["groups"][0]["paths"]), 2)
        self.assertEqual((self.root / "A.txt").read_bytes(), b"abc")

    def test_largest_and_casefold(self):
        data = analyze_folder(self.root, 1)
        self.assertEqual(data["total_bytes"], 18)
        self.assertEqual(data["largest"], [{"path": str(self.root / "large"), "bytes": 9}])
        self.assertIn({"extension": ".txt", "count": 2, "bytes": 6}, data["types"])

    def test_hardlinks_excluded(self):
        try:
            os.link(self.root / "C", self.root / "D")
        except OSError:
            self.skipTest("Filesystem does not support hard links")
        data = find_duplicates(self.root)
        self.assertEqual(data["hard_links_skipped"], 2)
        self.assertEqual(data["extra_bytes"], 3)

    def test_skip_symlink_loop(self):
        try:
            (self.root / "loop").symlink_to(self.root, target_is_directory=True)
        except OSError:
            self.skipTest("Symlinks unavailable")
        data = analyze_folder(self.root)
        self.assertEqual(data["links_skipped"], 1)
        self.assertEqual(data["files"], 4)

    @patch("analyzers.file_analyzer.os.scandir", side_effect=PermissionError)
    def test_permission_errors(self, scandir):
        self.assertEqual(analyze_folder(self.root)["errors"], 1)

    @patch("analyzers.duplicate_detector.digest", side_effect=FileNotFoundError)
    def test_files_removed_during_scan(self, digest):
        data = find_duplicates(self.root)
        self.assertEqual(data["groups"], [])
        self.assertEqual(data["errors"], 3)

    def test_invalid_paths(self):
        with self.assertRaises(ValueError):
            analyze_folder(self.root / "C")
        with self.assertRaises(FileNotFoundError):
            find_duplicates(self.root / "missing")

    def test_empty_folder(self):
        (self.root / "empty").mkdir()
        self.assertEqual(find_duplicates(self.root / "empty")["groups"], [])
