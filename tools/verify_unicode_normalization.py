"""Check bundled Unicode normalization against the pinned Unicode vectors."""

import argparse
from pathlib import Path

from generate_unicode_data import VERSIONS, rows, verified_directory

from precis_i18n.unicode import UnicodeData


def _text(field):
    return ''.join(chr(int(item, 16)) for item in field.split())


def check_version(version, root):
    """Check the five source and result columns defined by NormalizationTest."""
    data = UnicodeData(unicode_version=version)
    files = verified_directory(version, root / version)
    count = 0
    for row in rows(files['NormalizationTest.txt']):
        if row[0].startswith('@'):
            continue
        columns = tuple(map(_text, row[:5]))
        _, c2, c3, c4, c5 = columns
        expected = (
            ('NFC', (c2, c2, c2, c4, c4)),
            ('NFD', (c3, c3, c3, c5, c5)),
            ('NFKC', (c4,) * 5),
            ('NFKD', (c5,) * 5),
        )
        for form, results in expected:
            for source, target in zip(columns, results):
                actual = data.normalize(form, source)
                if actual != target:
                    raise RuntimeError(f'{version} {form}: {source!a} -> {actual!a}, expected {target!a}')
                count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs', type=Path, help='directory containing the pinned version subdirectories')
    args = parser.parse_args()
    for version in VERSIONS:
        print(f'{version}: {check_version(version, args.inputs):,} normalization checks passed')


if __name__ == '__main__':
    main()
