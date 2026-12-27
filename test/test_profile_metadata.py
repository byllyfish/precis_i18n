import unittest
import unicodedata
from types import SimpleNamespace

from precis_i18n import get_profile


class TestProfileMetadata(unittest.TestCase):
    def test_native_data_for_profiles_and_base_classes(self):
        for name in ('UsernameCaseMapped', 'OpaqueString', 'IdentifierClass', 'FreeFormClass'):
            with self.subTest(name=name):
                profile = get_profile(name)
                self.assertEqual(profile.name, name)
                self.assertEqual(profile.unicode_version, unicodedata.unidata_version)
                self.assertEqual(profile.unicode_source, 'python')
                with self.assertRaises(AttributeError):
                    profile.unicode_version = '0.0.0'
                with self.assertRaises(AttributeError):
                    profile.unicode_source = 'test'

    def test_alternate_data_source(self):
        data = SimpleNamespace(
            __name__='unicodedata2',
            unidata_version=unicodedata.unidata_version,
            category=unicodedata.category,
            combining=unicodedata.combining,
            bidirectional=unicodedata.bidirectional,
            normalize=unicodedata.normalize,
        )
        profile = get_profile('UsernameCaseMapped', unicodedata=data)
        self.assertEqual(profile.unicode_source, 'unicodedata2')
        self.assertEqual(profile.unicode_version, data.unidata_version)
        self.assertEqual(profile.enforce('Example'), 'example')
        data.__name__ = 'application_provider'
        self.assertEqual(get_profile('IdentifierClass', unicodedata=data).unicode_source, 'custom')
