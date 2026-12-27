from typing import NoReturn

from precis_i18n.unicode import UnicodeData

class BaseClass:
    ucd: UnicodeData
    name: str

    def __init__(self, ucd: UnicodeData, name: str = ...) -> None: ...
    @property
    def unicode_version(self) -> str: ...
    @property
    def unicode_source(self) -> str: ...
    def enforce(self, value: str, codec_name: str | None = ...) -> str: ...

class IdentifierClass(BaseClass):
    _allowed: tuple[str]

class FreeFormClass(BaseClass):
    _allowed: tuple[str, str]

def raise_error(encoding: str, value: str, offset: int, error: str) -> NoReturn: ...
