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

---

# 두 번째 리뷰 — code-review (baseline-2..fixed-2)

**필수 수정: 없음.** 범위: 커밋 `fa8f5b7 문제 2 수정` 하나, 앱 파일 3개(`catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html`)가 「수정 파일」과 같다. 테스트 · harness `.py` · seed · `bakery/settings.py` 그대로.

## Standards (CLAUDE.md 「공통 규칙」 · 코드 냄새)

- 어긴 규칙: 0건. 테스트 값에 맞춘 상수나 분기 없음.
- 판단거리 1건(참고): 뷰가 템플릿 필터 모듈(`catalog/templatetags/member.py`)을 직접 가져와 계산 함수로 쓴다(계층 섞임), `member_price as member_price_of` 별칭이 조금 어색하다. 승인된 추천안(파일 3개, 새 모듈 없음)의 결과라 참고로만 둔다.

## Spec (`docs/request-2.md` · `docs/rules-2.md`)

| 항목 | 결과 | 근거 |
|---|---|---|
| P1 일반 등급은 정가 | 지킴 | `member.py`의 `if not rate: return price` — 할인율 0인 모든 등급에 맞는 일반 규칙(정가 2,995원도 그대로) |
| P2 10원 미만 버림, 네 화면 같은 값 | 지킴 | 상세 · 장바구니 · 주문이 모두 `member_price_of(product.price, tier)`를 부른다. 반올림 · `0.9` 없어짐. 4,350 → 3,910원, 15%면 3,690원 |
| P3 줄 금액 · 합계 | 지킴 | 식 그대로, 단가만 공용 함수 값 |
| P4 배너 할인율 | 지킴 | `header_extra.html:11`이 `{{ member_tier\|discount_rate }}%` |
| 제약 1 · 2 설정 한 곳, 화면 코드에 숫자 없음 | 지킴 | `MEMBER_DISCOUNT_RATES`를 읽는 곳은 `member.py:17` 하나 |
| 제약 3 · 4 설정값 · 표시 형식 | 지킴 | `bakery/settings.py:69` 그대로, 문구 틀 · 마크업 그대로 |
| 요청에 없는 동작 | 없음 | — |
| 모르는 등급 값 KeyError | 문제 없음 | `set_tier`가 `TIERS` 값만 세션에 넣는다. 세션 직접 조작만 남고, 상세 화면은 baseline부터 같은 조건 |

## 지적

- 필수 수정: 없음.
- 참고 1: `catalog/shop_views.py:7` 계층 섞임 — 바꾸려면 계산 모듈을 따로 두고 범위를 다시 승인받는다.
- 참고 2: `templates/partials/header_extra.html:11` 공용 템플릿 변경 — 전체 테스트 · `check.py all` 필요(메인 대화가 돌렸다: 세 문제 모두 통과).
- 참고 3: 배너 조건 `member_tier == "gold"`는 등급 이름을 그대로 적었다. 제약 2가 막는 할인 숫자 · 문구는 아니라 위반 아님. 등급이 늘면 손볼 자리다.

받을 지적: 없음.
