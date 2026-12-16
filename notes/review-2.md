# 문제 2 리뷰 — review-diff (baseline-2 기준, 커밋 전 변경)

**필수 수정: 없음.** 범위 · 기능 · 요청 셋 다 지켰다. 근거는 리뷰어가 돌린 `check.py 2 --label after` 출력이다.

## 확인한 결과

| 구분 | 결과 | 근거 |
|---|---|---|
| 범위 | 지킴 | `git diff baseline-2 --stat`에서 앱 파일은 셋만 바뀌었다: `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html`. `harness/CONTRACT-2.md` 「수정 파일」 줄과 같다. 출력: `[범위] 통과 — baseline-2 뒤 수정 파일 3개 중 3개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로` |
| 기능 | 지킴 | `[회귀 테스트] 4개 중 4개 통과`(★ 4개 모두), `[영향 범위] 바꿀 코드 19곳 → 영향을 받는 기능 7개 · 그중 테스트가 없는 기능 0개`, `[그 밖의 테스트] test_2_ids.py — 3개 중 3개 통과`. 할인율 설정을 읽는 곳은 `catalog/templatetags/member.py:17` 한 곳, 뷰 · 템플릿에 `0.9` · `10%` · 끝자리 처리 없음. `bakery/settings.py:69` 그대로. 테스트 데이터에 맞춘 분기 없음(`member.py:24`의 `if not rate: return price`는 할인율 0인 모든 등급에 맞는 일반 규칙, P1) |
| 요청 | 채움 | `[재현 테스트] 3개 중 3개 통과`. 장바구니 단가/합계 3,910원/7,820원 = 상세 3,910원, 주문 7,820원, 배너 「골드 회원 10% 할인」. `설정 반영 화면 5/5`, `설정 참조 1곳`, `하드코딩 0곳`, `15%로 바꿀 곳: 1곳`(전 4 → 후 1) |

## 지적 표

| 구분 | 파일:줄 | 내용 | 고칠 방법 |
|---|---|---|---|
| 참고 | `templates/partials/header_extra.html:11` | 모든 화면이 쓰는 공용 템플릿이 바뀌었다. 선별 규칙대로 전체 테스트와 `check.py all`이 필요하다 | 커밋 전에 `check.py all` — 메인 대화가 돌렸다: 문제 1 · 2 통과, 문제 3 재현만 실패(아직 고치기 전) |
| 참고 | `catalog/shop_views.py:7` | 뷰가 템플릿 필터 모듈을 직접 가져와 계산 함수로 쓴다. 승인된 추천안(파일 3개, 새 모듈 없음)대로다 | 지금은 없음. 계산 자리를 모듈로 빼려면 범위를 다시 승인받는다 |
| 참고 | `notes/FEATURE_MAP.md` F-PRICING-004 | `discount_rate`에 「공용」 표시가 더해졌다(매핑 유지 규칙) | 없음 |
