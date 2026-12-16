# 문제 3 원인 분석 — 받으면 안 되는 픽업 예약이 들어온다

근거: `docs/request-3.md` · `docs/rules-3.md` · `notes/problems.md` 「요청 3」 · `harness/CONTRACT-3.md` 「문제 기록 · 재현」 · 아래 코드 줄.
이번 단계에서는 코드를 고치지 않았다. 다시 잰 값: `measure.py 3 --label analysis` → 규칙과 같은 경우 2/5(재현 표와 같다).

## 1. 코드 따라가기 (요청 주소 → 뷰 → 템플릿 → 모델)

| 순서 | 위치 | 하는 일 |
|---|---|---|
| 요청 주소 | `bakery/urls.py:5` · `reservations/urls.py:8` | `/reservations/new/` → `views.reservation_new` |
| 메뉴 | `templates/partials/nav_extra.html:2` | 모든 화면 머리의 「픽업 예약」 링크 |
| 뷰 (GET) | `reservations/views.py:23-27` | 빈 양식(내일 11:00, 1개)과 예약 현황 표를 보여 준다 |
| 뷰 입력 해석 | `reservations/views.py:30-39` | 매장 · 상품 · 수량 · 날짜 · 시각을 읽고, 틀리면 「입력을 확인해 주세요…」(400) |
| 뷰 | `reservations/views.py:41-42` | 지금 = 서울 시각, 픽업 일시 = 서울 시각 aware datetime(저장은 UTC) |
| 규칙 RP5 | `reservations/views.py:47-48` | 수량 1~10 |
| 규칙 RP4 | `reservations/views.py:49-50` | 오늘~7일째 |
| 규칙 RP1 | `reservations/views.py:51-52` | `int(pickup_date.strftime("%w")) == setting.closed_weekday` — `%w`는 0=일 … 6=토 |
| ㄴ 휴무 설정 | `reservations/models.py:9,14` · `reservations/seeding.py:11-21` | `closed_weekday`는 0=월 … 6=일(본점 0=월요일) |
| ㄴ 안내 문구 | `reservations/views.py:52` | 요일 이름은 고른 날이 아니라 `WEEKDAYS[setting.closed_weekday]`(본점이면 늘 「월요일」) |
| 규칙 RP2 | `reservations/views.py:54-59` | 여는 시각 ~ 마감 30분 전 |
| 규칙 RP3 | `reservations/views.py:60-61` | 지금부터 2시간 뒤부터 |
| 규칙 RP6 | `reservations/views.py:63-64` | 매장 · 상품 한도(행이 없으면 20) |
| ㄴ 그날 합계 | `reservations/views.py:65-67` | `Reservation.objects.filter(store, product, pickup_at=pickup_at)` — 픽업 **일시가 똑같은** 예약만 더한다 |
| ㄴ 판단 · 안내 | `reservations/views.py:69-70` | `already + quantity > daily_limit`이면 「남은 수량 N개」 |
| 거절 | `reservations/views.py:72-75` → `templates/reservations/new.html:5` | 안내 하나만 보여 주고 저장하지 않는다 |
| 저장과 알림 | `reservations/views.py:78-84` → `templates/reservations/done.html:5` | 예약 1건 + 알림 1건, 「예약 완료: 확인 번호 P00001」 |
| 예약 현황 표 | `reservations/status.py:15-40` → `templates/reservations/_status.html` | 예약을 **서울 날짜**(`status.py:25`) · 매장 · 상품별로 더해 한도와 견준다(화면 표시만) |

## 2. 원인 — 세 결과와 맞춰 보기

원인은 두 개이고 서로 다르다.
- 원인 1(RP1): `views.py:51`이 `%w`(0=일요일)로 고른 날의 요일 번호를 구해, 0=월요일 기준인 `closed_weekday`와 견준다. 한 칸씩 어긋나서, 휴무 요일 바로 앞 요일을 휴무로 판단한다.
- 원인 2(RP6): `views.py:66`이 이미 잡힌 예약을 `pickup_at=pickup_at`(같은 일시)로 고른다. 그래서 그날 하루가 아니라 같은 시각의 예약만 더한다.

| 경우 (지금 2026-12-01(화) 14:00) | 코드로 계산 | 코드가 내는 결과 | 잰 값 / 사람이 본 값 |
|---|---|---|---|
| 12-07(월) 11:00, 2개 | `%w`=1 ≠ 0 → 휴무 아님 → RP2 · RP3 통과 → 같은 일시 합계 0 + 2 ≤ 12 | 예약 완료 P00001 | 「예약 완료: 확인 번호 P00001」 맞음 |
| 12-06(일) 11:00, 2개 | `%w`=0 = 0 → 휴무, 문구 요일 = `WEEKDAYS[0]` = 월 | 「선택한 날(월요일)은 본점 휴무일입니다.」 | 같은 문구 맞음(일요일을 골랐는데 「월요일」로 나오는 까닭도 설명됨) |
| 12-02 11:00에 10개가 있을 때 12:00에 3개 | 12:00과 같은 일시의 합계 = 0 → 0 + 3 ≤ 12 | 예약 완료 P00002 | 「예약 완료: 확인 번호 P00002」 맞음 |
| (사람이 본 것) 같은 날 11:00 · 12:00에 10개씩 | 둘째도 같은 일시 합계 0 → 10 ≤ 12 | 둘 다 접수, 그날 20개 | 20개 접수, 예약 현황 표 「한도 초과」(표는 `status.py:25` 서울 날짜로 더하므로 20 > 12) 맞음 |
| 10 + 2 = 12 · 다른 날 10개 | 버그가 있어도 결과가 규칙과 같다(0 + 2, 0 + 10 ≤ 12) | 예약 완료 | 「같다」 2건 → 2/5 맞음 |

다른 매장에도 같은 어긋남이 있다(설정 `reservations/seeding.py:13-20`): 강남점(6=일요일 휴무)은 지금 토요일을 거절하고 일요일을 받는다. 판교점(1=화)은 지금 월요일을 거절하고, 일산점(2=수)은 지금 화요일을 거절한다.

## 3. 고칠 방법 두 가지

제외한 방법:
- 휴무 요일 데이터를 0=일 기준으로 바꾸는 방법. seed는 고치지 않으며, `PickupSetting.label`(`models.py:18`)과 표의 휴무 표시가 깨진다.
- 안내 순서 · 문구 · 숫자를 바꾸는 방법. 제약 1 · 3에 걸린다.

| | A. 뷰의 두 줄만 고친다 (추천) | B. 규칙 계산을 공용 함수로 옮긴다 |
|---|---|---|
| 방법 | 51행: 요일을 `pickup_date.weekday()`(0=월)로 구한다. 66행: 같은 일시 대신 그날 서울 시각 00:00 이상 ~ 다음 날 00:00 미만으로 고른다(`USE_TZ=True` · `TIME_ZONE="Asia/Seoul"`) | `PickupSetting`에 「이 날이 휴무인가」 메서드를 두고, `status.py`에 「그날 합계」 함수를 두어 뷰와 예약 현황 표가 함께 쓴다 |
| 바꾸는 파일 | `reservations/views.py` (1개) | `reservations/views.py` · `reservations/models.py` · `reservations/status.py` (3개) |
| 화면 값 | 판단 순서(elif 사슬) · 문구 · 설정 숫자 · 저장과 알림 줄이 그대로다. 다른 규칙의 결과는 같다 | 같아야 하지만, 예약 현황 표와 매장 선택 목록의 휴무 표시까지 바뀐 코드를 탄다 |
| 규칙 계산 위치 | 「그날」의 뜻(서울 날짜)이 뷰와 `status.py:25` 두 곳에 남는다(지금도 두 곳) | 한 곳으로 모인다 |
| 영향 범위 | 픽업 예약 화면의 판단만 | 예약 현황 표 · 매장 목록 표시까지 넓어진다 |

주의: 날짜 범위는 UTC가 아니라 서울 날짜로 잘라야 한다. 저장은 UTC라서 서울 08:00 예약이 UTC로는 전날 23:00이다(`status.py:19`).

추천: A. 고치는 파일이 1개이고, 요청이 말한 두 판단만 바뀐다. 나머지 규칙 · 순서 · 문구 · 숫자 · 저장은 같은 줄로 남는다.

## 4. 범위

- 수정 파일: `reservations/views.py`
- 건드리지 않을 파일: `reservations/models.py` · `reservations/status.py` · `templates/reservations/` · `reservations/urls.py` · `templates/partials/nav_extra.html` · `templates/base.html` · `bakery/settings.py`(규칙 숫자, 제약 3) · `catalog/` 전체(요청 1 · 2) · seed · `bakery/diagnostics.py` · `harness/`의 `.py` · `reservations/tests/flow.py`
- 함께 영향받는 화면: 없다. `reservation_new`는 `/reservations/new/` 한 곳에서만 쓰인다(`reservations/urls.py:8`). 같은 뷰가 그리는 예약 완료 화면과 예약 현황 표는 같은 주소다. 다른 매장의 휴무 판단도 같은 줄을 타서 함께 바뀐다.
- 영향 요약: 파일 1개를 바꾸면 픽업 예약 화면의 휴무 요일 판단(모든 매장)과 하루 한도 판단(남은 수량 안내 포함)이 영향을 받는다. 같은 함수의 나머지 규칙(RP2~RP5) · 안내 우선순위 · 저장과 알림도 함께 실행된다.

## 5. 두 증상은 같은 원인인가

다른 원인이다.

| | 휴무 요일 | 하루 한도 |
|---|---|---|
| 줄 | `views.py:51` | `views.py:65-67` |
| 잘못 | 요일 번호 기준(0=일 vs 0=월) | 합계 범위(같은 일시 vs 그날) |
| 측정 | C1 2건 중 0건 맞음 | C2 3건 중 1건(넘는 경우)만 틀림 |
| 하나만 고치면 | C2는 그대로 틀린다 | C1은 그대로 틀린다 |

## 6. 영향을 받는 기능

`harness/CONTRACT-3.md` 「영향 범위」 표와 같다. 체크리스트(`notes/keep-3.md`)에 없던 기능: OK · RP3 · RP4 · RP5 · RP6 · PRIO와 새 기능(예약 현황 표, 다른 매장 휴무 요일, 한도 행이 없을 때 20개, 서울 날짜 경계, 입력 오류 안내, 예약 화면 열림 — F-COMMON-002).
