"""Check the three files to be attached to a Nova Music release."""

import argparse
import hashlib
import re
from pathlib import Path
from zipfile import BadZipFile, ZipFile


def validate_installer(installer: Path) -> None:
    if installer.suffix.lower() != '.msi' or not installer.is_file():
        raise ValueError('Installer must be an existing .msi file.')
    if installer.stat().st_size == 0:
        raise ValueError('Installer is empty.')


def installer_sha256(installer: Path) -> str:
    with installer.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify_bundle(installer: Path, checksum: Path, source: Path) -> str:
    validate_installer(installer)

    lines = [line.strip() for line in checksum.read_text(encoding='utf-8-sig').splitlines() if line.strip()]
    if len(lines) != 1:
        raise ValueError('Checksum file must contain one SHA-256 entry.')
    entry = re.fullmatch(r'([0-9a-fA-F]{64})(?:\s+\*?(.+))?', lines[0])
    if not entry or (entry[2] is not None and entry[2] != installer.name):
        raise ValueError('Checksum entry must be a SHA-256 digest for this installer.')
    actual = installer_sha256(installer)
    if actual != entry[1].lower():
        raise ValueError('Installer SHA-256 does not match the checksum file.')

    if not re.fullmatch(r'Nova-Music-.+-source\.zip', source.name):
        raise ValueError('Source archive must be named Nova-Music-<version>-source.zip.')
    with ZipFile(source) as archive:
        if not any(not member.is_dir() for member in archive.infolist()):
            raise ValueError('Source archive contains no files.')
        damaged = archive.testzip()
        if damaged is not None:
            raise ValueError(f'Source archive has a corrupt member: {damaged}')
    return actual


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('installer', type=Path, help='path to the .msi installer')
    parser.add_argument('checksum', type=Path, help='UTF-8 checksum sidecar')
    parser.add_argument('source', type=Path, help='path to the source .zip archive')
    args = parser.parse_args()
    try:
        actual = verify_bundle(args.installer, args.checksum, args.source)
    except (OSError, ValueError, RuntimeError, NotImplementedError, BadZipFile) as exc:
        parser.exit(1, f'Release check failed: {exc}\n')
    print(f'OK: installer SHA-256 {actual}; source ZIP is readable and nonempty.')


if __name__ == '__main__':
    main()
