import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import unicodedata
from unittest.mock import patch

from precis_i18n import get_profile
from precis_i18n import unicode as database


class TestVersionedUnicode(unittest.TestCase):
    def test_native_profiles_do_not_load_the_bundled_adapter(self):
        subprocess.run(
            [sys.executable, '-I', '-c',
             'import sys; sys.path.insert(0, sys.argv[1]); from precis_i18n import get_profile; '
             'get_profile("UsernameCaseMapped").enforce("Example"); '
             'assert "precis_i18n._unicode_versioned" not in sys.modules',
             str(Path(database.__file__).resolve().parents[1])],
            check=True,
        )

    def test_factory_and_cache(self):
        legacy = database.UnicodeData()
        self.assertIsInstance(legacy, database.UnicodeDataLegacy)
        self.assertIsInstance(legacy, database.AbstractUnicodeData)
        first = database.UnicodeData(unicode_version='17.0.0')
        self.assertIsInstance(first, database.UnicodeDataVersioned)
        self.assertIsInstance(first, database.AbstractUnicodeData)
        self.assertIs(first, database.UnicodeData(unicode_version='17.0.0'))
        self.assertIsNot(first, database.UnicodeData(unicode_version='18.0.0'))
        with self.assertRaises(ValueError):
            database.UnicodeData(unicode_version='16.0.0')
        with self.assertRaises(ValueError):
            get_profile('OpaqueString', unicodedata=unicodedata, unicode_version='17.0.0')

    def test_legacy_and_bundled_tables_are_independent(self):
        legacy = database.UnicodeData()
        bundled = database.UnicodeData(unicode_version='17.0.0')
        with patch.object(database, '_DEFAULT_IGNORABLE', ()):
            self.assertFalse(legacy.default_ignorable(0x034F))
            self.assertTrue(bundled.default_ignorable(0x034F))

    def test_concurrent_profiles_can_share_bundled_data(self):
        def enforce(value):
            return get_profile('UsernameCaseMapped', unicode_version='18.0.0').enforce(value)

        fixture = ['Élise', 'ΟΣ', 'ｶﾞ', 'ب\u200cب'] * 8
        expected = ['élise', 'ος', 'ガ', 'ب\u200cب'] * 8
        with ThreadPoolExecutor(max_workers=4) as executor:
            self.assertEqual(list(executor.map(enforce, fixture)), expected)

    def test_unicode_generations_differ_for_new_assignments(self):
        cp = '\u05c8'
        self.assertEqual(database.UnicodeData(unicode_version='17.0.0').category(cp), 'Cn')
        self.assertNotEqual(database.UnicodeData(unicode_version='18.0.0').category(cp), 'Cn')

    def test_selected_data_do_not_delegate_to_the_runtime_database(self):
        with patch.object(unicodedata, 'normalize', side_effect=AssertionError), patch.object(
            unicodedata, 'category', side_effect=AssertionError
        ), patch.object(unicodedata, 'bidirectional', side_effect=AssertionError):
            for version in ('17.0.0', '18.0.0'):
                with self.subTest(version=version):
                    profile = get_profile('UsernameCaseMapped', unicode_version=version)
                    self.assertEqual(profile.name, 'UsernameCaseMapped')
                    self.assertEqual(profile.unicode_version, version)
                    self.assertEqual(profile.unicode_source, 'built-in')
                    self.assertEqual(profile.enforce('\ua7ceÉ'), '\ua7cfé')
                    self.assertEqual(profile.enforce('L·L'), 'l·l')
                    self.assertEqual(profile.enforce('Kevin'), 'kevin')
                    self.assertEqual(profile.enforce('ب\u200cب'), 'ب\u200cب')
                    self.assertEqual(profile.enforce('ｶﾞ'), 'ガ')
                    self.assertEqual(profile.enforce('ΟΣ'), 'ος')
                    with self.assertRaisesRegex(UnicodeEncodeError, 'bidi_rule'):
                        profile.enforce('aא')
                    self.assertEqual(profile.base.ucd.width_map('\uffe3'), '\u00af')

    def test_normalization_and_case_rules(self):
        data = database.UnicodeData(unicode_version='17.0.0')
        self.assertEqual(data.normalize('NFC', '\u1100\u1161\u11a8'), '\uac01')
        self.assertEqual(data.normalize('NFC', 'x\u0315\u0300'), 'x\u0300\u0315')
        self.assertEqual(data.normalize('NFC', 'A\u0305\u0301'), 'A\u0305\u0301')
        self.assertEqual(data.normalize('NFKC', '①\ufb03'), '1ffi')
        self.assertEqual(data.normalize('NFD', 'Å\uac01'), 'A\u030a\u1100\u1161\u11a8')
        self.assertEqual(data.normalize('NFKD', '\ufb03'), 'ffi')
        self.assertEqual(data.lower('İΣ.Α ΧΣ.'), 'i\u0307σ.α χς.')
        self.assertEqual(data.normalize('NFC', '\ud800'), '\ud800')
