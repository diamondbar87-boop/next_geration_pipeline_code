"""문제 1 상품 목록 — 재현 테스트. 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다."""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_category, make_products, make_store

MAX_QUERIES = 8


class ProductListQueryTest(TestCase):
    def count_queries(self):
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get("/products/")
        self.assertEqual(response.status_code, 200)
        return len(captured.captured_queries)

    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_independent_of_product_count(self):
        category = make_category("대량", "bulk", display_order=1)
        stores = [make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)]
        make_products(5, category, stores)
        few = self.count_queries()
        make_products(20, category, stores)
        many = self.count_queries()
        message = f"상품 5개 → 쿼리 {few}개, 상품 25개 → 쿼리 {many}개({many - few}개 증가)"
        self.assertEqual(many, few, message + " — 상품 수와 무관해야 한다")
        self.assertLessEqual(many, MAX_QUERIES, message + f" — {MAX_QUERIES}개 이하여야 한다")
