# 문제 1 코드 리뷰 — review-diff (베이스라인 `baseline-1`)

결론: 범위 · 기능 · 요청 모두 충족. **필수 수정: 없음.**

## 확인한 결과

- **범위 — 지킴.** `git diff baseline-1 --stat`: 바뀐 파일은 `catalog/models.py` · `catalog/views.py` 둘뿐이고, 둘 다 `harness/CONTRACT-1.md` 「문제 기록」의 수정 파일 안이다. `git diff baseline-1 --stat -- harness catalog/tests reservations/tests`는 비어 있다 — 테스트와 검증 도구는 그대로. 템플릿 · seed · `bakery/diagnostics.py` · `catalog/shop_views.py`도 그대로.
- **기능 — 지킴.** `check.py 1`: `[회귀 테스트] 7개 중 7개 통과` · ★ 7개 중 7개 통과 · `[영향 범위] 바꿀 코드 9곳 → 영향을 받는 기능 8개 · 그중 테스트가 없는 기능 0개`. 제약 1(페이지 나누기 없음 — 전체 행 수 600 그대로) · 제약 2(캐시 없음 — 요청마다 새로 읽음) 지킴. 테스트 데이터 값에 맞춘 분기 · 상수 없음(`INGREDIENT_ORDER = "name"`은 정렬 필드 이름, 분기는 미리 읽은 값이 있는지만 본다).
- **요청 — 완료 조건 충족.** `[재현 테스트] 1개 중 1개 통과`. 쿼리 수 케이크 103 → 4 · 식빵·하드빵 603 → 4 · 전체 3,002 → 3(상품 수와 무관). 시간 중앙값 14.7 → 2.7ms · 82.1 → 8.3ms · 401.0 → 34.3ms. 표 해시 4곳(케이크 · 식빵·하드빵 · 전체 · 상세 별점)이 전후 같다 — 보이는 값 그대로.

## 지적 표

필수 수정: 없음

| 구분 | 파일:줄 | 내용 | 고칠 방법 |
|---|---|---|---|
| 참고 | `catalog/models.py:56-57` · `124` | 미리 읽은 재료는 다시 정렬하지 않으므로 R3 가나다순은 `with_list_columns`의 `Prefetch(... order_by(INGREDIENT_ORDER))`에 기댄다. 같은 상수를 써서 지금은 맞다. 다른 곳에서 정렬 없이 `prefetch_related("ingredients")`를 쓰면 순서가 틀어질 수 있다. | 지금은 없음. 다른 화면에서 미리 읽기가 필요하면 `with_list_columns`를 다시 쓴다. |
| 참고 | `catalog/models.py:67-68` · `75-76` | `rating_summary`는 `visible_review_count`가 있는지만 보고 `visible_review_total`도 함께 읽는다. 두 값은 `with_list_columns`에서 늘 함께 붙으므로 지금은 맞다. | 지금은 없음. 집계 이름을 바꿀 때는 둘을 함께 바꾼다. |
| 참고 | (검사 명령) | 리뷰는 `check.py 1`만 돌렸다(측정 기록을 덮어쓰지 않으려고 `--label after`는 돌리지 않음). `[범위]` 줄은 수정 스킬의 `check.py 1 --label after` 출력에서 확인한다. | 수정 스킬 출력: `[범위] 통과 — baseline-1 뒤 수정 파일 2개 중 2개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로` |

## 리뷰 이력

- 1차 리뷰(규칙을 한곳에 모으기 전 코드): 필수 수정 없음. 참고 — 「영업 매장 · 숨김 리뷰 · 이름순 조건이 뷰의 미리 읽기와 모델 속성 두 곳에 있어 규칙을 바꿀 때 둘 다 바꿔야 한다」.
- 같은 때 `mutate.py 1`(고친 뒤 코드)이 `closed-store-stock`을 놓쳤다(6개 중 5개) — 뮤테이션이 바꾸는 모델 쪽 조건이 목록에서 쓰이지 않았기 때문. 조건을 `catalog/models.py`의 `open_stocks` · `visible_reviews` · `with_list_columns` 한 곳으로 모은 뒤 6개 중 6개를 잡았고, 이 문서의 리뷰는 그 뒤 코드에 대한 2차 리뷰다.
