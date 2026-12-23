# 원인 분석 2 — 골드 회원 금액이 화면마다 다르다

(문제 2 담당 서브에이전트의 보고를 메인 대화가 옮겨 적었다. 코드는 고치지 않았다.)

## 증상

호두 깜빠뉴(정가 4,350원, 골드 10%)가 상세에서는 3,910원이고 장바구니 단가는 3,920원이다. 주문 완료는 3,910원 × 2 = 7,820원인데 장바구니 합계는 7,840원이다.

## 원인 (코드 줄과 계산)

| 화면 | 코드 | 계산 | 결과 |
|---|---|---|---|
| 목록 | `catalog/templatetags/member.py:16-18` | `4350*(100-10)//100 = 3915`, `3915 - 3915%10`(버림) | 3,910원 |
| 상세 | `catalog/shop_views.py:17-19` | 목록과 같은 식을 복사해 둠 | 3,910원 |
| 장바구니 | `catalog/shop_views.py:70` | `Decimal(4350*0.9)`는 3915, `.quantize(Decimal("1E1"), ROUND_HALF_UP)`가 10원 단위로 반올림(391.5 → 392) | 3,920원 (합계 7,840원) |
| 주문 | `catalog/shop_views.py:92` | `int(4350*0.9)//10*10` = `3915//10*10` | 3,910원 (합계 7,820원) |
| 배너 | `templates/partials/header_extra.html:11` | 「골드 회원 10% 할인」을 글자로 직접 적음 | 설정과 무관하게 고정 |

- **직접 원인**: 장바구니(`shop_views.py:70`)는 규칙의 「10원 미만 버림」 대신 `ROUND_HALF_UP`으로 반올림한다. 4,350 × 0.9 = 3,915에서 3,920원이 나온다. 이 계산으로 상세 3,910원과 장바구니 3,920원이 모두 설명된다.
- **구조 원인**: 금액 계산이 4곳(목록 필터 · 상세 · 장바구니 · 주문)에 따로 있다. 장바구니와 주문은 설정을 읽지 않고 `0.9`를 직접 쓴다. 배너도 설정 대신 글자 「10%」를 쓴다. 설정을 바꿔도 이 세 곳은 따라오지 않는다(제약 1 · 2 위반).

## 15%로 바꾸려면 지금 코드로 몇 곳을 고치나

설정 1곳 + 화면 3곳 = **4곳**.
- `bakery/settings.py:69`의 `{"gold": 10}`(설정)
- 장바구니 `shop_views.py:70`의 `0.9` · 주문 `shop_views.py:92`의 `0.9` · 배너 `header_extra.html:11`의 「10%」
- 목록 필터(`member.py:16`)와 상세(`shop_views.py:17`)는 설정을 읽으므로 따라간다.
- 15%에서 규칙대로 나올 값: 4,350 × 85 ÷ 100 = 3,697.5 → 3,690원.
- 설정 참조는 지금 2곳(`member.py:16`, `shop_views.py:17`)이다. G2는 1곳을 요구하므로 고친 뒤에는 한 곳으로 모은다.

## 수정 방안 비교

| | 방안 A | 방안 B (추천) |
|---|---|---|
| 하는 일 | 새 `catalog/pricing.py`에 `discount_rate` · 회원가 계산을 두고 네 곳이 쓴다 | 이미 있는 `member.py`에 `discount_rate(tier)`를 두고 `member_price`가 쓰게 한다. `shop_views.py`는 `member_price`를 import해 쓴다 |
| 수정 파일 | 5개(새 파일 포함) | 4개 |
| 화면 값 | 장바구니만 3,910원으로 바로잡힌다 | 같음 |
| 제약 | 설정 참조 1곳, 하드코딩 0곳 | 같음 |
| 위험 | 새 파일이 늘어난다 | 뷰가 templatetags 모듈을 import하는 구조가 어색하다(동작에는 문제 없다) |

## 수정 파일

`catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`

## 건드리지 않을 파일

`bakery/settings.py`(제약 3) · `templates/catalog/{product_list,product_detail,cart,order_complete}.html`(표시만, 제약 4) · `templates/base.html` · `catalog/models.py` · `views.py` · `urls.py` · `reservations/` · `templates/reservations/` · `catalog/seeding.py` · `bakery/diagnostics.py` · 테스트 · `harness/`

## 함께 영향받는 화면

- 상품 목록의 회원가 칸(`product_list.html:22`, 필터 `member_price`를 함께 쓴다)
- 상품 상세의 회원가(`shop_views.py:17-22`) · 주문 완료 금액(`shop_views.py:91-97`) · 장바구니 단가 · 합계(`shop_views.py:68-73`)
- 헤더 배너: `base.html:57`이 모든 화면에 include한다.
- **예약 화면**(`templates/reservations/new.html` · `done.html`): 1행 `{% extends "base.html" %}`, `reservations/views.py:27,39,75,84`가 `render(request, …)`로 그려 컨텍스트 프로세서(`bakery/settings.py:43`)가 적용된다. 예약 화면에는 금액이 없어 값은 안 바뀌지만 배너나 변수 이름이 깨지면 예약 화면도 깨진다.
- 헤더의 장바구니 개수: `nav_extra.html:1`의 `cart_count`를 `context_processors.member`가 준다. 프로세서를 고칠 때 함께 영향받는다.

## 영향받는 기능

- 장바구니 단가 · 합계: P1 · P2 · P3 · C1
- 주문 완료 금액: P1 · P2 · P3
- 상세 · 목록 회원가: P1 · P2
- 헤더 배너 할인율: P4
- 새 기능(체크리스트에 없었음 → 더함): 헤더의 등급 선택 칸 · 장바구니 개수 · 배너가 예약 화면에서도 보이는 것

## 판단 (사람 몫을 Claude가 대신 정함)

방안 B를 채택한다. 수정 파일이 4개로 적고, 화면 값(상세 · 목록 · 주문)은 그대로이며, 제약 1 · 2를 지킨다. 방안 A는 새 파일 때문에 [범위] 승인 대상이 하나 늘 뿐 얻는 것이 없다.

## 충돌 점검 (문제 2 ↔ 문제 3)

| 검토 항목 | 문제 2 | 문제 3 | 충돌 여부 |
|---|---|---|---|
| 수정 파일 | catalog/ 3개 · 헤더 템플릿 1개 | reservations/views.py 1개 | 없음 |
| 실행 경로(함께 영향받는 화면) | 금액 화면 4곳, 모든 화면의 헤더 배너 | 예약 접수, 예약 완료 화면 | **있음** — 배너 · 컨텍스트 프로세서 코드가 예약 화면에서도 실행된다 |
| 공유 자원 | 권한 파일, 서버, db.sqlite3 | 같다 | 있음 |
| 공유 문서 | `notes/FEATURE_MAP.md` | 같다 | 있음 — 메인 대화가 한 번에 기록한다 |
| 검사 범위 | `[범위]`와 `check.py all`은 폴더 전체를 본다 | 같다 | 있음 — 동시에 수정하면 서로의 변경이 범위 밖으로 나온다 |

**결론**: 분석 · 테스트 · 리뷰는 병렬, 수정은 순차(문제 2 → 문제 3). 공용 코드(헤더 배너)를 고치는 문제 2를 먼저 하고, 문제 3은 그 결과(`fixed-2`) 위에서 고친다.
