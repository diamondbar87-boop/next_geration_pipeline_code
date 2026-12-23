# 코드 리뷰 2 — 골드 회원가 (review-diff · baseline-2 기준)

결론: **필수 수정 없음.** 바뀐 줄과 `check.py 2` 출력만 근거로 읽었다(수정 대화는 모르는 리뷰어).

## 검사 요약 (수정 스킬이 돌린 `check.py 2 --label after`)

- `[영향 범위] 바꿀 코드 6곳 → 영향을 받는 기능 8개 · 그중 테스트가 없는 기능 0개`
- `[회귀 테스트] 5개 중 5개 통과`
- `[재현 테스트] 3개 중 3개 통과`
- `[그 밖의 테스트] test_2_ids.py — 3개 중 3개 통과`
- `[범위] 통과 — baseline-2 뒤 수정 파일 4개 중 4개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로`
- 전체 테스트(공용 코드 변경이라 선별 없이 실행): 문제 3의 재현 테스트 3행만 실패(아직 고치지 않은 문제 3) — 그 밖은 통과

## 확인 결과

| 항목 | 결과 | 근거 |
|---|---|---|
| 바뀐 앱 파일이 「수정 파일」 안에만 있다 | 통과 | `git status`: context_processors.py · shop_views.py · templatetags/member.py · header_extra.html 4개(CONTRACT-2 「수정 파일」과 같다) |
| 테스트 · 검증 기준 · 검증 도구가 그대로다 | 통과 | `git diff baseline-2`에 catalog/tests · harness · docs · bakery/settings.py · seed 없음 |
| 회귀 · 재현 · 영향 범위 | 통과 | 위 검사 요약 |
| P1 일반 등급은 정가 | 통과 | `member.py:21-23` `if not rate: return price` — 할인율 0이면 정가(10원 버림도 안 함). 일반 2,995원 × 3 테스트 통과 |
| P2 10원 미만 버림 | 통과 | 장바구니의 `ROUND_HALF_UP` 반올림 삭제. 상세 · 장바구니 · 주문이 모두 `member_price`의 `discounted - discounted % 10`을 쓴다 |
| P3 줄 금액 · 합계 | 통과 | `line_total = unit_price * quantity` 그대로, 단가만 같은 함수에서 온다 |
| P4 배너 할인율 | 통과 | `header_extra.html:11` `{{ member_discount_rate }}` ← `context_processors.py:14` |
| 다른 호출처(목록 필터 · 상세 · 장바구니 · 주문) | 통과 | 일반 등급 값이 바뀌는 곳 없음 |
| 순환 import · 예약 화면 오류 | 문제 없음 | `member.py`는 django만 import. H1(예약 화면 헤더) 통과 |
| 제약 1 · 2 (설정 한 곳, 숫자 · 끝자리 규칙 없음) | 통과 | G2 통과 — 설정 참조 `member.py:15` 1곳, 하드코딩 0곳 |
| 제약 3 · 4 (설정값 · 표시 형식 불변) | 통과 | settings.py는 diff에 없다. 배너 문구는 숫자 부분만 바뀐다 |

## 지적

| 구분 | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | `catalog/templatetags/member.py:21-23` | `if not rate`는 할인율 0인 모든 등급에 정가를 돌려준다. 지금은 일반 등급만 해당 | 조치 불필요(P1 · P2와 일치) |
| 참고 | `catalog/shop_views.py:7` | 뷰가 templatetags 모듈을 import한다 | 조치 불필요(방안 B가 이미 인정한 구조) |

## 수정 중 있었던 일 (메인 대화 기록)

- 작업 2 직후 회귀 P1이 실패했다(일반 등급 2,995원이 2,990원으로 표시). `member_price`가 할인율 0%에도 10원 미만 버림을 적용했기 때문이다. 수정 파일 안에서 한 번 고쳤다(`member.py`의 `if not rate: return price`). 테스트는 고치지 않았다.

---

# 두 번째 리뷰 — code-review (Matt Pocock) · baseline-2 ~ fixed-2

결론: **필수 수정 없음.** Standards 필수 0건 · 참고 3건, Spec 필수 0건 · 참고 2건. 이슈 트래커 · 용어집 · 설계 결정 기록은 없어 건너뛰고, 명세는 `docs/request-2.md` · `docs/rules-2.md` · `harness/CONTRACT-2.md`, 규칙은 CLAUDE.md로 봤다. 리뷰어가 `check.py 2`를 직접 돌려 회귀 5/5 · 재현 3/3 · ID 검사 3/3을 확인했다.

| 구분 | 내용 | 확인 |
|---|---|---|
| Spec | P1 · P2 · P3 · P4 · 설정 한 줄로 다섯 화면(G1 5/5, G2 설정 참조 1곳 · 하드코딩 0곳) | 충족. 장바구니의 `ROUND_HALF_UP`이 사라지고 네 화면이 `member_price` 한 함수를 쓴다 |
| Standards | 제약 2 · 3 · 4, 고치면 안 되는 파일 | 위반 없음 |
| 참고 1 | `discount_rate`는 설정 한 줄을 감싼 함수(possible Middle Man) | 설정 참조를 1곳으로 모으는 구실이다(G2 요구) |
| 참고 2 | 뷰 · 컨텍스트 프로세서가 templatetags를 import(possible 계층 어색함) | 방안 B가 인정한 구조, 순환 없음 |
| 참고 3 | `tier != "basic"` 중복(수정 전부터) | 이번 diff가 만든 것이 아님 |
| 참고 4 | `if not rate`는 할인율 0인 모든 등급에 정가 | 현재 규칙(P1)과 일치 |
| 참고 5 | 모르는 등급이면 `MEMBER_DISCOUNT_RATES[tier]` KeyError(수정 전부터, 추측) | 세션에는 `TIERS` 값만 저장된다(`shop_views.py` `set_tier`) |

## 참고 반영 판단 (메인 대화)

모두 반영하지 않는다. 참고 1 · 2는 4개 파일 범위와 [범위] 승인 안에서 의도한 구조이고, 참고 3은 범위 밖(수정 전부터 있던 코드)이며, 참고 4 · 5는 현재 규칙과 입력 경로에서 문제가 되지 않는다. 필수 수정이 없어 수정 스킬을 다시 부르지 않았다.
