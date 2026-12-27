from precis_i18n.unicode import AbstractUnicodeData

_LTR_FIRST: set[str]
_LTR_ALLOWED: set[str]
_LTR_LAST: set[str]
_LTR_EXCL: set[str]
_RTL_FIRST: set[str]
_RTL_ALLOWED: set[str]
_RTL_LAST: set[str]
_RTL_EXCL: set[str]
_RTL_ANY: set[str]

def bidi_rule(value: str, ucd: AbstractUnicodeData) -> bool: ...
def has_rtl(value: str, ucd: AbstractUnicodeData) -> bool: ...
