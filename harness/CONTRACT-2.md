# 문제 2 회원가 검증 기준 — 지킬 기능과 재현 테스트

- 검증 기준 = 고치기 전후에 바뀌면 안 되는 기능(회귀 테스트)과, 1단계(문제 재현)에서 본 문제를 재현하는 조건(재현 테스트)의 목록이다. 회귀 테스트가 「지킬 기능」 표를, 재현 테스트가 「재현 테스트」 표를 검사한다.
- 개선 요청서: `docs/request-2.md` · 업무 규칙: `docs/rules-2.md`(P1~P4 · 제약 사항)
- 테스트가 「맞다」고 볼 금액은 **업무 규칙으로 계산한 값**이다. 지금 화면에 나오는 금액을 베끼지 않는다(베끼면 버그까지 정답이 된다).
- 표의 번호(R4 · C1 …)는 「기능 한 줄 → 테스트(`test_r4_…`) → 검사 출력에서 그 기능의 한 줄」을 잇는 고리다. 사람은 기능 이름으로 읽는다.

| 이 문서의 절 | 채우는 때 | 채우는 사람 |
|---|---|---|
| 문제 기록 · 재현 | 1단계 문제 재현 | Claude(재서 채우고 내가 승인) |
| 문제 기록 · 원인 분석 추천안, 영향 범위 표의 앞 세 칸 | 2단계 원인 · 범위 | Claude(내가 읽고 판단) |
| 지킬 기능 · 재현 테스트 표의 비어 있는 칸, 영향 범위 표의 마지막 칸, 비교표 | 3단계 기능 중심 테스트 | Claude(내가 쓰기 확인 창에서 확인) |

## 문제 기록

### 재현 — 1단계에 Claude가 재서 채운다(쓰기 확인 창에서 내가 보고 승인한다)

보낼 말: 교안 「1단계 문제 재현」 장의 측정 프롬프트를 내가 Claude 창에 보낸다. 측정 조건: 골드 등급, 호두 깜빠뉴(정가 4,350원) 2개.

| 화면 | 보인 금액·문구 |
|---|---|
| 목록(식빵·하드빵)의 골드 회원가 | 3,910원 |
| 상세 회원가 | 3,910원 |
| 장바구니 단가 / 합계 | 3,920원 / 7,840원 |
| 주문 완료 금액 | 7,820원 |
| 헤더 배너 문구 | 「골드 회원 10% 할인」 |

- 업무 규칙으로 계산한 회원가와 다른 화면: 장바구니 — 단가 3,920원 · 합계 7,840원(규칙대로면 3,910원 · 7,820원). 목록 · 상세 3,910원, 주문 완료 7,820원, 헤더 배너 「골드 회원 10% 할인」은 규칙과 같다.

### 원인 분석 추천안 — 2단계(원인 · 범위)에 분석이 끝나면 Claude가 채운다(내가 쓰기 확인 창에서 읽고 판단한다)

「함께 영향받는 화면」 = 바꿀 코드를 함께 쓰는 다른 화면이다(예: 문제 1에서는 상품 상세의 별점 · 홈의 종류 메뉴).

- 원인: 회원가 계산이 화면마다 따로 있다. 목록 필터(`catalog/templatetags/member.py:16-18`)와 상세(`catalog/shop_views.py:17-19`)는 설정 `MEMBER_DISCOUNT_RATES`를 읽고 `//100` 후 `% 10` 버림으로 3,915 → 3,910원이다. 장바구니(`shop_views.py:70`)는 `0.9`를 직접 쓰고 `Decimal(4350*0.9)=3915`를 `quantize(Decimal("1E1"), ROUND_HALF_UP)`로 10원 단위 반올림해 3,920원이 나온다(버림이 아니라 반올림). 주문(`shop_views.py:92`)도 `0.9`를 직접 쓰지만 `int(3915.0)//10*10`으로 3,910원이다. 헤더 배너(`templates/partials/header_extra.html:11`)는 「골드 회원 10% 할인」을 글자로 적었다. 그래서 설정을 바꿔도 장바구니 · 주문 · 배너는 따라가지 않는다(15%로 바꾸면 설정 1곳 + 화면 3곳을 고쳐야 한다).
- 추천 방법과 이유: 방안 B(추천) — 설정을 읽는 곳을 `member.py`의 한 곳으로 모은다. `member.py`에 `discount_rate(tier)`를 두고 `member_price`가 이를 쓰게 한다. `shop_views.py`는 상세 · 장바구니 · 주문 모두 `member_price(price, tier)`를 불러 쓰고(자체 계산 · `0.9` · `settings` 참조 삭제), `context_processors.py`가 `discount_rate`로 배너 할인율을 템플릿에 넘기며, `header_extra.html`은 「10%」 글자 대신 그 값을 쓴다. 이유: 파일 4개로 화면 금액은 그대로이고(상세 · 목록 · 주문 3,910원 유지, 장바구니만 3,910원으로 바로잡힘), 설정 참조가 1곳, 하드코딩이 0곳이 된다(제약 1 · 2 충족). 방안 A(새 `catalog/pricing.py`에 계산 · 할인율 함수를 두고 `member.py` · `shop_views.py` · `context_processors.py` · `header_extra.html`이 모두 쓴다)는 구조는 깔끔하나 파일이 5개(새 파일 포함)라 추천하지 않는다. 뷰가 템플릿태그 모듈을 import하는 어색함은 있지만 필터는 일반 함수라 문제 없다.
- 수정 파일(이 파일만 수정 스킬이 고친다 — 경로만): catalog/shop_views.py · catalog/templatetags/member.py · catalog/context_processors.py · templates/partials/header_extra.html
- 건드리지 않을 파일: bakery/settings.py(제약 3: 설정값 10은 운영팀이 바꾼다) · templates/catalog/product_list.html · templates/catalog/product_detail.html · templates/catalog/cart.html · templates/catalog/order_complete.html · templates/base.html · catalog/models.py · catalog/views.py · catalog/urls.py · reservations/ 전체 · templates/reservations/ 전체 · catalog/seeding.py · bakery/diagnostics.py · 테스트 · harness/
- 함께 영향받는 화면: 상품 목록의 회원가 칸(필터 `member_price`를 함께 쓴다) · 상품 상세의 회원가 · 주문 완료 금액(`order_create`) · 헤더 배너(`base.html:57`이 모든 화면에 include하므로 홈 · 목록 · 상세 · 장바구니 · 주문 완료 · 예약 입력 · 예약 완료 모두. 예약 화면은 `templates/reservations/new.html:1` · `done.html:1`이 `base.html`을 extends하고 `reservations/views.py:27,39,75,84`가 `render(request, …)`로 그려 컨텍스트 프로세서(`bakery/settings.py:43`)가 적용되므로 배너 · 등급 선택 칸을 고치면 예약 화면에도 영향이 간다. 예약 화면에는 금액이 없어 값은 안 바뀌고 배너 문구만 같은 값(골드 10%)이어야 한다)
- 영향 요약(한 문장 — 기능마다의 근거는 아래 「영향 범위」 표): 파일 4개를 바꾸면 장바구니 단가 · 합계, 주문 완료 금액, 상세 · 목록의 회원가, 모든 화면(예약 화면 포함)의 헤더 배너 문구가 영향을 받는다.
- 자세한 분석: `notes/analysis-2.md`

## 지킬 기능 (회귀 테스트: 고치기 전후 모두 통과)

데이터 · 금액 칸은 3단계(기능 중심 테스트)에 테스트 스킬이 채운다. 금액은 업무 규칙으로 계산한 값과 그 식이다.

| 번호 | 지킬 기능 (사람이 읽는 이름) | 확인할 화면과 입력 | 규칙으로 계산한 금액·문구 (식) |
|---|---|---|---|
| P1 | 일반 등급에는 모든 화면에서 정가가 보인다 | 일반 등급으로 정가 4,350원 상품 1개 · 정가 2,995원 상품 3개(목록 → 상세 → 장바구니 → 주문). 골드 4,350원 1개도 함께(목록 · 상세 · 주문 — 장바구니 칸은 C1) | 일반 4,350원 → 모든 화면 4,350원, 배너 없음 · 골드 4,350원 → 3,910원 · 일반 2,995원 × 3 → 단가 2,995원, 줄 금액 · 합계 · 주문 금액 8,985원(2,995 × 3), 배너 없음 |
| P2 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | 골드 등급으로 정가 4,350원 · 5,000원 · 2,990원 상품 1개씩(목록 · 상세 · 주문, 5,000원은 장바구니 단가도 — 4,350원 · 2,990원 장바구니 칸은 C1) | 4,350 × 90 ÷ 100 = 3,915 → 3,910원 · 5,000 × 90 ÷ 100 = 4,500원 · 2,990 × 90 ÷ 100 = 2,691 → 2,690원 |
| P3 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | 골드 등급, 호두 깜빠뉴(4,350원) 2개 주문 · 호두 깜빠뉴 2개 + 5,000원 빵 1개 주문(주문 완료 화면) | 3,910 × 2 = 7,820원 · 7,820 + 4,500 = 12,320원 |
| P4 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | 설정 그대로(골드 10%)인 골드 등급으로 상세 · 목록 · 장바구니 화면 | 「골드 회원 10% 할인」(할인율 10%) |
| H1 | 헤더의 회원 등급 선택 칸 · 장바구니 개수 · 배너는 상품 화면과 예약 화면에서 같이 보인다 | 호두 깜빠뉴 2개를 장바구니에 담고 골드 등급 · 일반 등급으로 상품 목록(`/products/`)과 예약 화면(`/reservations/new/`) 헤더 | 두 화면 모두 「장바구니 (2)」 · 선택된 등급(골드 / 일반) · 골드는 「골드 회원 10% 할인」, 일반은 배너 없음 |

## 재현 테스트 (1단계의 문제를 재현: 고치기 전에는 실패가 정상, 고친 뒤 통과)

| 번호 | 문제 (한 줄) | 확인할 화면과 입력 | 통과 조건 |
|---|---|---|---|
| C1 | 장바구니 단가도 상세 화면의 회원가와 같다 | 골드 등급, 호두 깜빠뉴(4,350원) 2개를 담아 상세 → 장바구니 → 주문 | 골드, 호두 깜빠뉴 2개: 장바구니 단가 = 상세 회원가, 장바구니 합계 = 주문 금액 |
| G1 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | 골드 등급, 호두 깜빠뉴(4,350원) 2개를 담아 목록 · 상세 · 장바구니 · 주문 · 배너를 본다. 테스트 안에서만 할인율 15%(4,350 × 85 ÷ 100 = 3,697.5 → 3,690원, 배너 「골드 회원 15% 할인」) | 테스트 안에서만 할인율을 15%로 덮어쓰고(`override_settings`) `follow_report()`로 다섯 곳 모두 따름(5/5) |
| G2 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | 앱 코드(`catalog/`의 `.py`, `templates/`의 `.html`)를 훑어 설정 참조 위치와 하드코딩 위치를 센다 | `source_report()`: 설정 참조 1곳, 하드코딩 0곳 |

- C1은 지금 틀린 **알려진 버그**다. 지금 화면의 장바구니 단가를 정답으로 옮겨 적지 않는다.
- 설정 참조 = 앱 코드가 할인율 설정 `MEMBER_DISCOUNT_RATES`에 접근하는 곳이다. 하드코딩 = 앱 코드(`catalog/`의 `.py`, `templates/`의 `.html`)에 할인 숫자나 문구(`0.9`, `10%` 등)를 직접 적은 곳이다.

## 영향 범위 — 바꿀 코드가 영향을 주는 기능과 그 기능을 지키는 테스트

이번 수정이 어디까지 영향을 주는지를 **기능의 말로** 적는 표다. 왼쪽에서 오른쪽으로 읽는다: 무엇을 바꾸나 → 어느 기능이 영향을 받나 → 근거 → 그 기능을 어느 테스트가 지키나.

- 2단계(원인 · 범위): 원인 분석이 앞의 세 칸을 채운다. 바꿀 함수 · 템플릿마다 그것을 쓰는 곳을 검색해, 영향을 받는 기능을 화면의 말로 적는다. 「지킬 기능」 표에 있는 기능이면 번호를 괄호에 적고, 없으면 「새 기능」이라고 적는다.
- 3단계(기능 중심 테스트): 테스트 스킬이 마지막 칸을 채운다. 영향을 받는 기능마다 그 코드를 실행하는 테스트 번호를 적고, 테스트가 없는 기능은 이유를 적는다.
- 영향을 받는 기능이 내 체크리스트(`notes/keep-2.md`)에 없으면 ★ 줄로 더한다. 검사 출력은 이 표의 기능에 ★를 붙이고, 테스트가 없는 기능을 `[영향 범위]` 줄로 알린다.

| 바꿀 코드 (파일:함수) | 영향을 받는 기능 (어느 화면의 무엇) | 근거 (쓰는 곳 파일:줄) | 실행하는 테스트 |
|---|---|---|---|
| catalog/shop_views.py:cart_view | 장바구니의 단가 · 줄 금액 · 합계(P1 일반 정가, P2 골드 회원가, P3 줄 금액 · 합계, C1) | catalog/urls.py:12 `cart/` → cart_view, shop_views.py:68-73, templates/catalog/cart.html:13 | P1 (test_p1_basic_tier_sees_list_price_everywhere) · P2 (test_p2_gold_price_floors_to_10won, 5,000원 장바구니 단가) · P3 (test_p3_line_total_and_order_total) · C1 (test_c1_cart_unit_equals_detail_price) · G1 (test_g1_setting_change_reaches_all_five_screens) |
| catalog/shop_views.py:order_create | 주문 완료 화면의 단가 · 줄 금액 · 합계(P1, P2, P3) | catalog/urls.py:15-16, shop_views.py:91-97, templates/catalog/order_complete.html:12 | P1 (test_p1_basic_tier_sees_list_price_everywhere) · P2 (test_p2_gold_price_floors_to_10won) · P3 (test_p3_line_total_and_order_total) · C1 (test_c1_cart_unit_equals_detail_price) · G1 (test_g1_setting_change_reaches_all_five_screens) |
| catalog/shop_views.py:product_detail | 상품 상세의 골드 회원가(P1, P2) | catalog/urls.py:10, shop_views.py:17-22, templates/catalog/product_detail.html:9 | P1 (test_p1_basic_tier_sees_list_price_everywhere) · P2 (test_p2_gold_price_floors_to_10won) · C1 (test_c1_cart_unit_equals_detail_price) · G1 (test_g1_setting_change_reaches_all_five_screens) |
| catalog/templatetags/member.py:member_price(와 새 discount_rate) | 상품 목록 표의 회원가 칸(P1, P2) · 상세 · 장바구니 · 주문이 이 함수를 쓰게 되므로 네 화면 모두 | templates/catalog/product_list.html:22(`product.price\|member_price:member_tier`), 수정 뒤 shop_views.py에서 import | P1 (test_p1_basic_tier_sees_list_price_everywhere) · P2 (test_p2_gold_price_floors_to_10won) · G1 (test_g1_setting_change_reaches_all_five_screens) · G2 (test_g2_rate_read_from_one_setting_without_hardcoding) |
| catalog/context_processors.py:member | 모든 화면의 헤더 배너 할인율(P4) · 등급 선택 칸 · 장바구니 개수(새 기능: 헤더의 장바구니 개수) | bakery/settings.py:43 등록, templates/partials/header_extra.html:6-7,11, templates/base.html:57, templates/catalog/{home,product_list,product_detail,cart,order_complete}.html:1 · templates/reservations/{new,done}.html:1 `extends "base.html"` | P4 (test_p4_banner_matches_applied_rate) · H1 (test_h1_header_shared_by_product_and_reservation_screens) · G1 (test_g1_setting_change_reaches_all_five_screens) · G2 (test_g2_rate_read_from_one_setting_without_hardcoding) |
| templates/partials/header_extra.html | 헤더 배너 문구 「골드 회원 N% 할인」(P4) — 예약 입력 · 예약 완료 화면에도 같은 배너가 뜸(새 기능: 예약 화면의 헤더 배너) | templates/base.html:57 include, templates/reservations/new.html:1 · done.html:1 extends base.html, reservations/views.py:27,39,75,84 render(request) | P4 (test_p4_banner_matches_applied_rate) · H1 (test_h1_header_shared_by_product_and_reservation_screens, 예약 화면 헤더) · G1 (test_g1_setting_change_reaches_all_five_screens) · G2 (test_g2_rate_read_from_one_setting_without_hardcoding) |

## 비교표 — 규칙으로 계산한 값과 지금 코드가 낸 값 (3단계에 테스트를 돌린 뒤 Claude가 채운다)

회귀는 같아야 하고(지금 코드도 규칙을 지킨다), 재현은 지금 달라야 한다(4단계 수정에서 고칠 이번 문제다). 회귀인데 다르면 Claude가 멈추고 묻는다.

| 번호 | 규칙으로 계산한 값 | 지금 코드가 낸 값 | 같나 | 뜻 |
|---|---|---|---|---|
| P1 | 일반 4,350원 → 모든 화면 4,350원 · 골드 4,350원 → 3,910원 · 일반 2,995원 × 3 → 단가 2,995원, 8,985원, 배너 없음 | 같은 값 | 같다 | 지금 코드도 규칙을 지킨다 |
| P2 | 4,350원 → 3,910원 · 5,000원 → 4,500원 · 2,990원 → 2,690원 (목록 · 상세 · 주문, 5,000원은 장바구니도) | 같은 값 | 같다 | 지금 코드도 규칙을 지킨다 |
| P3 | 3,910원 × 2 = 7,820원 · 7,820 + 4,500 = 12,320원 | 같은 값 | 같다 | 지금 코드도 규칙을 지킨다 |
| P4 | 할인율 10% → 「골드 회원 10% 할인」 | 같은 값 | 같다 | 지금 코드도 규칙을 지킨다 |
| H1 | 두 화면 모두 「장바구니 (2)」 · 선택된 등급 · 골드만 「골드 회원 10% 할인」 | 같은 값 | 같다 | 지금 코드도 규칙을 지킨다 |
| C1 | 장바구니 단가 3,910원 = 상세 회원가 3,910원, 합계 7,820원 = 주문 금액 7,820원 | 장바구니 단가 3,920원 · 상세 회원가 3,910원 (합계 7,840원) | 다르다 | 이번 문제(장바구니만 10원 단위 반올림) — 4단계에서 고친다 |
| G1 | 할인율 15%에서 다섯 화면 모두 따라감(5/5) — 3,690원 · 「골드 회원 15% 할인」 | 설정 반영 화면 2/5: 장바구니 3,920원 · 주문 3,910원 · 헤더 배너 「골드 회원 10% 할인」은 따라가지 않음 | 다르다 | 이번 문제(화면마다 따로 계산) — 4단계에서 고친다 |
| G2 | 설정 참조 1곳 · 하드코딩 0곳 | 설정 참조 2곳(`catalog/shop_views.py:17` · `catalog/templatetags/member.py:16`) · 하드코딩 3곳(`catalog/shop_views.py:70` · `catalog/shop_views.py:92` · `templates/partials/header_extra.html:11`) | 다르다 | 이번 문제(설정을 읽는 곳이 둘, 숫자를 직접 적은 곳 있음) — 4단계에서 고친다 |

## 테스트 작성 규칙

- 테스트 파일: `catalog/tests/test_2_features.py`(회귀) · `catalog/tests/test_2_problem.py`(재현). 테스트 이름은 이 문서의 번호로 시작한다(`test_p2_…` · `test_c1_…` · `test_g1_…`).
- 제공 도구(고치지 않는다):
  - `catalog/tests/pricing_flow.py`: `screen_prices(client, slug, quantity, tier)` — 등급 선택 → 목록 → 상세 → 장바구니 → 주문을 따라 하고, 다섯 곳에 보이는 금액과 문구를 읽는다
  - `harness/problems/p2_member_price.py`: `follow_report(seen)`(할인율 15%일 때 다섯 곳이 따르는가), `source_report()`(설정 참조와 하드코딩 위치)
  - `catalog/tests/factories.py`: `make_category` · `make_product`

## 하지 말 것

- 베이스라인 커밋(`baseline-2` 태그) 뒤 테스트 · 검증 기준(「문제 기록」 절은 빼고) · 검증 도구 · seed 수정
