"""Table-driven Unicode adapter with no runtime Unicode database dependency."""

import json
from bisect import bisect_right
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from importlib.resources import files
from threading import Lock
from types import MappingProxyType
from typing import Generic, TypeVar

from precis_i18n._unicode_adapter import AbstractUnicodeData
from precis_i18n._unicode_normalization import normalize


VERSIONS = ('17.0.0', '18.0.0')
_T = TypeVar('_T')


@dataclass(frozen=True, slots=True)
class _RangeMap(Generic[_T]):
    starts: tuple[int, ...]
    rows: tuple[tuple[int, int, _T], ...]

    @classmethod
    def from_rows(cls, rows: Iterable[tuple[int, int, _T]]) -> "_RangeMap[_T]":
        sorted_rows = tuple(sorted(rows, key=lambda row: row[0]))
        return cls(tuple(row[0] for row in sorted_rows), sorted_rows)

    def get(self, cp: int) -> _T | None:
        index = bisect_right(self.starts, cp) - 1
        if index >= 0 and cp <= self.rows[index][1]:
            return self.rows[index][2]
        return None

    def __contains__(self, cp: int) -> bool:
        return self.get(cp) is not None


@dataclass(frozen=True, slots=True)
class _Tables:
    categories: _RangeMap[str]
    bidi: _RangeMap[str]
    combining: Mapping[int, int]
    canonical: Mapping[int, tuple[int, ...]]
    compatibility: Mapping[int, tuple[int, ...]]
    compositions: Mapping[tuple[int, int], int]
    width: Mapping[int, int]
    spaces: Mapping[int, int]
    lower: Mapping[int, str]
    ranges: Mapping[str, _RangeMap[bool]]
    joining: _RangeMap[str]
    final_sigma: tuple[int, str]

    @classmethod
    def load(cls, version: str) -> "_Tables":
        resource = files('precis_i18n').joinpath(f'_unicode_{version}.json')
        data = json.loads(resource.read_text(encoding='ascii'))
        if data['version'] != version:
            raise ValueError('Unicode table version mismatch')
        ranges = {
            name: _RangeMap.from_rows((start, end, True) for start, end in rows)
            for name, rows in data['ranges'].items()
        }
        canonical: dict[int, tuple[int, ...]] = {int(cp): tuple(seq) for cp, seq in data['canonical'].items()}
        compatibility = {**canonical, **{int(cp): tuple(seq) for cp, seq in data['compat'].items()}}
        return cls(
            _RangeMap.from_rows((lo, hi, value) for lo, hi, value in data['categories']),
            _RangeMap.from_rows((lo, hi, value) for lo, hi, value in data['bidi']),
            MappingProxyType({int(cp): value for cp, value in data['combining'].items()}),
            MappingProxyType(canonical),
            MappingProxyType(compatibility),
            MappingProxyType({(first, second): result for first, second, result in data['compositions']}),
            MappingProxyType({int(cp): value for cp, value in data['width'].items()}),
            MappingProxyType({cp: 0x20 for cp in data['spaces']}),
            MappingProxyType({int(cp): ''.join(map(chr, value)) for cp, value in data['lower'].items()}),
            MappingProxyType(ranges),
            _RangeMap.from_rows((lo, hi, value) for lo, hi, value in data['joining']),
            (data['final_sigma'][0], ''.join(map(chr, data['final_sigma'][1]))),
        )


class UnicodeDataVersioned(AbstractUnicodeData):
    """Character data and operations for one bundled Unicode generation."""

    def __init__(self, version: str) -> None:
        if version not in VERSIONS:
            raise ValueError(f'Unsupported bundled Unicode version: {version!r}')
        self._unidata_version = version
        self._tables = _Tables.load(version)

    @property
    def unidata_version(self) -> str:
        return self._unidata_version

    @property
    def source(self) -> str:
        return 'built-in'

    def category(self, char: str) -> str:
        return self._tables.categories.get(ord(char)) or 'Cn'

    def combining(self, char: str) -> int:
        return self._tables.combining.get(ord(char), 0)

    def bidirectional(self, char: str) -> str:
        return self._tables.bidi.get(ord(char)) or ''

    def normalize(self, form: str, value: str) -> str:
        return normalize(form, value, self._tables)

    def lower(self, value: str) -> str:
        if value.isascii():
            return value.lower()
        tables = self._tables
        sigma, final = tables.final_sigma
        if chr(sigma) not in value:
            return value.translate(tables.lower)

        cased = tables.ranges['cased']
        ignorable = tables.ranges['case_ignorable']
        # Inspect the following non-ignorable character for each sigma.
        # A sigma ends the search, so each ignorable run is visited at most once.
        output = []
        preceded_by_cased = False
        for index, char in enumerate(value):
            cp = ord(char)
            mapping = tables.lower.get(cp, char)
            if cp == sigma and preceded_by_cased:
                following = next((ord(value[i]) for i in range(index + 1, len(value))
                                  if ord(value[i]) not in ignorable), None)
                if following is None or following not in cased:
                    mapping = final
            output.append(mapping)
            if cp not in ignorable:
                preceded_by_cased = cp in cased
        return ''.join(output)

    def width_map(self, value: str) -> str:
        return value.translate(self._tables.width)

    def map_nonascii_space_to_ascii(self, value: str) -> str:
        return value.translate(self._tables.spaces)

    def default_ignorable(self, cp: int) -> bool:
        return cp in self._tables.ranges['default_ignorable']

    def has_compat(self, cp: int) -> bool:
        return cp in self._tables.ranges['nfkc_changes']

    def old_hangul_jamo(self, cp: int) -> bool:
        return cp in self._tables.ranges['jamo']

    def greek_script(self, cp: int) -> bool:
        return cp in self._tables.ranges['greek']

    def hebrew_script(self, cp: int) -> bool:
        return cp in self._tables.ranges['hebrew']

    def hiragana_katakana_han_script(self, cp: int) -> bool:
        return cp in self._tables.ranges['hiragana_katakana_han']

    def _join_type(self, cp: int) -> str | None:
        return self._tables.joining.get(cp)


_CACHE: dict[str, UnicodeDataVersioned] = {}
_CACHE_LOCK = Lock()


def get_versioned_data(version: str) -> UnicodeDataVersioned:
    """Reuse the immutable tables for an explicitly selected version."""
    with _CACHE_LOCK:
        if version not in _CACHE:
            _CACHE[version] = UnicodeDataVersioned(version)
        return _CACHE[version]
