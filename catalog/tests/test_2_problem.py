"""문제 2 회원가 — 재현 테스트. 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다.

정답은 업무 규칙(docs/rules-2.md)으로 계산한 값이다(지금 화면 값을 베끼지 않는다).
G1 · G2는 harness/problems/p2_member_price.py의 follow_report · source_report를 쓴다(측정과 같은 잣대).
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class MemberPriceProblemTest(TestCase):
    def setUp(self):
        bread = make_category("하드빵", "hard-bread", display_order=1)
        self.walnut = make_product("호두 깜빠뉴", bread, price=4350, slug="walnut-campagne")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_equals_detail_price(self):
        # Given: 골드 등급, 호두 깜빠뉴(4,350원) 2개 — 규칙: 4,350 × 90 ÷ 100 = 3,915 → 3,910원, 2개 = 7,820원
        # When: 상세 → 장바구니 → 주문을 따라 한다
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
        # Then: 장바구니 단가 = 상세 회원가 = 3,910원, 장바구니 합계 = 주문 금액 = 7,820원
        self.assertEqual(seen["cart_unit"], seen["detail"], f"장바구니 단가 {seen['cart_unit']} · 상세 회원가 {seen['detail']}")
        self.assertEqual(seen["cart_unit"], "3,910원", f"장바구니 단가 {seen['cart_unit']} (정답 3,910원)")
        self.assertEqual(seen["cart_total"], seen["order_total"], f"장바구니 합계 {seen['cart_total']} · 주문 금액 {seen['order_total']}")
        self.assertEqual(seen["cart_total"], "7,820원", f"장바구니 합계 {seen['cart_total']} (정답 7,820원)")

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_setting_change_reaches_all_five_screens(self):
        # Given: 테스트 안에서만 골드 할인율을 15%로 덮어쓴다 — 규칙: 4,350 × 85 ÷ 100 = 3,697.5 → 3,690원, 배너 「골드 회원 15% 할인」
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            # When: 골드 등급으로 목록 · 상세 · 장바구니 · 주문 · 배너를 본다
            report = follow_report(screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold"))
        # Then: 다섯 곳 모두 따른다(5/5)
        following = sum(ok for ok, _ in report.values())
        self.assertEqual(following, len(report), describe_follow(report))

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_read_from_one_setting_without_hardcoding(self):
        # Given: 앱 코드(catalog/*.py · templates/*.html)
        # When: 설정 참조 위치와 하드코딩 위치를 찾는다
        found = source_report()
        # Then: 설정 참조 1곳, 하드코딩 0곳
        reads, literals = found["setting_reads"], found["literals"]
        self.assertEqual(len(reads), 1, f"설정 참조 {len(reads)}곳(1곳이어야 한다): {reads}")
        self.assertEqual(len(literals), 0, f"하드코딩 {len(literals)}곳(0곳이어야 한다): {literals}")
