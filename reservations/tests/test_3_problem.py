"""문제 3 픽업 예약 — 재현 테스트. 고치기 전에는 실패하는 것이 정상이고, 고친 뒤 통과해야 한다.

정답은 업무 규칙(docs/rules-3.md RP1 · RP6와 결정 테이블 E2 · E3 · E8 · E9)으로 계산한 값이다. 지금 화면의 결과를 베끼지 않는다.
지금 시각은 2026-12-01(화) 14:00으로 고정한다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
MSG_CLOSED_MON = "선택한 날(월요일)은 본점 휴무일입니다."
MSG_LIMIT_2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class PickupProblemTest(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)  # 월요일 휴무
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread", display_order=1), slug=SLUG)

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_rejected_and_other_days_accepted(self):
        # Given: 본점은 월요일 휴무. 월요일 12-07 11:00 · 일요일 12-06 11:00에 각각 2개 (결정 테이블 E2 · E3)
        with frozen_now(NOW):
            # When · Then: 월요일은 휴무 안내로 거절하고 저장 0건
            with self.subTest(day="12-07(월)"):
                result = reserve(self.client, self.store, SLUG, 2, "2026-12-07", "11:00")
                self.assertEqual(result["message"], MSG_CLOSED_MON)
                self.assertEqual(saved_counts(), {"reservations": 0, "notifications": 0})
            # When · Then: 휴무가 아닌 일요일은 예약 완료, 1건 · 알림 1건 저장
            with self.subTest(day="12-06(일)"):
                result = reserve(self.client, self.store, SLUG, 2, "2026-12-06", "11:00")
                self.assertTrue(result["ok"], f"일요일 픽업 → 「{result['message']}」(예약 완료여야 한다)")
                self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_whole_day_across_times(self):
        # Given: 한도 12개. 12-02 11:00에 10개가 있고, 12-05 11:00에도 10개가 있다(다른 날)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)
        for pickup_at in ("2026-12-02 11:00", "2026-12-05 11:00"):
            Reservation.objects.create(
                store=self.store, product=self.product, quantity=10, pickup_at=at(pickup_at), created_at=at("2026-12-01 13:00")
            )
        with frozen_now(NOW):
            # When · Then: 12-02 12:00에 3개 — 10 + 3 > 12라 남은 수량 2개 안내로 거절(저장 없음)
            with self.subTest(case="12:00 3개(한도 초과)"):
                before = saved_counts()
                result = reserve(self.client, self.store, SLUG, 3, "2026-12-02", "12:00")
                self.assertEqual(result["message"], MSG_LIMIT_2)
                self.assertEqual(saved_counts(), before)
            # When · Then: 12-02 12:00에 2개 — 10 + 2 = 12라 한도를 딱 채워 받는다
            with self.subTest(case="12:00 2개(한도 딱 채움)"):
                before = saved_counts()
                result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", "12:00")
                self.assertTrue(result["ok"], f"10 + 2 = 12(한도) → 「{result['message']}」(예약 완료여야 한다)")
                self.assertEqual(saved_counts()["reservations"], before["reservations"] + 1)
            # When · Then: 다른 날(12-05)의 10개는 세지 않는다 — 12-04 12:00에 10개는 받는다
            with self.subTest(case="다른 날 예약은 세지 않는다"):
                before = saved_counts()
                result = reserve(self.client, self.store, SLUG, 10, "2026-12-04", "12:00")
                self.assertTrue(result["ok"], f"12-04에는 예약이 없다 → 「{result['message']}」(예약 완료여야 한다)")
                self.assertEqual(saved_counts()["reservations"], before["reservations"] + 1)
