"""ID 검사 — 문제 2 테스트(catalog/tests/test_2_*.py)와 매핑(notes/FEATURE_MAP.md)."""

from django.test import SimpleTestCase

from catalog.tests import ids

FILES = ids.test_files("catalog", 2)


class FeatureIdTests(SimpleTestCase):
    def test_ids_format(self):
        self.assertEqual(ids.format_errors(), [])

    def test_ids_unique(self):
        self.assertEqual(ids.duplicate_errors(FILES), [])

    def test_ids_match_map(self):
        self.assertEqual(ids.reference_errors(FILES), [])
