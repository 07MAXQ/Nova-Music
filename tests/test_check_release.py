import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile


SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'check_release.py'


class ReleaseBundleTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.installer = root / 'Nova Music.msi'
        self.checksum = root / 'Nova Music.sha256'
        self.source = root / 'Nova-Music-1.0-source.zip'
        self.installer.write_bytes(b'installer test fixture')
        self.digest = hashlib.sha256(self.installer.read_bytes()).hexdigest()
        self.checksum.write_text(self.digest + '\n', encoding='utf-8')
        with ZipFile(self.source, 'w') as archive:
            archive.writestr('src/example.txt', 'source test fixture')

    def check(self):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(self.installer), str(self.checksum), str(self.source)],
            capture_output=True, text=True,
        )

    def assert_failed(self, text):
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn(text, result.stderr)

    def test_valid_files(self):
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(self.digest, result.stdout)

    def test_accepts_binary_marker_and_filename_with_spaces(self):
        self.checksum.write_text(f'{self.digest.upper()} *{self.installer.name}\n', encoding='utf-8-sig')
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_digest_for_different_filename(self):
        self.checksum.write_text(f'{self.digest}  wrong.msi\n', encoding='utf-8')
        self.assert_failed('for this installer')

    def test_rejects_mismatched_digest(self):
        self.installer.write_bytes(b'other bytes')
        self.assert_failed('does not match')

    def test_rejects_missing_installer(self):
        self.installer.unlink()
        self.assert_failed('existing .msi file')

    def test_rejects_empty_installer(self):
        self.installer.write_bytes(b'')
        self.assert_failed('Installer is empty')

    def test_rejects_malformed_checksum(self):
        self.checksum.write_text('not-a-sha256\n', encoding='utf-8')
        self.assert_failed('SHA-256 digest')

    def test_rejects_empty_zip(self):
        with ZipFile(self.source, 'w') as archive:
            archive.writestr('src/', '')
        self.assert_failed('contains no files')

    def test_rejects_broken_zip(self):
        self.source.write_bytes(b'not a zip')
        self.assert_failed('not a zip file')

    def test_rejects_corrupted_zip_member(self):
        data = self.source.read_bytes()
        self.assertIn(b'source test fixture', data)
        self.source.write_bytes(data.replace(b'source test fixture', b'broken test fixture', 1))
        self.assert_failed('corrupt member: src/example.txt')


if __name__ == '__main__':
    unittest.main()
