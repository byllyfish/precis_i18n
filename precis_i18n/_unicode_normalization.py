"""Version-independent Unicode normalization algorithms (UAX #15)."""

from collections.abc import Iterable, Iterator, Mapping
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from precis_i18n._unicode_versioned import _Tables

_SBASE = 0xAC00
_LBASE = 0x1100
_VBASE = 0x1161
_TBASE = 0x11A7
_LCOUNT = 19
_VCOUNT = 21
_TCOUNT = 28
_NCOUNT = _VCOUNT * _TCOUNT
_SCOUNT = _LCOUNT * _NCOUNT
_FORMS = {'NFD', 'NFC', 'NFKD', 'NFKC'}


def _decompose(cp: int, mappings: Mapping[int, tuple[int, ...]]) -> Iterator[int]:
    index = cp - _SBASE
    if 0 <= index < _SCOUNT:
        yield _LBASE + index // _NCOUNT
        yield _VBASE + (index % _NCOUNT) // _TCOUNT
        if trailing := index % _TCOUNT:
            yield _TBASE + trailing
    elif expansion := mappings.get(cp):
        for part in expansion:
            yield from _decompose(part, mappings)
    else:
        yield cp


def _canonical_order(
    value: str, mappings: Mapping[int, tuple[int, ...]], combining: Mapping[int, int]
) -> Iterator[int]:
    marks = []
    for char in value:
        for cp in _decompose(ord(char), mappings):
            if combining.get(cp, 0):
                marks.append(cp)
            else:
                if marks:
                    yield from sorted(marks, key=combining.__getitem__)
                    marks.clear()
                yield cp
    yield from sorted(marks, key=combining.__getitem__)


def _compose_pair(first: int, second: int, pairs: Mapping[tuple[int, int], int]) -> int | None:
    left = first - _LBASE
    vowel = second - _VBASE
    if 0 <= left < _LCOUNT and 0 <= vowel < _VCOUNT:
        return _SBASE + (left * _VCOUNT + vowel) * _TCOUNT
    syllable, trailing = first - _SBASE, second - _TBASE
    if 0 <= syllable < _SCOUNT and syllable % _TCOUNT == 0 and 0 < trailing < _TCOUNT:
        return first + trailing
    return pairs.get((first, second))


def _canonical_compose(
    ordered: Iterable[int], combining: Mapping[int, int], pairs: Mapping[tuple[int, int], int]
) -> list[int]:
    output: list[int] = []
    starter_index = None
    last_class = 0
    for cp in ordered:
        current_class = combining.get(cp, 0)
        if starter_index is not None and (last_class == 0 or last_class < current_class):
            composite = _compose_pair(output[starter_index], cp, pairs)
            if composite is not None:
                output[starter_index] = composite
                continue
        if current_class == 0:
            starter_index = len(output)
        output.append(cp)
        last_class = current_class
    return output


def normalize(form: str, value: str, tables: "_Tables") -> str:
    """Apply canonical ordering and optionally composition to decomposed text."""
    if form not in _FORMS:
        raise ValueError(f'Invalid normalization form: {form!r}')
    if value.isascii():
        return value
    mappings = tables.compatibility if form.startswith('NFK') else tables.canonical
    ordered: Iterable[int] = _canonical_order(value, mappings, tables.combining)
    if form.endswith('C'):
        ordered = _canonical_compose(ordered, tables.combining, tables.compositions)
    return ''.join(map(chr, ordered))
