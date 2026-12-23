"""문제 1 상품 목록 — 회귀 테스트(지킬 기능). 고치기 전후 모두 통과해야 한다.

정답은 업무 규칙(docs/rules-1.md)으로 계산한 값이고, 데이터는 notes/keep-1.md 「정답 데이터셋」 그대로다.
화면에 보이는 글자(read_rows)로만 확인하고, 구현(쿼리 모양 · 함수 이름)은 보지 않는다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

RATING_HEAD = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


class ProductListFeatureTest(TestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake", display_order=1)

    def rows(self, url="/products/"):
        return read_rows(self.client.get(url).content)

    def row(self, name):
        return by_name(self.rows())[name]

    def detail_rating(self, product):
        html = self.client.get(f"/products/{product.slug}/").content.decode("utf-8")
        found = RATING_HEAD.search(html)
        return " ".join(found.group(1).split()) if found else None

    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products_listed(self):
        for i in range(5):
            make_product(f"판매 상품 {i}", self.cake)
        make_product("판매 중지 상품", self.cake, is_active=False)
        listed = names(self.rows())
        self.assertEqual(len(listed), 5, f"판매 중 5개 + 판매 중지 1개 → {len(listed)}줄(5줄이어야 한다)")
        self.assertNotIn("판매 중지 상품", listed, "판매 중지 상품이 목록에 보인다")

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_then_product_name(self):
        bread = make_category("식빵", "bread", display_order=2)  # 종류를 표시 순서와 거꾸로 등록한다(식빵 먼저)
        cake = make_category("케이크", "cake-r2", display_order=1)
        make_product("호두 롤", cake)  # 상품도 이름순과 다르게 등록한다
        make_product("우유 식빵", bread)
        make_product("녹차 롤", cake)
        self.assertEqual(names(self.rows()), ["녹차 롤", "호두 롤", "우유 식빵"])

    # 상품 목록의 「종류」 칸 (새 기능)
    def test_r2_category_column_shows_category_name(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("녹차 롤", self.cake)
        make_product("호두 롤", self.cake)
        make_product("우유 식빵", bread)
        self.assertEqual([r["category"] for r in self.rows()], ["케이크", "케이크", "식빵"])

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_exactly_three_ingredients_all_shown(self):
        make_product("재료 셋", self.cake, ingredients=["달걀", "버터", "설탕"])
        self.assertEqual(self.row("재료 셋")["ingredients"], "달걀, 버터, 설탕", "재료 3개 → 3개 모두(「외 0개」 없이)")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_four_ingredients_shows_three_and_one_more(self):
        make_product("재료 넷", self.cake, ingredients=["달걀", "버터", "설탕", "우유"])
        self.assertEqual(self.row("재료 넷")["ingredients"], "달걀, 버터, 설탕 외 1개", "재료 4개 → 3개 + 「외 1개」")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_sorted_by_name(self):
        make_product("순서 섞임", self.cake, ingredients=["호두", "버터", "밀가루"])  # 이름순과 다르게 넣는다
        self.assertEqual(self.row("순서 섞임")["ingredients"], "밀가루, 버터, 호두", "넣은 순서가 아니라 가나다순이어야 한다")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_five_ingredients_rule_example(self):
        make_product("재료 다섯", self.cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        self.assertEqual(self.row("재료 다섯")["ingredients"], "달걀, 밀가루, 버터 외 2개")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_zero_and_one_stock_boundary(self):
        store = make_store("본점")
        make_product("재고 0", self.cake, stocks=[(store, 0)])
        make_product("재고 1", self.cake, stocks=[(store, 1)])
        rows = by_name(self.rows())
        self.assertEqual(rows["재고 0"]["stock"], "품절", "영업 매장 재고 0개 → 「품절」")
        self.assertEqual(rows["재고 1"]["stock"], "1개", "영업 매장 재고 1개 → 「1개」")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_closed_store_stock_excluded(self):
        main, gangnam, suwon = make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)
        make_product("섞인 재고", self.cake, stocks=[(main, 3), (gangnam, 4), (suwon, 10)])
        make_product("휴업만 재고", self.cake, stocks=[(suwon, 5)])
        rows = by_name(self.rows())
        self.assertEqual(rows["섞인 재고"]["stock"], "7개", "영업 3 + 영업 4 + 휴업 10 → 「7개」(휴업 매장은 빼야 한다)")
        self.assertEqual(rows["휴업만 재고"]["stock"], "품절", "휴업 매장에만 재고 5개 → 「품절」")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_stock_not_inflated_by_reviews(self):
        main, gangnam, suwon = make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)
        make_product("리뷰 있는 상품", self.cake, stocks=[(main, 3), (gangnam, 4), (suwon, 10)], reviews=[4, 5, 3])
        self.assertEqual(self.row("리뷰 있는 상품")["stock"], "7개", "리뷰 3개가 있어도 재고 합계는 「7개」(리뷰 수만큼 부풀면 안 된다)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_hidden_excluded_and_half_rounds_up(self):
        make_product("별점 상품", self.cake, reviews=[4, 4, 5, 4, (1, True)])
        self.assertEqual(self.row("별점 상품")["rating"], "4.3 (4)", "보이는 4·4·5·4 → 평균 4.25 → 5 이상 올림 「4.3 (4)」, 숨김 1점은 뺀다")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_zero_one_and_hidden_only_reviews(self):
        make_product("리뷰 0", self.cake)
        make_product("리뷰 1", self.cake, reviews=[5])
        make_product("숨김만", self.cake, reviews=[(1, True)])
        rows = by_name(self.rows())
        self.assertEqual(rows["리뷰 0"]["rating"], "리뷰 없음", "리뷰 0개 → 「리뷰 없음」")
        self.assertEqual(rows["리뷰 1"]["rating"], "5.0 (1)", "리뷰 1개(5점) → 「5.0 (1)」")
        self.assertEqual(rows["숨김만"]["rating"], "리뷰 없음", "숨김 리뷰만 1개 → 「리뷰 없음」")

    # 상품 상세의 리뷰 머리에 보이는 별점 (R5)
    def test_r5_detail_rating_same_rule(self):
        rated = make_product("상세 별점", self.cake, reviews=[4, 4, 5, 4, (1, True)])
        empty = make_product("상세 리뷰 없음", self.cake)
        self.assertEqual(self.detail_rating(rated), "4.3 (4)", "상세 리뷰 머리: 보이는 4·4·5·4 + 숨김 1 → 「4.3 (4)」")
        self.assertEqual(self.detail_rating(empty), "리뷰 없음", "상세 리뷰 머리: 리뷰 0개 → 「리뷰 없음」")

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        make_product("링크 상품", self.cake, slug="cake-001")
        href = self.row("링크 상품")["href"]
        self.assertEqual(href, "/products/cake-001/")
        response = self.client.get(href)
        self.assertEqual(response.status_code, 200, f"{href} 를 열면 200이어야 한다")
        self.assertContains(response, "링크 상품")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_change_shows_on_next_request(self):
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("재고 변경", self.cake, stocks=[(main, 3), (gangnam, 4)])
        self.assertEqual(self.row("재고 변경")["stock"], "7개")
        Stock.objects.filter(product=product, store=main).update(quantity=8)
        self.assertEqual(self.row("재고 변경")["stock"], "12개", "본점 3 → 8로 바꾼 뒤 다시 열면 「12개」(8 + 4) — 예전 값이 보이면 안 된다")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_review_change_shows_on_next_request(self):
        product = make_product("리뷰 변경", self.cake, reviews=[4])
        self.assertEqual(self.row("리뷰 변경")["rating"], "4.0 (1)")
        Review.objects.create(product=product, rating=5)
        self.assertEqual(self.row("리뷰 변경")["rating"], "4.5 (2)", "5점 리뷰를 더한 뒤 다시 열면 「4.5 (2)」 — 예전 값이 보이면 안 된다")
