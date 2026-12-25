import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile


SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'


class WriteChecksumTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.installer = self.root / 'Nova Music.msi'
        self.checksum = self.root / 'Nova Music.sha256'
        self.contents = b'installer test fixture'
        self.installer.write_bytes(self.contents)

    def run_script(self, script, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / script), *map(str, args)],
            capture_output=True, text=True,
        )

    def write(self):
        return self.run_script('write_checksum.py', self.installer, self.checksum)

    def test_output_is_readable_by_release_validator(self):
        result = self.write()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.checksum.read_bytes(), (hashlib.sha256(self.contents).hexdigest() + '\n').encode())
        source = self.root / 'Nova-Music-1.0-source.zip'
        with ZipFile(source, 'w') as archive:
            archive.writestr('src/example.txt', 'source test fixture')
        result = self.run_script('check_release.py', self.installer, self.checksum, source)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_existing_output_is_preserved(self):
        self.checksum.write_bytes(b'keep me')
        result = self.write()
        self.assertEqual(result.returncode, 1)
        self.assertIn('already exists', result.stderr)
        self.assertEqual(self.checksum.read_bytes(), b'keep me')

    def test_missing_installer_creates_no_output(self):
        self.installer.unlink()
        result = self.write()
        self.assertEqual(result.returncode, 1)
        self.assertFalse(self.checksum.exists())

    def test_rejects_incorrect_output_extension(self):
        self.checksum = self.root / 'checksum.txt'
        result = self.write()
        self.assertEqual(result.returncode, 1)
        self.assertIn('must end with .sha256', result.stderr)
        self.assertFalse(self.checksum.exists())
