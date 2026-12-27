from typing import Any

from precis_i18n.baseclass import BaseClass
from precis_i18n.profile import Profile

_PROFILES: dict[str, BaseClass | Profile]

def get_profile(
    name: str, *, unicodedata: Any = ..., unicode_version: str | None = ...
) -> Profile: ...
