"""문제 3의 기능 · 테스트 ID 검사. 공통 로직은 catalog/tests/ids.py."""

from django.test import SimpleTestCase

from catalog.tests import ids


class Problem3IdTest(SimpleTestCase):
    def test_id_format_and_unique(self):
        self.assertEqual(ids.check_format_and_unique(), [])

    def test_map_matches_test_comments(self):
        self.assertEqual(ids.check_map_vs_tests(3), [])

    def test_checklist_ids_exist_in_map(self):
        self.assertEqual(ids.check_checklist(3), [])
