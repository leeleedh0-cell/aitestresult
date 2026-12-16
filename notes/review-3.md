# 문제 3 리뷰 — review-diff (fixed-2 기준, 커밋 전 변경)

**필수 수정: 없음.** 범위 · 기능 · 요청이 모두 통과했다. 근거는 리뷰어가 돌린 `check.py 3 --label after --base fixed-2` 출력이다.

## 확인한 결과

| 구분 | 결과 | 근거 |
|---|---|---|
| 범위 | 통과 | fixed-2 뒤로 바뀐 파일은 `reservations/views.py` 하나(7줄 추가 · 2줄 삭제)로 `harness/CONTRACT-3.md` 「수정 파일」과 같다. `git diff baseline-3 -- reservations/tests harness` 비어 있음. 출력: `[범위] 통과 — fixed-2 뒤 수정 파일 1개 중 1개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로` |
| 기능 | 통과 | `[회귀 테스트] 7개 중 7개 통과`(★ 7개 모두), `[영향 범위] … 테스트가 없는 기능 0개`, `[그 밖의 테스트] test_3_ids.py — 3개 중 3개 통과`. 제약 1(안내 순서, `views.py:47-75` elif 순서 그대로) · 제약 2(저장과 알림 줄 손대지 않음) · 제약 3(문구 · 숫자 그대로). 요일은 `pickup_date.weekday()`, 그날 합계는 서울 날짜 범위 — 특정 날짜 · 매장 · 상품 값에 맞춘 분기 없음 |
| 요청 | 통과 | `[재현 테스트] 2개 중 2개 통과`(C1 휴무 요일 2건 중 2건 · C2 하루 한도 3건 중 3건이 규칙과 같음), 측정 `규칙과 같은 경우 5/5`(전 2 → 후 5) |

## 지적 표

| 구분 | 파일:줄 | 내용 | 고칠 방법 |
|---|---|---|---|
| 참고 | `reservations/views.py:66-67` | 그날의 경계를 서울 시각으로 만든다. 예약 현황 표의 묶음 기준(`reservations/status.py:25`)과 같다 | 없음 |
| 참고 | `reservations/views.py:51` | 모든 매장의 휴무 요일 판단이 바뀐다(강남점 · 판교점 · 일산점 포함). 원인 분석이 예상한 범위이고 `test_c1_other_stores_closed_weekday` 통과 | 없음 |
| 참고 | `notes/FEATURE_MAP.md` | 바뀐 파일이 이미 픽업 행들에 있고 새 파일이 없어 매핑 변경 불필요 | 없음 |
| 참고 | (검사 명령) | 끝에 `check.py all` 필요 — 메인 대화가 돌렸다: 문제 1 · 2 · 3 모두 통과 | 없음 |
| 참고 | `harness/results/3/measure-after.json` | 커밋 전(`fixed-2-dirty`) 측정 | 커밋 뒤 after만 다시 측정 |
