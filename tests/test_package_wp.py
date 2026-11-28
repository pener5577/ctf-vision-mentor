import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile


SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "package_wp.py"


class PackageWPTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.entry = self.root / "WP.md"
        (self.root / "notes").mkdir()
        (self.root / "images").mkdir()
        self.entry.write_text(
            "[read](notes/log.md)\n![view](<images/测 试.png>)\n", encoding="utf-8"
        )
        (self.root / "notes" / "log.md").write_text(
            "[back](../WP.md)\n![again](<../images/测 试.png>)\n", encoding="utf-8"
        )
        (self.root / "images" / "测 试.png").write_bytes(b"example")
        (self.root / "unrelated.txt").write_bytes(b"not linked")

    def cli(self, *args):
        return subprocess.run(
            [sys.executable, "-X", "utf8", str(SCRIPT), *map(str, args)],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8",
        )

    def test_list_matches_archive_order_and_writes_nothing(self):
        before = set(self.root.rglob("*"))
        preview = self.cli("--list", self.entry)
        self.assertEqual(preview.returncode, 0, preview.stderr)
        names = ["WP.md", "images/测 试.png", "notes/log.md"]
        self.assertEqual(preview.stdout.splitlines(), names)
        self.assertEqual(set(self.root.rglob("*")), before)
        output = self.root / "new" / "report.zip"
        planned = self.cli(self.entry, output, "--list")
        self.assertEqual(planned.returncode, 0, planned.stderr)
        self.assertEqual(planned.stdout, preview.stdout)
        self.assertEqual(set(self.root.rglob("*")), before)
        packaged = self.cli(self.entry, output)
        self.assertEqual(packaged.returncode, 0, packaged.stderr)
        with ZipFile(output) as archive:
            self.assertEqual(archive.namelist(), names)
            for name in names:
                self.assertEqual(archive.read(name), (self.root / name).read_bytes())

    def test_missing_attachment_fails_before_output_changes(self):
        self.entry.write_text("[details](notes/log.md)\n![missing](no.png)", encoding="utf-8")
        output = self.root / "report.zip"
        with ZipFile(output, "w") as archive:
            archive.writestr("previous.txt", "keep")
        previous = output.read_bytes()
        for args in (("--list", self.entry), (self.entry, output)):
            with self.subTest(args=args):
                result = self.cli(*args)
                self.assertEqual(result.returncode, 1)
                self.assertIn("no.png", result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertEqual(output.read_bytes(), previous)

    def test_preview_does_not_replace_an_attachment(self):
        attachment = self.root / "asset.zip"
        attachment.write_bytes(b"keep")
        self.entry.write_text("[attachment](asset.zip)", encoding="utf-8")
        result = self.cli("--list", self.entry, attachment)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertEqual(attachment.read_bytes(), b"keep")

    def test_normal_mode_still_requires_a_destination(self):
        result = self.cli(self.entry)
        self.assertEqual(result.returncode, 2)
        self.assertIn("--list", result.stderr)


if __name__ == "__main__":
    unittest.main()
