# test_precis.py

import platform
import sys
import unittest

import precis_i18n.context as pc
from precis_i18n.baseclass import FreeFormClass, IdentifierClass
from precis_i18n.bidi import bidi_rule, has_rtl
from precis_i18n.derived import derived_property
from precis_i18n.unicode import UnicodeData, _version_to_float

_PYPY = platform.python_implementation() == "PyPy"
_PY3_11 = sys.version_info[:2] >= (3, 11)

UCD = UnicodeData()

# Example characters for bidirectional properties. Used in testing Bidi Rule.
L = "A"
R = "\u05d0"
AL = "\u0621"
EN = "0"
AN = "\U00010e60"
NSM = "\u0300"
P = "*"


class TestBidiRule(unittest.TestCase):
    def test_bidi_rule_ltr(self):
        self.assertTrue(bidi_rule(L, UCD))
        self.assertTrue(bidi_rule(L + P + L, UCD))
        self.assertFalse(bidi_rule(P + L, UCD))
        self.assertFalse(bidi_rule(L + P, UCD))
        self.assertFalse(bidi_rule(L + R + L, UCD))

    def test_bidi_rule_rtl(self):
        self.assertTrue(bidi_rule(R, UCD))
        self.assertTrue(bidi_rule(R + R, UCD))
        self.assertTrue(bidi_rule(AL + R, UCD))
        self.assertTrue(bidi_rule(AL + EN + R, UCD))
        self.assertTrue(bidi_rule(AL + R + EN, UCD))
        self.assertTrue(bidi_rule(R + P + R, UCD))
        self.assertTrue(bidi_rule(R + P + R + NSM + NSM, UCD))
        self.assertTrue(bidi_rule(R + AN + NSM + AN + R, UCD))
        self.assertFalse(bidi_rule(P + R, UCD))
        self.assertFalse(bidi_rule(R + P, UCD))
        self.assertFalse(bidi_rule(R + L + R, UCD))
        self.assertFalse(bidi_rule(EN + R, UCD))
        self.assertFalse(bidi_rule(R + AN + EN, UCD))
        self.assertFalse(bidi_rule(R + EN + AN + R, UCD))

    def test_has_rtl(self):
        self.assertFalse(has_rtl("Juliet+", UCD))
        self.assertTrue(has_rtl("\u05d0+", UCD))


class TestPrecisIdentifierClass(unittest.TestCase):
    def test_valid_identifier(self):
        ident = IdentifierClass(UCD)
        self.assertEqual(ident.name, "IdentifierClass")
        self.assertEqual(ident.enforce("abc"), "abc")
        self.assertEqual(ident.enforce("123"), "123")
        self.assertEqual(
            ident.enforce("\u0660\u0661\u0662\u0669"), "\u0660\u0661\u0662\u0669"
        )
        self.assertEqual(ident.enforce("\u0370\u0371"), "\u0370\u0371")
        # CONTEXTJ
        self.assertEqual(ident.enforce("\u094d\u200c"), "\u094d\u200c")

    def test_invalid_identifier(self):
        ident = IdentifierClass(UCD)
        # DISALLOWED/spaces
        with self.assertRaisesRegex(
            UnicodeEncodeError,
            r"'IdentifierClass' codec can't encode character '\\x20' in position 0: DISALLOWED/spaces",
        ):
            ident.enforce(" ")

        # DISALLOWED/precis_ignorable_properties
        with self.assertRaisesRegex(
            UnicodeEncodeError,
            r"'IdentifierClass' codec can't encode character '\\xad' in position 0: DISALLOWED/precis_ignorable_properties",
        ):
            ident.enforce("\xad")

        # DISALLOWED/old_hangul_jamo
        with self.assertRaisesRegex(
            UnicodeEncodeError,
            r"'IdentifierClass' codec can't encode character '\\u1100' in position 0: DISALLOWED/old_hangul_jamo",
        ):
            ident.enforce("\u1100")

        # DISALLOWED/has_compat
        with self.assertRaisesRegex(
            UnicodeEncodeError,
            r"'IdentifierClass' codec can't encode character '\\u1fbf' in position 0: DISALLOWED/has_compat",
        ):
            ident.enforce("\u1fbf")


class TestPrecisFreeformClass(unittest.TestCase):
    def test_valid_freeform(self):
        free = FreeFormClass(UCD)
        self.assertEqual(free.name, "FreeFormClass")

        self.assertEqual(free.enforce("abc"), "abc")
        self.assertEqual(free.enforce("123"), "123")
        self.assertEqual(
            free.enforce("\u0660\u0661\u0662\u0669"), "\u0660\u0661\u0662\u0669"
        )
        self.assertEqual(free.enforce("\u0370\u0371"), "\u0370\u0371")
        self.assertEqual(free.enforce(" "), " ")
        self.assertEqual(free.enforce("\u1fbf"), "\u1fbf")

    def test_invalid_freeform(self):
        free = FreeFormClass(UCD)

        # DISALLOWED/precis_ignorable_properties
        with self.assertRaisesRegex(
            UnicodeEncodeError,
            r"'FreeFormClass' codec can't encode character '\\xad' in position 0: DISALLOWED/precis_ignorable_properties",
        ):
            free.enforce("\xad")

        # DISALLOWED/old_hangul_jamo
        with self.assertRaisesRegex(
            UnicodeEncodeError,
            r"'FreeFormClass' codec can't encode character '\\u1100' in position 0: DISALLOWED/old_hangul_jamo",
        ):
            free.enforce("\u1100")

        # DISALLOWED/other (surrogates)
        with self.assertRaisesRegex(
            UnicodeEncodeError,
            r"'FreeFormClass' codec can't encode character '\\ud800' in position 0: DISALLOWED/other",
        ):
            if _PYPY:
                # pypy3-v5.5.0 treats surrogate pairs in .pyc files differently. (issue #2441)
                free.enforce("\ud800 \udc00")
            else:
                free.enforce("\ud800\udc00")


class TestDerivedProperty(unittest.TestCase):
    def test_derived_property(self):
        self.assertEqual(derived_property(0, UCD), ("DISALLOWED", "controls"))
        self.assertEqual(
            derived_property(0x10FFFF, UCD),
            ("DISALLOWED", "precis_ignorable_properties"),
        )
        self.assertEqual(derived_property(0x30, UCD), ("PVALID", "ascii7"))
        self.assertEqual(derived_property(0x20, UCD), ("FREE_PVAL", "spaces"))
        self.assertEqual(
            derived_property(0xAD, UCD), ("DISALLOWED", "precis_ignorable_properties")
        )

        with self.assertRaises(ValueError):
            derived_property(0x110000, UCD)

        # In Unicode 9.0, U+08E2 is 'DISALLOWED'. Before Unicode 9.0, it is
        # UNASSIGNED.
        prop = derived_property(0x08E2, UCD)[0]
        if UCD.version >= 9.0:
            self.assertEqual(prop, "DISALLOWED")
        else:
            self.assertEqual(prop, "UNASSIGNED")


class TestPrecisContextRule(unittest.TestCase):
    def test_rule_zero_width_nonjoiner(self):
        # We're going to use a872 and 0622 in some tests. Make sure they aren't
        # combining_virama().
        self.assertFalse(UCD.combining_virama(0xA872))
        self.assertFalse(UCD.combining_virama(0x0622))
        # Valid: combining_virama before
        self.assertTrue(pc.rule_zero_width_nonjoiner("\u094d\u200c", 1, UCD))
        # Invalid: invalid join_type
        self.assertFalse(pc.rule_zero_width_nonjoiner("\ua872\u200c", 1, UCD))
        # Invalid: undefined before
        with self.assertRaises(IndexError):
            pc.rule_zero_width_nonjoiner("\u200c", 0, UCD)
        # Valid: jointype(L J R)
        self.assertTrue(pc.rule_zero_width_nonjoiner("\ua872\u200c\u0622", 1, UCD))
        # Invalid: jointype(R J L)
        self.assertFalse(pc.rule_zero_width_nonjoiner("\u0622\u200c\ua872", 1, UCD))

    def test_rule_zero_width_joiner(self):
        # Valid: combining_virama before
        self.assertTrue(pc.rule_zero_width_joiner("\u094d\u200d", 1, UCD))
        # Invalid: no combining_virama before
        self.assertFalse(pc.rule_zero_width_joiner("A\u200d", 1, UCD))
        # Invalid: no combining_virama before, jointype(L J R)
        self.assertFalse(pc.rule_zero_width_joiner("\ua872\u200d\u0622", 1, UCD))

    def test_rule_middle_dot(self):
        # Valid: 6c b7 6c
        self.assertTrue(pc.rule_middle_dot("\u006c\u00b7\u006c", 1, UCD))
        # Invalid before: 6d b7 6c
        self.assertFalse(pc.rule_middle_dot("\u006d\u00b7\u006c", 1, UCD))
        # Invalid after: 6c b7 6d
        self.assertFalse(pc.rule_middle_dot("\u006c\u00b7\u006d", 1, UCD))
        # Invalid: undefined before
        with self.assertRaises(IndexError):
            pc.rule_middle_dot("\u00b7\u006c", 0, UCD)
        # Invalid: undefined after
        with self.assertRaises(IndexError):
            pc.rule_middle_dot("\u006c\u00b7", 1, UCD)

    def test_rule_greek_keraia(self):
        # Valid: 0375 03ff
        self.assertTrue(pc.rule_greek_keraia("\u0375\u03ff", 0, UCD))
        # Invalid: 0375 1d25
        self.assertFalse(pc.rule_greek_keraia("\u0375\u1d25", 0, UCD))
        # Invalid: undefined after
        with self.assertRaises(IndexError):
            pc.rule_greek_keraia("\u0375", 0, UCD)

    def test_rule_hebrew_punctuation(self):
        # Valid: 0591 05f3
        self.assertTrue(pc.rule_hebrew_punctuation("\u0591\u05f3", 1, UCD))
        # Valid: 0591 05f4
        self.assertTrue(pc.rule_hebrew_punctuation("\u0591\u05f4", 1, UCD))
        # Invalid: 0031 05f3
        self.assertFalse(pc.rule_hebrew_punctuation("\u0031\u05f3", 1, UCD))
        # Invalid: 0031 05f4
        self.assertFalse(pc.rule_hebrew_punctuation("\u0031\u05f4", 1, UCD))
        # Invalid: undefined after
        with self.assertRaises(IndexError):
            pc.rule_hebrew_punctuation("\u05f3", 0, UCD)

    def test_katatana_middle_dot(self):
        # Valid: 0x30fb 0x2e99
        self.assertTrue(pc.rule_katakana_middle_dot("\u30fb\u2e99", 0, UCD))
        # Valid: 0x30f0 0x30fb 0x0021
        self.assertTrue(pc.rule_katakana_middle_dot("\u30f0\u30fb\u0021", 1, UCD))
        # Invalid: 0x30fb 0x3006
        self.assertFalse(pc.rule_katakana_middle_dot("\u30fb\u3006", 0, UCD))
        # Invalid: 0x30fb 0x0021
        self.assertFalse(pc.rule_katakana_middle_dot("\u0021\u30fb", 1, UCD))
        # Invalid: 0x30fb
        self.assertFalse(pc.rule_katakana_middle_dot("\u30fb", 0, UCD))

    def test_arabic_indic(self):
        # Valid: 0x0660 0x0661 0x0662 0x0669
        self.assertTrue(pc.rule_arabic_indic("\u0660\u0661\u0662\u0669", 0, UCD))
        # Invalid: 0x660 0x0661 0x0662 0x06f0
        self.assertFalse(pc.rule_arabic_indic("\u0660\u0661\u0662\u06f0", 0, UCD))

    def test_extended_arabic_indic(self):
        # Valid: 0x06f0 0x06f1 0x06f2 0x06f9
        self.assertTrue(
            pc.rule_extended_arabic_indic("\u06f0\u06f1\u06f2\u06f9", 0, UCD)
        )
        # Invalid: 0x6f0 0x06f1 0x06f2 0x0660
        self.assertFalse(
            pc.rule_extended_arabic_indic("\u06f0\u06f1\u06f2\u0660", 0, UCD)
        )

    def test_context_rule(self):
        def _context_rule(value, offset, ucd):
            return not pc.context_rule_error(value, offset, ucd)

        # 1. rule_zero_width_nonjoiner
        # Valid: combining_virama before
        self.assertTrue(_context_rule("\u094d\u200c", 1, UCD))
        # Invalid: invalid join_type
        self.assertFalse(_context_rule("\ua872\u200c", 1, UCD))
        # Invalid: undefined before
        self.assertFalse(_context_rule("\u200c", 0, UCD))
        # Valid: jointype(L J R)
        self.assertTrue(_context_rule("\ua872\u200c\u0622", 1, UCD))
        # Invalid: jointype(R J L)
        self.assertFalse(_context_rule("\u0622\u200c\ua872", 1, UCD))

        # 2. rule_zero_width_joiner
        # Valid: combining_virama before
        self.assertTrue(_context_rule("\u094d\u200d", 1, UCD))
        # Invalid: no combining_virama before
        self.assertFalse(_context_rule("A\u200d", 1, UCD))
        # Invalid: no combining_virama before, jointype(L J R)
        self.assertFalse(_context_rule("\ua872\u200d\u0622", 1, UCD))

        # 3. rule_middle_dot
        # Valid: 6c b7 6c
        self.assertTrue(_context_rule("\u006c\u00b7\u006c", 1, UCD))
        # Invalid before: 6d b7 6c
        self.assertFalse(_context_rule("\u006d\u00b7\u006c", 1, UCD))
        # Invalid after: 6c b7 6d
        self.assertFalse(_context_rule("\u006c\u00b7\u006d", 1, UCD))
        # Invalid: undefined before
        self.assertFalse(_context_rule("\u00b7\u006c", 0, UCD))
        # Invalid: undefined after
        self.assertFalse(_context_rule("\u006c\u00b7", 1, UCD))

        # 4. rule_greek_keraia
        # Valid: 0375 03ff
        self.assertTrue(_context_rule("\u0375\u03ff", 0, UCD))
        # Invalid: 0375 1d25
        self.assertFalse(_context_rule("\u0375\u1d25", 0, UCD))
        # Invalid: undefined after
        self.assertFalse(_context_rule("\u0375", 0, UCD))

        # 5. rule_hebrew_punctuation
        # Valid: 0591 05f3
        self.assertTrue(_context_rule("\u0591\u05f3", 1, UCD))
        # Valid: 0591 05f4
        self.assertTrue(_context_rule("\u0591\u05f4", 1, UCD))
        # Invalid: 0031 05f3
        self.assertFalse(_context_rule("\u0031\u05f3", 1, UCD))
        # Invalid: 0031 05f4
        self.assertFalse(_context_rule("\u0031\u05f4", 1, UCD))
        # Invalid: undefined after
        self.assertFalse(_context_rule("\u05f3", 0, UCD))
        # Valid: 05EF 05f3 (Unicode >= 11.0)
        self.assertTrue(_context_rule("\u05ef\u05f3", 1, UCD))

        # 6. katakana_middle_dot
        # Valid: 0x30fb 0x2e99
        self.assertTrue(_context_rule("\u30fb\u2e99", 0, UCD))
        # Valid: 0x30f0 0x30fb 0x0021
        self.assertTrue(_context_rule("\u30f0\u30fb\u0021", 1, UCD))
        # Invalid: 0x30fb 0x3006
        self.assertFalse(_context_rule("\u30fb\u3006", 0, UCD))
        # Invalid: 0x30fb 0x0021
        self.assertFalse(_context_rule("\u0021\u30fb", 1, UCD))
        # Invalid: 0x30fb
        self.assertFalse(_context_rule("\u30fb", 0, UCD))
        # Valid: 0x30fb 0x3400 (Unicode >= X)
        self.assertTrue(_context_rule("\u30fb\u3400", 0, UCD))

        # 7. arabic_indic
        # Valid: 0x0660 0x0661 0x0662 0x0669
        self.assertTrue(_context_rule("\u0660\u0661\u0662\u0669", 0, UCD))
        # Invalid: 0x660 0x0661 0x0662 0x06f0
        self.assertFalse(_context_rule("\u0660\u0661\u0662\u06f0", 0, UCD))

        # 8. extended_arabic_indic
        # Valid: 0x06f0 0x06f1 0x06f2 0x06f9
        self.assertTrue(_context_rule("\u06f0\u06f1\u06f2\u06f9", 0, UCD))
        # Invalid: 0x6f0 0x06f1 0x06f2 0x0660
        self.assertFalse(_context_rule("\u06f0\u06f1\u06f2\u0660", 0, UCD))

        # 9. No rule matches.
        with self.assertRaises(KeyError):
            _context_rule("a", 0, UCD)


class TestPrecisUnicodeData(unittest.TestCase):
    def test_width_map(self):
        self.assertEqual(
            UCD.width_map("\uff00\uff01\uff02\uffe3\uffef"), '\uff00!"\u00af\uffef'
        )

    def test_width_map_ffe3(self):
        # U+FFE3 is an interesting edge case. See GH issue #53.
        self.assertEqual(UCD.width_map("\uffe3"), "\u00af")

    def test_width_map_complete(self):
        # Test width_map on complete range: U+FF00 - U+FFEF (inclusive).
        data = "".join(chr(i) for i in range(0xFF00, 0xFFF0))
        expected = (
            b"\\uff00!\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\\\]"
            b"^_`abcdefghijklmnopqrstuvwxyz{|}~\\u2985\\u2986\\u3002\\u300c\\u300d"
            b"\\u3001\\u30fb\\u30f2\\u30a1\\u30a3\\u30a5\\u30a7\\u30a9\\u30e3\\u30e5"
            b"\\u30e7\\u30c3\\u30fc\\u30a2\\u30a4\\u30a6\\u30a8\\u30aa\\u30ab\\u30ad"
            b"\\u30af\\u30b1\\u30b3\\u30b5\\u30b7\\u30b9\\u30bb\\u30bd\\u30bf\\u30c1"
            b"\\u30c4\\u30c6\\u30c8\\u30ca\\u30cb\\u30cc\\u30cd\\u30ce\\u30cf\\u30d2"
            b"\\u30d5\\u30d8\\u30db\\u30de\\u30df\\u30e0\\u30e1\\u30e2\\u30e4\\u30e6"
            b"\\u30e8\\u30e9\\u30ea\\u30eb\\u30ec\\u30ed\\u30ef\\u30f3\\u3099\\u309a"
            b"\\u1160\\u1100\\u1101\\u11aa\\u1102\\u11ac\\u11ad\\u1103\\u1104\\u1105"
            b"\\u11b0\\u11b1\\u11b2\\u11b3\\u11b4\\u11b5\\u111a\\u1106\\u1107\\u1108"
            b"\\u1121\\u1109\\u110a\\u110b\\u110c\\u110d\\u110e\\u110f\\u1110\\u1111"
            b"\\u1112\\uffbf\\uffc0\\uffc1\\u1161\\u1162\\u1163\\u1164\\u1165\\u1166"
            b"\\uffc8\\uffc9\\u1167\\u1168\\u1169\\u116a\\u116b\\u116c\\uffd0\\uffd1"
            b"\\u116d\\u116e\\u116f\\u1170\\u1171\\u1172\\uffd8\\uffd9\\u1173\\u1174"
            b"\\u1175\\uffdd\\uffde\\uffdf\\xa2\\xa3\\xac\\xaf\\xa6\\xa5\\u20a9"
            b"\\uffe7\\u2502\\u2190\\u2191\\u2192\\u2193\\u25a0\\u25cb\\uffef"
        )
        actual = UCD.width_map(data).encode("unicode-escape")
        self.assertEqual(actual, expected)

    def test_replace_whitespace(self):
        self.assertEqual(
            UCD.map_nonascii_space_to_ascii(
                " .\u00a0.\u1680 .\u2000.\u200a.\u202f.\u205f.\u3000"
            ),
            " . .  . . . . . ",
        )

    def test_default_ignorable_code_point(self):
        self.assertTrue(UCD.default_ignorable(0x00AD))
        self.assertFalse(UCD.default_ignorable(0x00AE))

    def test_has_compat(self):
        self.assertFalse(UCD.has_compat(0x31))
        self.assertTrue(UCD.has_compat(0xFF01))
        self.assertTrue(UCD.has_compat(0x212B))

    def test_control(self):
        self.assertFalse(UCD.control(0x20))
        self.assertTrue(UCD.control(0x0A))
        self.assertTrue(UCD.control(0x80))

    def test_noncharacter(self):
        self.assertTrue(UCD.noncharacter(0x02FFFF))
        self.assertTrue(UCD.noncharacter(0xFDEF))
        self.assertFalse(UCD.noncharacter(0xFDF0))

    def test_old_hangul_jamo(self):
        self.assertTrue(UCD.old_hangul_jamo(0xA97C))
        self.assertFalse(UCD.old_hangul_jamo(0xA97D))

    def test_greek_script(self):
        self.assertTrue(UCD.greek_script(0x0373))
        self.assertFalse(UCD.greek_script(0x0374))

    def test_hebrew_script(self):
        self.assertTrue(UCD.hebrew_script(0x05C7))
        self.assertFalse(UCD.hebrew_script(0x05CA))

    def test_hiragana_katakana_han_script(self):
        self.assertTrue(UCD.hiragana_katakana_han_script(0x1F200))
        self.assertFalse(UCD.hiragana_katakana_han_script(0x1F201))
        self.assertTrue(UCD.hiragana_katakana_han_script(0xFF9D))
        self.assertFalse(UCD.hiragana_katakana_han_script(0xFF9E))
        self.assertTrue(UCD.hiragana_katakana_han_script(0x2FD5))
        self.assertFalse(UCD.hiragana_katakana_han_script(0x2FD6))
        self.assertFalse(UCD.hiragana_katakana_han_script(0x3006))
        self.assertFalse(UCD.hiragana_katakana_han_script(0x30FB))

    def test_combining_virama(self):
        self.assertTrue(UCD.combining_virama(0x1714))
        if _PY3_11:
            self.assertTrue(UCD.combining_virama(0x1715))
        else:
            self.assertFalse(UCD.combining_virama(0x1715))
        self.assertFalse(UCD.combining_virama(0x1716))

    def test_arabic_indic(self):
        self.assertTrue(UCD.arabic_indic(0x669))
        self.assertFalse(UCD.arabic_indic(0x66A))

    def test_extended_arabic_indic(self):
        self.assertTrue(UCD.extended_arabic_indic(0x06F9))
        self.assertFalse(UCD.extended_arabic_indic(0x06FA))

    def test_valid_join_type(self):
        # Valid: L J R
        self.assertTrue(UCD.valid_jointype("\ua872\u200c\u0622", 1))
        # Valid: L T J T R
        self.assertTrue(UCD.valid_jointype("\ua872\u00ad\u200c\u00ad\u0622", 2))
        # Valid: D J D
        self.assertTrue(UCD.valid_jointype("\u0620\u200c\u0620", 1))
        # Valid: D T J T D
        self.assertTrue(UCD.valid_jointype("\u0626\u0300\u200c\u0301\u0628", 2))

        # Invalid: R J L
        self.assertFalse(UCD.valid_jointype("\u0622\u200c\ua872", 1))
        # Invalid: R T J T L
        self.assertFalse(UCD.valid_jointype("\u0622\u00ad\u200c\u00ad\ua872", 2))
        # Invalid: J
        self.assertFalse(UCD.valid_jointype("\u200c", 0))
        # Invalid: T J T
        self.assertFalse(UCD.valid_jointype("\u00ad\u200c\u00ad", 1))
        # Invalid: U T J T U
        self.assertFalse(UCD.valid_jointype("\u0031\u0300\u200c\u0301\u0032", 2))

        # Valid: L J R   (Unicode >= 14.0)
        self.assertTrue(UCD.valid_jointype("\U00010d00\u200c\u088e", 1))
        # Valid: L T J T R  (Unicode >= 14.0)
        self.assertTrue(UCD.valid_jointype("\U00010d00\u07fd\u200c\u07fd\u088e", 2))
        # Valid: D J D  (Unicode >= 14.0)
        self.assertTrue(UCD.valid_jointype("\u0886\u200c\u0886", 1))

    def test_version_to_float(self):
        self.assertEqual(_version_to_float("8.0.0"), 8.0)
        self.assertEqual(_version_to_float("6.3.1"), 6.3)
        with self.assertRaises(ValueError):
            _version_to_float("8.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
