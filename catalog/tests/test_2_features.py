"""문제 2 회원가 — 회귀 테스트(지킬 기능). 고치기 전후 모두 통과해야 한다.

정답은 업무 규칙(docs/rules-2.md)으로 계산한 값이고, 데이터는 notes/keep-2.md 「정답 데이터셋」 그대로다.
화면에 보이는 글자(pricing_flow.screen_prices)로만 확인하고, 구현(함수 이름 · 계산식)은 보지 않는다.
장바구니의 골드 단가(4,350원 → 3,920원)는 지금 틀린 알려진 버그라 재현 테스트 C1이 맡는다.
그래서 정가에 버릴 끝자리가 있는 골드 행은 장바구니 칸을 확인하지 않는다.
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _text, screen_prices, set_tier

BANNER_GOLD = "골드 회원 10% 할인"


class MemberPriceFeatureTest(TestCase):
    def setUp(self):
        self.bread = make_category("하드빵", "hard-bread", display_order=1)

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_tier_sees_list_price_everywhere(self):
        # Given: 정답 데이터셋 한 줄 = 한 행 (정가, 등급, 수량, 화면별 정답)
        rows = [
            (4350, "basic", 1, {"list": "4,350원", "detail": "4,350원", "cart_unit": "4,350원",
                                "order_unit": "4,350원", "order_total": "4,350원", "banner": ""}),
            # 골드 행의 장바구니 칸은 C1(알려진 버그)이 맡는다
            (4350, "gold", 1, {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원"}),
            (2995, "basic", 3, {"list": "2,995원", "detail": "2,995원", "cart_unit": "2,995원", "cart_line": "8,985원",
                                "cart_total": "8,985원", "order_unit": "2,995원", "order_total": "8,985원", "banner": ""}),
        ]
        for price, tier, quantity, expected in rows:
            with self.subTest(price=price, tier=tier, quantity=quantity):
                product = make_product(f"정가 {price}원 빵 {tier}{quantity}", self.bread, price=price)
                # When: 등급 선택 → 목록 → 상세 → 장바구니 → 주문을 따라 한다
                seen = screen_prices(self.client, product.slug, quantity=quantity, tier=tier)
                # Then: 화면에 보이는 금액 · 배너
                for screen, value in expected.items():
                    self.assertEqual(seen[screen], value, f"{tier} {price}원 {quantity}개 · {screen}: {seen[screen]!r} (정답 {value!r})")

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floors_to_10won(self):
        # Given: 정답 데이터셋 한 줄 = 한 행. 4,350 × 90 ÷ 100 = 3,915 → 3,910 / 5,000 × 90 ÷ 100 = 4,500 / 2,990 × 90 ÷ 100 = 2,691 → 2,690
        rows = [
            (4350, {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원"}),  # 장바구니는 C1
            (5000, {"list": "4,500원", "detail": "4,500원", "cart_unit": "4,500원", "order_unit": "4,500원"}),
            (2990, {"list": "2,690원", "detail": "2,690원", "order_unit": "2,690원"}),  # 업무 규칙의 예시(장바구니는 C1)
        ]
        for price, expected in rows:
            with self.subTest(price=price):
                product = make_product(f"골드 정가 {price}원 빵", self.bread, price=price)
                # When: 골드 등급으로 화면을 연다
                seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")
                # Then: 화면에 보이는 금액
                for screen, value in expected.items():
                    self.assertEqual(seen[screen], value, f"골드 {price}원 · {screen}: {seen[screen]!r} (정답 {value!r})")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_total_and_order_total(self):
        # Given: 골드 등급, 호두 깜빠뉴(4,350원 → 회원가 3,910원)와 5,000원 빵(회원가 4,500원)
        walnut = make_product("호두 깜빠뉴", self.bread, price=4350)
        butter = make_product("버터 바게트", self.bread, price=5000)
        # When: 한 상품 2개를 주문한다
        seen = screen_prices(self.client, walnut.slug, quantity=2, tier="gold")
        # Then: 3,910 × 2 = 7,820원 (주문 한 줄이라 주문 금액이 곧 줄 금액)
        with self.subTest(case="3,910원 2개"):
            self.assertEqual(seen["order_unit"], "3,910원")
            self.assertEqual(seen["order_total"], "7,820원", f"줄 금액 {seen['order_total']!r} (정답 '7,820원')")
        # When: 3,910원 2개 + 4,500원 1개를 함께 주문한다
        with self.subTest(case="3,910원 2개 + 4,500원 1개"):
            set_tier(self.client, "gold")
            self.client.post("/cart/clear/")
            self.client.post(f"/cart/add/{walnut.slug}/", {"quantity": 2})
            self.client.post(f"/cart/add/{butter.slug}/", {"quantity": 1})
            order_page = self.client.post("/order/", follow=True).content.decode("utf-8")
            # Then: 7,820 + 4,500 = 12,320원
            self.assertEqual(_text(order_page, "order-total"), "12,320원")

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_matches_applied_rate(self):
        # Given: 할인율 10%(설정 그대로)인 골드 등급
        product = make_product("호두 깜빠뉴", self.bread, price=4350)
        # When: 골드 등급으로 상세를 열고 목록 · 장바구니도 연다
        seen = screen_prices(self.client, product.slug, quantity=2, tier="gold")
        # Then: 배너가 「골드 회원 10% 할인」이다
        self.assertEqual(seen["banner"], BANNER_GOLD)
        for url in ("/products/", "/cart/"):
            with self.subTest(url=url):
                self.assertContains(self.client.get(url), BANNER_GOLD)

    # 기능: 헤더의 회원 등급 선택 칸 · 장바구니 개수 · 배너는 상품 화면과 예약 화면에서 같이 보인다 (H1) · F-COMMON-001 · T-COMMON-001-FUNC-001
    def test_h1_header_shared_by_product_and_reservation_screens(self):
        # Given: 호두 깜빠뉴 2개를 장바구니에 담은 뒤, 등급 선택 → 그 화면에 보여야 할 것
        walnut = make_product("호두 깜빠뉴", self.bread, price=4350)
        self.client.post(f"/cart/add/{walnut.slug}/", {"quantity": 2})
        rows = [("gold", True), ("basic", False)]
        for tier, has_banner in rows:
            set_tier(self.client, tier)
            for url in ("/products/", "/reservations/new/"):
                with self.subTest(tier=tier, url=url):
                    # When: 상품 목록 화면과 예약 화면을 연다
                    html = self.client.get(url).content.decode("utf-8")
                    # Then: 같은 장바구니 개수 · 선택된 등급 · 배너
                    self.assertIn("장바구니 (2)", html)
                    selected = re.search(r'<option value="(\w+)"\s+selected', html)
                    self.assertIsNotNone(selected, "등급 선택 칸에서 선택된 등급이 없다")
                    self.assertEqual(selected.group(1), tier)
                    self.assertEqual(f'id="member-banner"' in html, has_banner)
                    if has_banner:
                        self.assertIn(BANNER_GOLD, html)
