# 문제 1 원인 분석 — 상품 목록이 점점 느려진다

읽은 것: `docs/request-1.md` · `docs/rules-1.md` · `notes/problems.md` · `harness/CONTRACT-1.md` 「문제 기록」 · 코드(아래 파일:줄). 코드는 고치지 않았다.

## 1. 코드 따라가기 — 요청 주소 → 뷰 → 템플릿 → 모델

| 순서 | 위치 | 하는 일 | 쿼리 |
|---|---|---|---|
| 주소 | `catalog/urls.py:9` | `products/` → `views.product_list` | — |
| 뷰 | `catalog/views.py:33` | `?category=`가 있으면 종류를 slug로 찾는다 | 1번 (종류를 고를 때만) |
| 뷰 | `catalog/views.py:37` → `:9-13` | 종류 필터(`category_nav`) — 종류별 판매 중 상품 수 | 1번 |
| 뷰 | `catalog/views.py:29` | 판매 중 상품을 종류 순서 · 이름순으로 고른다. 종류 · 재료 · 재고 · 리뷰는 함께 가져오지 않는다 | — |
| 템플릿 | `templates/catalog/product_list.html:5` | `products|length` — 상품 목록을 한 번 읽는다(반복문이 이 결과를 다시 쓴다) | 1번 |
| 템플릿 반복문 | `product_list.html:20` | `product.category.name` — 상품마다 종류를 따로 읽는다 | 상품마다 1번 |
| 템플릿 반복문 | `product_list.html:23` → `catalog/models.py:52-57` | `ingredient_names` — 상품마다 재료를 이름순으로 읽는다 | 상품마다 1번 |
| 템플릿 반복문 | `product_list.html:24` → `models.py:60-63` | `stock_total` — 상품마다 영업 매장 재고 합계 | 상품마다 1번 |
| 템플릿 반복문 | `product_list.html:27` → `models.py:66-72` | `rating_summary` — 같은 줄에서 **두 번** 부른다(`if … == '리뷰 없음'`과 값 표시). 부를 때마다 집계한다 | 상품마다 2번 |

상품 1개마다 쿼리 5번(종류 1 + 재료 1 + 재고 1 + 별점 2) = 전형적인 N+1 쿼리다.

## 2. 원인 후보를 잰 숫자로 거르기

| 목록 | 계산 (고정 + 상품 × 5) | 잰 값 (`measure.py 1 --label repro`) | 맞나 |
|---|---|---|---|
| 케이크 | 3 (종류 찾기 · 필터 · 목록) + 20 × 5 = 103 | 103 | 같다 |
| 식빵·하드빵 | 3 + 120 × 5 = 603 | 603 | 같다 |
| 전체 | 2 (필터 · 목록, 종류 찾기 없음) + 600 × 5 = 3,002 | 3,002 | 같다 |

디버그 바 「쿼리 패턴별로 보기」(케이크, `?sql=1`) — 103개 = 패턴 7가지:

| 반복 | 패턴 | 코드 |
|---|---|---|
| 40 | 리뷰 별점 합 · 수 (숨김 제외) | `models.py:68` — 상품마다 2번 |
| 20 | 종류 1건 (`id = %s`) | `product_list.html:20` |
| 20 | 재료 (상품의 재료 JOIN) | `models.py:54` |
| 20 | 재고 합계 (영업 매장) | `models.py:62` |
| 1 · 1 · 1 | 종류 slug 찾기 · 상품 목록 · 종류 필터 | `views.py:33` · `:29` · `:11` |

판단: 원인은 「목록 템플릿이 상품마다 종류 · 재료 · 재고 · 별점(2번)을 따로 조회한다」이다. 계산이 세 목록 모두 잰 값과 같다. 시간(케이크 76.5ms → 전체 1,934.8ms)도 쿼리 수를 따라 늘어난다. 다른 후보(템플릿 렌더링 자체, 회원가 계산)는 쿼리를 만들지 않고, 쿼리 수만으로 증가가 설명되므로 원인에서 뺀다.

## 3. 고칠 방법 두 가지 비교

제약: 페이지 나누기 금지(제약 1), 화면 결과 저장(캐시) 금지(제약 2 · R7). 두 방법 모두 요청마다 새로 조회하므로 두 제약을 지킨다.

| | 방법 A — 목록 조회에서 한 번에 가져오고, 모델 속성이 그 값을 쓴다 | 방법 B — 뷰가 따로 모아 계산하고, 템플릿이 그 값을 쓴다 |
|---|---|---|
| 하는 일 | `views.py`: 종류를 함께 읽고(JOIN), 재료를 이름순으로 한 번에 읽고(prefetch), 재고 합계와 보이는 리뷰 합 · 수를 **각각 서브쿼리**로 붙인다. `models.py`: 세 속성이 미리 가져온 값이 있으면 그것으로 계산하고, 없으면(상세 화면) 지금처럼 조회한다 | `views.py`: 재료 · 재고 · 리뷰를 상품 id로 묶어 한 번씩 조회해 사전으로 만들고, R3 · R4 · R5 계산을 뷰에서 다시 한다. `product_list.html`: 속성 대신 뷰가 만든 값을 읽는다 |
| 수정 파일 | `catalog/views.py` · `catalog/models.py` (2개) | `catalog/views.py` · `templates/catalog/product_list.html` (2개) |
| 예상 쿼리 | 케이크 4 · 식빵·하드빵 4 · 전체 3 — 상품 수와 무관 | 케이크 6 · 전체 5 정도 — 상품 수와 무관 |
| 규칙 계산(R3 자르기 · R5 반올림) | 모델 한 곳에 그대로 — 목록과 상세가 같은 코드로 계산한다 | 뷰에 **두 번째 사본**이 생긴다 — 상세(모델)와 목록(뷰)이 따로 계산해 어긋날 수 있다 |
| 상세 화면 | 영향 있음(같은 속성을 쓴다). 미리 가져온 값이 없으면 지금 코드 경로 그대로 | 영향 없음 |

추천: **방법 A**. 바꾸는 파일 수는 같고, 규칙 계산이 한 곳에 남아 목록과 상세의 별점이 같은 코드에서 나온다. 방법 B는 R3 · R4 · R5를 두 군데서 계산하게 되어, 이번 수정이 맞아도 다음 변경에서 둘이 어긋나기 쉽다. 상세 화면 영향은 테스트로 지킨다(아래 영향 범위).

방법 A에서 지킬 것(수정 단계 참고):

- 재고와 리뷰를 **한 쿼리로 JOIN해 합치면 행이 서로 곱해져 값이 부풀려진다**(예: 재고 행 3 × 리뷰 행 5). 재고 합계와 리뷰 합 · 수는 서로 다른 서브쿼리로 붙인다.
- 평균 별점은 DB의 AVG · ROUND를 쓰지 않는다. 합과 개수만 가져와 지금처럼 `Decimal` · `ROUND_HALF_UP`으로 계산한다(R5 — 4.25 → 4.3).
- 재료는 이름순 그대로(R3). 미리 가져올 때 이름순 정렬을 붙인다.
- 재고 합계 0과 「값 없음」은 둘 다 「품절」(R4). 리뷰 0개는 「리뷰 없음」(R5).
- 템플릿(`product_list.html`)은 바꾸지 않아도 된다. 별점을 두 번 불러도 미리 가져온 값으로 계산하면 쿼리가 생기지 않는다.

## 4. 범위

- 수정 파일: `catalog/views.py` · `catalog/models.py`
- 건드리지 않을 파일: `templates/catalog/product_list.html`(방법 A에서는 필요 없음, 회원가 칸 22줄은 요청 2) · `catalog/shop_views.py` · `templates/catalog/product_detail.html` · `catalog/context_processors.py` · `catalog/templatetags/` · `reservations/` 전체(요청 3) · seed(`catalog/seeding.py` · `reservations/seeding.py`) · `bakery/diagnostics.py` · `harness/` · `catalog/tests/`의 제공 도구
- 함께 영향받는 화면: 상품 상세 `/products/<slug>/` — 리뷰 머리의 별점이 같은 `Product.rating_summary`를 쓴다(`templates/catalog/product_detail.html:21`). 홈(`views.home`)은 `category_nav`를 쓰지만 이번에 바꾸지 않는다.
- 영향 요약: 파일 2개를 바꾸면 상품 목록의 종류 · 재료 · 재고 · 별점 칸과 나오는 상품 · 나열 순서, 그리고 상품 상세의 별점이 영향을 받는다.

## 5. 영향을 받는 기능 (검색 근거)

`ingredient_names` · `stock_total` · `rating_summary` · `product_list`를 앱 전체에서 검색했다(`harness/`, 마이그레이션 제외).

- 세 속성은 `models.py:52 · 60 · 66`에 정의만 있고, 부르는 Python 코드는 없다. 템플릿 두 곳에서만 쓴다: `product_list.html:23 · 24 · 27`, `product_detail.html:21`. 그래서 `models.py`를 바꾸면 이 두 화면만 영향을 받는다.
- `views.product_list`는 `urls.py:9`에서만 연결된다. 나머지 검색 결과(`base.html:54`, `home.html:11 · 13`, `order_complete.html:20`, `product_detail.html:5`)는 목록으로 가는 링크라서 영향이 없다.
- `product.category`는 상세(`product_detail.html:5 · 8`)와 예약(`reservations/new.html:15`)에서도 쓴다. 이 두 화면은 각자 자기 뷰에서 상품을 조회한다. 목록 뷰에서 종류를 함께 읽게 바꿔도 이 화면들은 영향을 받지 않는다.

| 바꿀 코드 | 영향을 받는 기능 | 쓰는 곳 |
|---|---|---|
| `views.py:product_list` | 상품 목록에 판매 중 상품만 나온다 (R1) | `views.py:29` |
| `views.py:product_list` | 종류 순서, 같은 종류는 이름순 (R2) | `views.py:29` |
| `views.py:product_list` | 상품 목록의 「종류」 칸 (새 기능) | `product_list.html:20` |
| `views.py:product_list` | 상품명을 누르면 그 상품 상세로 간다 (R6) | `product_list.html:19` |
| `views.py:product_list` | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 (R7) | `views.py:29` — 요청마다 조회 |
| `models.py:Product.ingredient_names` | 상품 목록의 「주요 재료」 칸 (R3) | `product_list.html:23` |
| `models.py:Product.stock_total` | 상품 목록의 「재고」 칸 (R4) | `product_list.html:24-25` |
| `models.py:Product.rating_summary` | 상품 목록의 「평균 별점」 칸 (R5) | `product_list.html:27` |
| `models.py:Product.rating_summary` | 상품 상세의 리뷰 머리 별점 (R5) | `product_detail.html:21` |

- 체크리스트(`notes/keep-1.md`)와 견줄 것: 「상품 목록의 「종류」 칸」과 「상품 상세의 별점」은 화면만 봐서는 지킬 기능으로 적기 쉽지 않다 — 체크리스트에 있는지 확인한다.
- 직접 확인하지 못한 것(추측): 방법 A 예상 쿼리 수(4 · 4 · 3)는 코드를 읽고 계산한 값이다. 고친 뒤 `check.py 1 --label after`로 잰다.

## 6. 채택 (2-6)

- 2026-12-23 · 참여자가 판단을 맡겨 Claude가 방법 A(수정 파일 `catalog/views.py` · `catalog/models.py`)를 채택했다.
- 검토 기준: 원인을 측정값으로 설명한다(103 · 603 · 3,002 일치) · 수정 파일을 고른 근거(쓰는 곳 검색)가 추천안에 있다 · 「영향 범위」 표가 화면의 말로 적혀 있고 상세 별점 · 「종류」 칸이 체크리스트와 테스트에 들어갔다.
- 3개안(템플릿 포함)을 고르지 않은 이유: 템플릿은 속성 이름을 그대로 부르므로 고칠 필요가 없고, 같은 템플릿의 회원가 칸(요청 2)과 섞일 위험만 는다.
