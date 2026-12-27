"""Generate reproducible PRECIS tables from checksum-pinned Unicode data."""

import argparse
import hashlib
import json
from pathlib import Path


SOURCES = Path(__file__).with_name('unicode_sources.json')
VERSIONS = ('17.0.0', '18.0.0')


def verified_directory(version, directory):
    """Return verified Unicode source text keyed by local filename."""
    receipts = json.loads(SOURCES.read_text(encoding='ascii'))[version]
    result = {}
    for name, receipt in receipts.items():
        data = (directory / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != receipt['sha256']:
            raise ValueError(f'Checksum mismatch for {version} {name}')
        result[name] = data.decode('utf-8')
    return result


def rows(contents):
    for line in contents.splitlines():
        content = line.split('#', 1)[0].strip()
        if content:
            yield tuple(field.strip() for field in content.split(';'))


def points(field):
    return [int(item, 16) for item in field.split()]


def interval(field):
    start, _, end = field.partition('..')
    return int(start, 16), int(end or start, 16)


def ranges(contents, names):
    return sorted(interval(row[0]) for row in rows(contents) if row[1] in names)


def _append_span(result, start, end, value):
    if result and result[-1][1] == start - 1 and result[-1][2] == value:
        result[-1][1] = end
    else:
        result.append([start, end, value])


def _character_data(text):
    categories, bidi, spaces = [], [], []
    combining, width, lower, canonical, compat = {}, {}, {}, {}, {}
    source = iter(rows(text))
    for row in source:
        cp = int(row[0], 16)
        end = cp
        if row[1].endswith(', First>'):
            last = next(source)
            if last[1] != row[1].replace(', First>', ', Last>') or row[2:] != last[2:]:
                raise ValueError(f'Malformed UnicodeData range: {row[1]}')
            end = int(last[0], 16)
        _append_span(categories, cp, end, row[2])
        _append_span(bidi, cp, end, row[4])
        if row[3] != '0':
            combining.update(dict.fromkeys(range(cp, end + 1), int(row[3])))
        if row[2] == 'Zs' and cp != 0x20:
            spaces.extend(range(cp, end + 1))
        if row[13]:
            lower[cp] = points(row[13])
        parts = row[5].split()
        if parts:
            compat_tag = parts[0].startswith('<')
            expansion = points(' '.join(parts[1:] if compat_tag else parts))
            (compat if compat_tag else canonical)[cp] = expansion
            # Match the legacy PRECIS width rule's supported block.
            if 0xFF01 <= cp <= 0xFFEF and parts[0] in ('<wide>', '<narrow>'):
                width[cp], = expansion
    return dict(categories=categories, bidi=bidi, combining=combining, spaces=spaces,
                width=width, lower=lower, canonical=canonical, compat=compat)


def _special_lower(lower, text):
    final_sigma = None
    for row in rows(text):
        cp, mapping, condition = int(row[0], 16), points(row[1]), row[4]
        if not condition:
            lower[cp] = mapping
        elif condition == 'Final_Sigma':
            final_sigma = (cp, mapping)
        elif not set(condition.split()).intersection({'lt', 'tr', 'az'}):
            raise ValueError(f'Unknown default lowercase condition: {condition}')
    if final_sigma is None:
        raise ValueError('SpecialCasing.txt has no Final_Sigma rule')
    return final_sigma


def build_tables(version, directory):
    ucd = verified_directory(version, directory)
    data = _character_data(ucd['UnicodeData.txt'])
    core = ucd['DerivedCoreProperties.txt']
    scripts = ucd['Scripts.txt']
    normalization = ucd['DerivedNormalizationProps.txt']
    excluded = {cp for lo, hi in ranges(normalization, {'Full_Composition_Exclusion'})
                for cp in range(lo, hi + 1)}
    compositions = [(mapping[0], mapping[1], cp) for cp, mapping in data['canonical'].items()
                    if len(mapping) == 2 and cp not in excluded]
    data.update(
        version=version,
        final_sigma=_special_lower(data['lower'], ucd['SpecialCasing.txt']),
        compositions=compositions,
        joining=sorted((*interval(row[0]), row[1]) for row in rows(ucd['DerivedJoiningType.txt'])
                       if row[1] in {'D', 'L', 'R', 'T'}),
        ranges={
            'cased': ranges(core, {'Cased'}),
            'case_ignorable': ranges(core, {'Case_Ignorable'}),
            'default_ignorable': ranges(core, {'Default_Ignorable_Code_Point'}),
            'greek': ranges(scripts, {'Greek'}),
            'hebrew': ranges(scripts, {'Hebrew'}),
            'hiragana_katakana_han': ranges(scripts, {'Hiragana', 'Katakana', 'Han'}),
            'jamo': ranges(ucd['HangulSyllableType.txt'], {'L', 'V', 'T'}),
            'nfkc_changes': sorted(interval(row[0]) for row in rows(normalization)
                                   if row[1:] == ('NFKC_QC', 'N')),
        },
    )
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs', type=Path, help='directory containing the pinned version subdirectories')
    parser.add_argument('output', type=Path, help='write generated package data to this directory')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for version in VERSIONS:
        data = build_tables(version, args.inputs / version)
        output = args.output / f'_unicode_{version}.json'
        payload = json.dumps(data, ensure_ascii=True, sort_keys=True, separators=(',', ':'))
        output.write_text(payload + '\n', encoding='ascii')


if __name__ == '__main__':
    main()
