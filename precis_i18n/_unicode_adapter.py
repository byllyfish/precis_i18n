"""Unicode operations shared by the independent PRECIS adapters."""

from abc import ABC, abstractmethod
from collections.abc import Iterable


class AbstractUnicodeData(ABC):
    """Character data and Unicode string operations required by PRECIS."""

    @property
    @abstractmethod
    def unidata_version(self) -> str:
        """Unicode version reported by the provider."""

    @property
    @abstractmethod
    def source(self) -> str:
        """Source of the selected Unicode data."""

    @property
    def version(self) -> float:
        major, minor, _ = self.unidata_version.split('.')
        return float(f'{major}.{minor}')

    @abstractmethod
    def category(self, char: str) -> str:
        """Return the general category of a character."""

    @abstractmethod
    def combining(self, char: str) -> int:
        """Return the canonical combining class."""

    @abstractmethod
    def bidirectional(self, char: str) -> str:
        """Return the bidirectional class."""

    @abstractmethod
    def normalize(self, form: str, value: str) -> str:
        """Normalize a string into the requested Unicode form."""

    @abstractmethod
    def lower(self, value: str) -> str:
        """Apply default Unicode lowercase mapping."""

    @abstractmethod
    def width_map(self, value: str) -> str:
        """Apply the PRECIS width mapping rule."""

    @abstractmethod
    def map_nonascii_space_to_ascii(self, value: str) -> str:
        """Map non-ASCII space characters to ASCII space."""

    @abstractmethod
    def default_ignorable(self, cp: int) -> bool:
        """Return whether the code point is default ignorable."""

    @abstractmethod
    def has_compat(self, cp: int) -> bool:
        """Return whether NFKC changes the code point."""

    @abstractmethod
    def old_hangul_jamo(self, cp: int) -> bool:
        """Return whether the code point is old Hangul Jamo."""

    @abstractmethod
    def greek_script(self, cp: int) -> bool:
        """Return whether the code point's script is Greek."""

    @abstractmethod
    def hebrew_script(self, cp: int) -> bool:
        """Return whether the code point's script is Hebrew."""

    @abstractmethod
    def hiragana_katakana_han_script(self, cp: int) -> bool:
        """Return whether the code point belongs to one of these scripts."""

    @abstractmethod
    def _join_type(self, cp: int) -> str | None:
        """Return the joining type used by the contextual rules."""

    def control(self, cp: int) -> bool:
        return (0x00 <= cp <= 0x1F) or (0x7F <= cp <= 0x9F)

    def noncharacter(self, cp: int) -> bool:
        last = cp & 0x0000FFFF
        return (0xFFFE <= last <= 0xFFFF) or (0xFDD0 <= cp <= 0xFDEF)

    def combining_virama(self, cp: int) -> bool:
        return self.combining(chr(cp)) == 9

    def arabic_indic(self, cp: int) -> bool:
        return 0x0660 <= cp <= 0x0669

    def extended_arabic_indic(self, cp: int) -> bool:
        return 0x06F0 <= cp <= 0x06F9

    def valid_jointype(self, value: str, offset: int) -> bool:
        assert 0x200C <= ord(value[offset]) <= 0x200D
        return self._scan_join(reversed(value[:offset]), 'L') and self._scan_join(
            value[offset + 1:], 'R'
        )

    def _scan_join(self, iterable: Iterable[str], term: str) -> bool:
        for char in iterable:
            join_type = self._join_type(ord(char))
            if join_type in (term, 'D'):
                return True
            if join_type != 'T':
                return False
        return False
