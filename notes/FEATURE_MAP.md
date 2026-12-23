# 기능–코드–테스트 매핑

한 행 = 기능 하나. 바꾼 파일을 「코드」 칸에서 찾아 그 기능의 「테스트」만 먼저 돌린다. 규칙은 `CLAUDE.md` 「공통 규칙」(선별 규칙 · 매핑 유지 규칙)이다.

- 코드 칸의 「공용」 = 모든 화면이 실행하는 파일이다. 공용이거나 이 표에 없는 파일을 바꾸면 전부 돌린다.
- 테스트 칸은 `테스트 ID → 테스트 이름`이다. 비어 있으면(아직 테스트 전인 기능) ID 검사가 건너뛴다.
- 문제 칸 = `문제 번호 · 검증 기준 번호`(`harness/CONTRACT-N.md`의 표 번호).
- 문제 2 · 3의 행은 2단계(코드)와 3단계(테스트)에 채운다. 이 파일은 메인 대화가 한 번에 적는다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 문제 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | catalog/views.py:product_list | T-CATALOG-001-FUNC-001 → test_r1_only_active_products_listed | 1 · R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열하고 종류 칸을 보인다 | catalog/views.py:product_list · templates/catalog/product_list.html | T-CATALOG-002-FUNC-001 → test_r2_category_order_then_product_name<br>T-CATALOG-002-FUNC-002 → test_r2_category_column_shows_category_name | 1 · R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고 더 있으면 「외 N개」로 줄인다 | catalog/models.py:Product.ingredient_names · templates/catalog/product_list.html | T-CATALOG-003-FUNC-001 → test_r3_exactly_three_ingredients_all_shown<br>T-CATALOG-003-FUNC-002 → test_r3_four_ingredients_shows_three_and_one_more<br>T-CATALOG-003-FUNC-003 → test_r3_ingredients_sorted_by_name<br>T-CATALOG-003-FUNC-004 → test_r3_five_ingredients_rule_example | 1 · R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고 0이면 「품절」로 보인다 | catalog/models.py:Product.stock_total · catalog/models.py:ProductQuerySet.with_list_summary | T-CATALOG-004-FUNC-001 → test_r4_zero_and_one_stock_boundary<br>T-CATALOG-004-FUNC-002 → test_r4_closed_store_stock_excluded<br>T-CATALOG-004-FUNC-003 → test_r4_stock_not_inflated_by_reviews | 1 · R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고(목록 · 상세) 없으면 「리뷰 없음」이다 | catalog/models.py:Product.rating_summary · catalog/shop_views.py:product_detail · templates/catalog/product_detail.html | T-CATALOG-005-FUNC-001 → test_r5_hidden_excluded_and_half_rounds_up<br>T-CATALOG-005-FUNC-002 → test_r5_zero_one_and_hidden_only_reviews<br>T-CATALOG-005-FUNC-003 → test_r5_detail_rating_same_rule | 1 · R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | templates/catalog/product_list.html · catalog/shop_views.py:product_detail | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail | 1 · R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | catalog/views.py:product_list · catalog/models.py:ProductQuerySet.with_list_summary | T-CATALOG-007-FUNC-001 → test_r7_stock_change_shows_on_next_request<br>T-CATALOG-007-FUNC-002 → test_r7_review_change_shows_on_next_request | 1 · R7 |
| F-CATALOG-008 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | catalog/views.py:product_list · catalog/models.py:ProductQuerySet.with_list_summary | T-CATALOG-008-REG-001 → test_g1_query_count_independent_of_product_count | 1 · G1 |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | catalog/templatetags/member.py:member_price · catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create | T-PRICING-001-FUNC-001 → test_p1_basic_tier_sees_list_price_everywhere | 2 · P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | catalog/templatetags/member.py:member_price · catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create | T-PRICING-002-FUNC-001 → test_p2_gold_price_floors_to_10won | 2 · P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · templates/catalog/cart.html · templates/catalog/order_complete.html | T-PRICING-003-FUNC-001 → test_p3_line_total_and_order_total | 2 · P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | templates/partials/header_extra.html (공용) · catalog/context_processors.py:member (공용) · catalog/templatetags/member.py:discount_rate | T-PRICING-004-FUNC-001 → test_p4_banner_matches_applied_rate | 2 · P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | catalog/shop_views.py:cart_view · catalog/shop_views.py:product_detail · templates/catalog/cart.html | T-PRICING-005-REG-001 → test_c1_cart_unit_equals_detail_price | 2 · C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | bakery/settings.py:MEMBER_DISCOUNT_RATES · catalog/templatetags/member.py:member_price · catalog/shop_views.py · catalog/context_processors.py:member (공용) · templates/partials/header_extra.html (공용) | T-PRICING-006-REG-001 → test_g1_setting_change_reaches_all_five_screens | 2 · G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | catalog/templatetags/member.py:discount_rate(설정을 읽는 유일한 곳) · catalog/shop_views.py · catalog/context_processors.py:member (공용) · templates/partials/header_extra.html (공용) | T-PRICING-007-REG-001 → test_g2_rate_read_from_one_setting_without_hardcoding | 2 · G2 |
| F-COMMON-001 | 헤더의 회원 등급 선택 칸 · 장바구니 개수 · 배너는 상품 화면과 예약 화면에서 같이 보인다 | catalog/context_processors.py:member (공용) · templates/base.html (공용) · templates/partials/header_extra.html (공용) · templates/partials/nav_extra.html (공용) | T-COMMON-001-FUNC-001 → test_h1_header_shared_by_product_and_reservation_screens | 2 · H1 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | reservations/views.py:reservation_new | T-PICKUP-001-FUNC-001 → test_ok_valid_reservation_saved_with_notification | 3 · OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | reservations/views.py:reservation_new | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_hours_until_30min_before_close | 3 · RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | reservations/views.py:reservation_new | T-PICKUP-003-FUNC-001 → test_rp3_pickup_at_least_two_hours_from_now | 3 · RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | reservations/views.py:reservation_new | T-PICKUP-004-FUNC-001 → test_rp4_pickup_date_within_seven_days | 3 · RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | reservations/views.py:reservation_new | T-PICKUP-005-FUNC-001 → test_rp5_quantity_one_to_ten | 3 · RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | reservations/views.py:reservation_new | T-PICKUP-006-FUNC-001 → test_rp6_over_daily_limit_rejected_with_remaining_count | 3 · RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | reservations/views.py:reservation_new | T-PICKUP-007-FUNC-001 → test_prio_only_highest_priority_message_shown | 3 · PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | reservations/views.py:reservation_new | T-PICKUP-008-REG-001 → test_c1_closed_weekday_rejected_and_other_days_accepted | 3 · C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | reservations/views.py:reservation_new | T-PICKUP-009-REG-001 → test_c2_daily_limit_counts_whole_day_across_times | 3 · C2 |
| F-PICKUP-010 | 예약 화면 아래 「예약 현황」 표가 날짜 · 매장 · 상품별 합계와 한도를 보인다 | reservations/status.py · templates/reservations/_status.html · reservations/views.py:reservation_new | T-PICKUP-010-FUNC-001 → test_s1_status_table_shows_total_and_limit | 3 · S1 |
| F-COMMON-002 | 예약 화면과 예약 완료 화면이 오류 없이 열린다 | reservations/views.py:reservation_new · templates/reservations/new.html · templates/reservations/done.html | T-COMMON-002-FUNC-001 → test_h1_reservation_and_done_screens_open | 3 · H1 |
