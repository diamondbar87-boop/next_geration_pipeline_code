"""문제 3 픽업 예약 — 회귀 테스트(지킬 기능). 고치기 전후 모두 통과해야 한다.

정답은 업무 규칙(docs/rules-3.md)의 결정 테이블로 계산한 값이고, 데이터는 notes/keep-3.md 「정답 데이터셋」 그대로다.
화면의 결과 문구와 저장된 건수로만 확인하고, 구현(함수 이름 · 쿼리 모양)은 보지 않는다.
지금 시각은 2026-12-01(화) 14:00으로 고정한다. 픽업 날짜는 화~토로 잡는다(월 · 일은 재현 테스트 C1이 맡는다).
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
DONE = "예약 완료: 확인 번호 P00001"
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_QTY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_LIMIT_2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class PickupFeatureTest(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread", display_order=1), slug=SLUG)

    def status_rows(self, html):
        """「예약 현황」 표의 행을 칸 이름별 글자로 읽는다."""
        table = re.search(r'id="reservation-status".*?</table>', html, flags=re.S).group(0)
        return [
            {col: " ".join(text.split()) for col, text in re.findall(r'data-col="(\w+)">(.*?)</td>', row, flags=re.S)}
            for row in re.findall(r"<tr>(.*?)</tr>", table, flags=re.S)
            if "data-col" in row
        ]

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_valid_reservation_saved_with_notification(self):
        # Given: 수요일(12-02) 11:00, 2개 — 규칙을 모두 지킨다(결정 테이블 E1)
        with frozen_now(NOW):
            # When: 예약한다
            result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", "11:00")
        # Then: 예약 완료 문구, 예약 1건 · 알림 1건
        self.assertEqual(result["message"], DONE)
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_hours_until_30min_before_close(self):
        # Given: 본점 08:00~20:00, 정답 데이터셋 4줄(받는 값 19:30 · 08:00, 한 칸 넘은 값 19:31 · 07:59)
        cases = [("19:30", True), ("19:31", False), ("08:00", True), ("07:59", False)]
        with frozen_now(NOW):
            for pickup_time, accepted in cases:
                with self.subTest(pickup_time=pickup_time):
                    before = saved_counts()
                    # When: 12-02(수) 그 시각에 2개를 예약한다
                    result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", pickup_time)
                    # Then: 받으면 예약 완료 · 1건 늘어남, 아니면 안내 문구 · 저장 없음
                    after = saved_counts()
                    if accepted:
                        self.assertTrue(result["ok"], f"{pickup_time} 예약 → 「{result['message']}」(예약 완료여야 한다)")
                        self.assertEqual(after["reservations"], before["reservations"] + 1)
                    else:
                        self.assertEqual(result["message"], MSG_HOURS)
                        self.assertEqual(after, before)

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_pickup_at_least_two_hours_from_now(self):
        # Given: 지금 14:00(12-01 화). 정확히 2시간 뒤 16:00은 받고 15:59는 안내
        cases = [("16:00", True), ("15:59", False)]
        with frozen_now(NOW):
            for pickup_time, accepted in cases:
                with self.subTest(pickup_time=pickup_time):
                    before = saved_counts()
                    # When: 오늘(12-01) 그 시각에 2개를 예약한다
                    result = reserve(self.client, self.store, SLUG, 2, "2026-12-01", pickup_time)
                    # Then
                    after = saved_counts()
                    if accepted:
                        self.assertTrue(result["ok"], f"{pickup_time} 예약 → 「{result['message']}」(예약 완료여야 한다)")
                        self.assertEqual(after["reservations"], before["reservations"] + 1)
                    else:
                        self.assertEqual(result["message"], MSG_LEAD)
                        self.assertEqual(after, before)

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_pickup_date_within_seven_days(self):
        # Given: 오늘 12-01. 7일째 12-08(화)은 받고 8일째 12-09(수)는 안내
        cases = [("2026-12-08", True), ("2026-12-09", False)]
        with frozen_now(NOW):
            for pickup_date, accepted in cases:
                with self.subTest(pickup_date=pickup_date):
                    before = saved_counts()
                    # When: 그 날 11:00에 2개를 예약한다
                    result = reserve(self.client, self.store, SLUG, 2, pickup_date, "11:00")
                    # Then
                    after = saved_counts()
                    if accepted:
                        self.assertTrue(result["ok"], f"{pickup_date} 예약 → 「{result['message']}」(예약 완료여야 한다)")
                        self.assertEqual(after["reservations"], before["reservations"] + 1)
                    else:
                        self.assertEqual(result["message"], MSG_DAYS)
                        self.assertEqual(after, before)

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten(self):
        # Given: 받는 값 1개 · 10개, 한 칸 넘은 값 0개 · 11개 (하루 한도 20 안에서)
        cases = [(1, True), (10, True), (0, False), (11, False)]
        with frozen_now(NOW):
            for quantity, accepted in cases:
                with self.subTest(quantity=quantity):
                    before = saved_counts()
                    # When: 12-02(수) 11:00에 그 수량을 예약한다
                    result = reserve(self.client, self.store, SLUG, quantity, "2026-12-02", "11:00")
                    # Then
                    after = saved_counts()
                    if accepted:
                        self.assertTrue(result["ok"], f"{quantity}개 예약 → 「{result['message']}」(예약 완료여야 한다)")
                        self.assertEqual(after["reservations"], before["reservations"] + 1)
                    else:
                        self.assertEqual(result["message"], MSG_QTY)
                        self.assertEqual(after, before)

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_over_daily_limit_rejected_with_remaining_count(self):
        # Given: 한도 12개, 12-02 11:00에 이미 10개(같은 시각)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)
        Reservation.objects.create(
            store=self.store, product=self.product, quantity=10, pickup_at=at("2026-12-02 11:00"), created_at=at("2026-12-01 13:00")
        )
        with frozen_now(NOW):
            # When · Then: 한 칸 넘은 3개는 거절(남은 수량 2개), 이어서 딱 채우는 2개는 받는다 — 거절을 먼저 해 합계가 달라지지 않게 한다
            with self.subTest(quantity=3):
                before = saved_counts()
                result = reserve(self.client, self.store, SLUG, 3, "2026-12-02", "11:00")
                self.assertEqual(result["message"], MSG_LIMIT_2)
                self.assertEqual(saved_counts(), before)
            with self.subTest(quantity=2):
                before = saved_counts()
                result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", "11:00")
                self.assertTrue(result["ok"], f"10 + 2 = 12(한도) → 「{result['message']}」(예약 완료여야 한다)")
                self.assertEqual(saved_counts()["reservations"], before["reservations"] + 1)

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_only_highest_priority_message_shown(self):
        # Given: 규칙을 함께 어긴 입력. 앞 줄은 정답 데이터셋, 뒤 두 줄은 제약 1의 순서(수량 → 날짜 범위 → 휴무 → 영업시간 → 2시간 → 한도)로 계산
        cases = [
            ("수량 11 + 8일째 + 07:59", 11, "2026-12-09", "07:59", MSG_QTY),
            ("8일째 + 07:59", 2, "2026-12-09", "07:59", MSG_DAYS),
            ("오늘 07:59(영업시간 밖 + 2시간 안)", 2, "2026-12-01", "07:59", MSG_HOURS),
        ]
        with frozen_now(NOW):
            for label, quantity, pickup_date, pickup_time, expected in cases:
                with self.subTest(case=label):
                    # When: 예약한다
                    result = reserve(self.client, self.store, SLUG, quantity, pickup_date, pickup_time)
                    # Then: 가장 높은 우선순위의 안내 하나만 보이고 저장은 없다
                    self.assertEqual(result["message"], expected)
                    self.assertEqual(saved_counts(), {"reservations": 0, "notifications": 0})

    # 기능: 예약 화면 아래 「예약 현황」 표가 날짜 · 매장 · 상품별 합계와 한도를 보인다 (S1) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    def test_s1_status_table_shows_total_and_limit(self):
        # Given: 본점 · 호두 깜빠뉴 한도 12개, 12-02 11:00에 10개 예약
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)
        with frozen_now(NOW):
            self.assertTrue(reserve(self.client, self.store, SLUG, 10, "2026-12-02", "11:00")["ok"])
            # When: 예약 화면을 연다
            html = self.client.get("/reservations/new/").content.decode("utf-8")
        # Then: 그날 합계 10개 · 한도 12개가 한 행으로 보이고 「한도 초과」는 없다
        rows = self.status_rows(html)
        self.assertEqual(len(rows), 1, f"현황 표 {len(rows)}행(1행이어야 한다)")
        self.assertEqual(rows[0]["date"], "12-02(수)")
        self.assertEqual(rows[0]["store"], "본점 (08:00~20:00, 월요일 휴무)")
        self.assertEqual(rows[0]["product"], "호두 깜빠뉴")
        self.assertEqual(rows[0]["total"], "10개")
        self.assertEqual(rows[0]["limit"], "12개")
        self.assertNotIn("한도 초과", html)

    # 기능: 예약 화면과 예약 완료 화면이 오류 없이 열린다 (H1) · F-COMMON-002 · T-COMMON-002-FUNC-001
    def test_h1_reservation_and_done_screens_open(self):
        with frozen_now(NOW):
            # Given · When: 예약 화면을 연다(GET)
            with self.subTest(screen="예약 화면"):
                response = self.client.get("/reservations/new/")
                # Then: 200 · 예약 폼이 보인다
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'id="reservation-form"')
            # Given · When: 예약에 성공한다
            with self.subTest(screen="예약 완료 화면"):
                result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", "11:00")
                # Then: 200 · 「예약 완료: 확인 번호 …」 화면이 열린다
                self.assertEqual(result["status"], 200)
                self.assertEqual(result["message"], DONE)
