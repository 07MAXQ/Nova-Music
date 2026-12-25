"""Write a checksum file for a Nova Music release installer."""

import argparse
from pathlib import Path

from check_release import installer_sha256, validate_installer


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('installer', type=Path, help='path to a nonempty .msi installer')
    parser.add_argument('checksum', type=Path, help='path for the new .sha256 file')
    args = parser.parse_args()
    try:
        validate_installer(args.installer)
        if args.checksum.suffix.lower() != '.sha256':
            raise ValueError('Output filename must end with .sha256.')
        digest = installer_sha256(args.installer)
        with args.checksum.open('x', encoding='utf-8', newline='\n') as stream:
            stream.write(digest + '\n')
    except FileExistsError:
        parser.exit(1, f'Checksum file already exists: {args.checksum}\n')
    except (OSError, ValueError) as exc:
        parser.exit(1, f'Could not write checksum: {exc}\n')
    print(f'Wrote {args.checksum}')


if __name__ == '__main__':
    main()
