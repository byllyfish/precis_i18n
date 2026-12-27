"""Synthetic inputs and expected outcomes for the PRECIS benchmark."""

from collections import namedtuple


Case = namedtuple("Case", "name profile value expected")
LONG_WORKLOAD_SAMPLES = {
    "context-katakana-16": 2400,
    "context-katakana-64": 512,
    "context-katakana-256": 192,
    "password-combining-1025": 1200,
    "context-arabic-64": 1200,
    "context-extended-arabic-64": 1200,
    "context-joiners-127": 1200,
}


def cases():
    combining = "x" + "\u0315\u0300" * 512
    sorted_combining = "x" + "\u0300" * 512 + "\u0315" * 512
    result = [
        Case("username-ascii", "UsernameCaseMapped", "User-42", "user-42"),
        Case("username-unicode", "UsernameCaseMapped", "Élise-漢字", "élise-漢字"),
        Case("username-width", "UsernameCaseMapped", "Ｕｓｅｒ４２", "user42"),
        Case("username-katakana-width", "UsernameCaseMapped", "ｶﾞ", "ガ"),
        Case("username-lowercase", "UsernameCaseMapped", "STRAẞE", "straße"),
        Case("username-preserved", "UsernameCasePreserved", "Straße", "Straße"),
        Case("username-nfc", "UsernameCasePreserved", "E\u0301clair", "Éclair"),
        Case("username-mixed-script", "UsernameCaseMapped", "Αlpha漢字", "αlpha漢字"),
        Case("password-opaque", "OpaqueString", "Ａ\u00a0Passe\u0301", "Ａ Passé"),
        Case("password-combining-1025", "OpaqueString", combining, sorted_combining),
        Case("nickname-mapped", "NicknameCaseMapped", "  Ａnna\u00a0  M.  ", "anna m."),
        Case("nickname-preserved", "NicknameCasePreserved", " Ａnna  M.　", "Anna M."),
        Case("nickname-alias", "Nickname", "  Ａnna\u00a0  M.  ", "anna m."),
        Case("identifier-class", "IdentifierClass", "Code-42", "Code-42"),
        Case("freeform-class", "FreeFormClass", "User name", "User name"),
        Case("reject-bidi", "UsernameCaseMapped", "aא", ("reject", "bidi_rule")),
        Case("reject-password-control", "OpaqueString", "a\x00", ("reject", "controls")),
        Case("username-kelvin", "UsernameCaseMapped", "Kevin", "kevin"),
        Case("username-uppercase-middle-dot", "UsernameCaseMapped", "L·L",
             "l·l"),
    ]
    result.extend(
        Case("context-katakana-" + str(length), "IdentifierClass", "・" * (length - 1) + "カ",
             "・" * (length - 1) + "カ")
        for length in (16, 64, 256)
    )
    for name, symbol in (("context-arabic-64", "١"), ("context-extended-arabic-64", "۱")):
        value = symbol * 64
        result.append(Case(name, "IdentifierClass", value, value))
    joiners = "ب\u200c" * 63 + "ب"
    result.append(Case("context-joiners-127", "IdentifierClass", joiners, joiners))
    return result


def execute(profile, value):
    try:
        return profile.enforce(value)
    except UnicodeEncodeError as error:
        return ("reject", error.reason.removeprefix("DISALLOWED/"))
