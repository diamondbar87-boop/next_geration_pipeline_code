# 원인 분석 3 — 받으면 안 되는 픽업 예약

(문제 3 담당 서브에이전트의 보고를 메인 대화가 옮겨 적었다. 코드는 고치지 않았다.)

## 원인 (코드 근거)

요청 주소 `/reservations/new/`(`reservations/urls.py:8`)는 `views.reservation_new`로 간다. 이 함수가 입력 해석(30~39줄), 규칙 판단(47~70줄), 저장과 알림(78~84줄)을 차례로 한다. 원인은 서로 다른 두 곳이다.

**원인 1 — 휴무 요일 번호 체계 불일치 (`reservations/views.py:51`)**
- 코드는 `int(pickup_date.strftime("%w")) == setting.closed_weekday`로 비교한다.
- `%w`는 0=일요일, 1=월요일 … 6=토요일이다. `closed_weekday`는 0=월요일 … 6=일요일이다(`reservations/models.py:14` help_text, `:18` label). 본점의 `closed_weekday`는 0이다.
- 월요일(12-07): %w=1 ≠ 0 → 휴무 거절 분기를 건너뛰어 「예약 완료」(측정값 P00001과 같다).
- 일요일(12-06): %w=0 == 0 → 거절. 문구는 `WEEKDAYS[0]`을 읽어 「선택한 날(월요일)은 본점 휴무일입니다.」(측정값과 같다).
- 나머지 요일도 하루씩 어긋난다. `reservations/status.py:25-26`은 `pickup_date.weekday()`(0=월요일)를 쓰고 문구 쪽 `WEEKDAYS[...]`도 0=월요일 체계다. 비교 줄만 다른 체계다.

**원인 2 — 하루 한도 합계가 「같은 시각」 합계 (`reservations/views.py:65-68`)**
- 코드는 `Reservation.objects.filter(store=store, product=product, pickup_at=pickup_at)`로 합계를 낸다. `pickup_at=`은 일시가 정확히 같은 예약만 고른다. 규칙 RP6은 「그날 하루 합계, 시각이 달라도 같은 날이면 더한다」이다.
- 12-02 11:00에 10개가 있을 때 12:00에 3개를 넣으면 already가 0이 되어 `0 + 3 > 12`가 거짓 → 예약 완료(P00002). 같은 날 11:00 · 12:00에 10개씩이면 20개가 받아지고 `status.py:41`의 over 계산이 「한도 초과」를 표시한다.
- 한도 값(63~64줄: 호두 깜빠뉴 본점 12, 행이 없으면 20)은 맞다. 더하는 범위만 틀렸다.
- 「다른 날은 세지 않는다」(재현 5번째 행)가 지금 맞는 것은 `pickup_at=` 정확 일치라서 우연히 맞는 것이다. 날짜 단위로 고칠 때 이 경계(서울 날짜 기준)를 지켜야 한다.

## 두 증상이 한 원인인가

다른 원인이다. 휴무는 비교하는 두 값의 요일 번호 체계(51줄), 한도는 합계 조건의 범위(66줄)다. 공유하는 값이 없고 하나를 고쳐도 다른 하나는 그대로다. 같은 함수의 독립된 두 줄이라 수정 파일은 하나다.

## 원인 후보를 거른 근거

| 후보 | 계산 | 측정값 설명 |
|---|---|---|
| 요일 체계 불일치(51줄) | 월 %w=1≠0 → 통과, 일 %w=0==0 → 거절 | 월요일 완료 · 일요일 거절을 모두 설명 |
| 한도 값 자체가 틀림(64줄) | 값 12는 설정대로 | 한도 안내 자체는 나오므로 설명 못함 |
| 시각 일치 합계(66줄) | 다른 시각의 10개가 0으로 셈 | 12:00 3개 완료 · 같은 시각이면 거절을 설명 |
| 시간대(UTC/Seoul) 문제 | 휴무는 `pickup_date`(날짜 객체)로 비교하므로 영향 없음 | 휴무 증상 설명 못함 |

## 수정 방안 비교

| 구분 | 방안 A (추천) | 방안 B |
|---|---|---|
| 하는 일 | 51줄은 `pickup_date.weekday()`로 비교. 66줄은 서울 날짜가 같은 예약 합계(`pickup_at__date=pickup_date`)로 | `status.daily_status()` 재사용 또는 요일 · 합계를 새 함수로 빼서 판단 |
| 수정 파일 | `reservations/views.py` 1개 | views.py + status.py(또는 새 파일) |
| 화면 값 | 안내 문구 · 우선순위 · 저장 그대로 | 현황 표 코드를 건드려 표 값이 변할 위험 |
| 위험 | `__date`가 서울 시간대인지 확인 필요(settings `TIME_ZONE="Asia/Seoul"`, `USE_TZ=True`) | 「화면 표시용, 판단은 여기서 하지 않는다」(`status.py` docstring) 설계를 깬다 |

방안 A 추천: 수정 파일이 적고 판단 흐름 · 문구 · 숫자를 그대로 둔다.

## 수정 파일 · 건드리지 않을 파일

- 수정: `reservations/views.py`(51줄 비교와 65~68줄 합계 조건뿐)
- 건드리지 않음: `reservations/models.py` · `status.py` · `urls.py` · `seeding.py` · `templates/reservations/*` · `templates/base.html` · `templates/partials/*` · `bakery/settings.py` · `catalog/` 전체 · 안내 문구와 숫자(제약 3)

## 사용처 검색 (Grep)

- `reservation_new`: `reservations/urls.py:8` 한 곳. 다른 곳에서 import하지 않는다.
- `reservations` 앱을 쓰는 곳: `bakery/urls.py:5`(include) · `catalog/management/commands/seed.py:13,25,29`(예약 삭제 · seed 호출만) · `templates/partials/nav_extra.html:2`(링크) · `templates/reservations/done.html:10`(링크)

## 함께 영향받는 화면

- 다른 화면과 판단 코드를 공유하지 않는다.
- 결과가 달라지는 화면: 예약 화면과 예약 완료 화면 아래 「예약 현황」 표(`_status.html`). 표 코드는 안 바뀌고, 수정 뒤에는 월요일 예약과 한도 초과 예약이 새로 쌓이지 않는다.
- 헤더 배너(`templates/partials/header_extra.html`)는 `base.html:57`이 include하고 `templates/reservations/new.html:1` · `done.html:1`이 base를 상속하므로 예약 화면에서도 실행된다. 문제 2가 이 파일을 고쳐도 예약 규칙은 안 바뀌지만, 예약 화면이 오류 없이 열리는지는 영향받는다.

## 영향받는 기능

- 휴무 요일 판단(C1) · 하루 한도 판단(C2 · RP6)
- 우선순위 사슬(PRIO)과 RP2~RP5 안내: 같은 if 사슬이라 고치다 깨질 수 있다
- 저장 1건 · 알림 1건(OK)
- 예약 현황 표 · 헤더 배너: 「새 기능」(체크리스트에 없음)

## 확인하지 못한 것 (추측)

- SQLite에서 서울 날짜 `__date` 변환이 의도대로 동작하는지(실행해 보지 않음)
- 수정 뒤 재현 5번째 행(다른 날은 세지 않음)이 그대로 통과하는지(실행해 보지 않음)
