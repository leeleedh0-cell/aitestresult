# 문제 2 원인 분석 — 골드 회원 금액이 화면마다 다르다

근거: `docs/request-2.md` · `docs/rules-2.md` · `notes/problems.md` 「요청 2」 · `harness/CONTRACT-2.md` 「문제 기록 · 재현」 · `harness/problems/p2_member_price.py` · 아래 코드 줄.
이번 단계에서는 코드를 고치지 않았다. 측정: `.venv/bin/python harness/measure.py 2 --label analysis`.

## 1. 코드 따라가기 (요청 주소 → 뷰 → 템플릿 → 계산)

측정 조건: 골드 등급, 호두 깜빠뉴(정가 4,350원) 2개.

| 순서 | 위치 | 하는 일 | 계산 (4,350원 · 골드) |
|---|---|---|---|
| 설정 | `bakery/settings.py:69` | `MEMBER_DISCOUNT_RATES = {"basic": 0, "gold": 10}` | 할인율 10 |
| 모든 화면 | `bakery/settings.py:43` → `catalog/context_processors.py:6-13` | 세션의 등급 → `member_tier` · `member_tier_label` · `show_member_price` | — |
| 모든 화면 | `templates/base.html:57` → `templates/partials/header_extra.html:11` | 골드면 배너 「골드 회원 10% 할인」 — 문구를 직접 적었다(설정을 읽지 않는다) | 「10%」 고정 |
| 목록 `/products/` | `catalog/urls.py:9` → `catalog/views.py:27` → `templates/catalog/product_list.html:22` | `product.price\|member_price:member_tier` | — |
| ㄴ 필터 | `catalog/templatetags/member.py:14-18` | 설정을 읽어(:16) `price*(100-rate)//100`, 10원 미만 버림(:18) | 3915 → **3,910원** |
| 상세 `/products/<slug>/` | `catalog/urls.py:10` → `catalog/shop_views.py:14-28` | 설정을 읽어(:17) 같은 식을 **다시 적었다**(:18-19) → `product_detail.html:9` | 3915 → **3,910원** |
| 장바구니 `/cart/` | `catalog/urls.py:12` → `catalog/shop_views.py:59-75` | 골드면 `Decimal(price * 0.9).quantize(Decimal("1E1"), ROUND_HALF_UP)` (:70) — 설정을 읽지 않고, **10원 단위 반올림** | 3915 → **3,920원**, × 2 = 7,840원 (`cart.html:13,15,20`) |
| 주문 `/order/` | `catalog/urls.py:15` → `catalog/shop_views.py:78-101` | 골드면 `int(price * 0.9) // 10 * 10` (:92) — 설정을 읽지 않고, 버림. `OrderLine.unit_price`와 `Order.total`에 저장한다(:96-99) | 3915 → 3,910원, × 2 = 7,820원 |
| 주문 완료 `/order/<번호>/` | `catalog/urls.py:16` → `catalog/shop_views.py:104-106` → `order_complete.html:12,14,19` | 저장된 단가 · 줄 금액 · 합계를 보인다(계산하지 않는다) | **7,820원** |

## 2. 원인 — 잰 숫자와 맞춰 보기

같은 회원가를 세 곳이 각자 계산한다. 그중 장바구니만 끝자리를 **반올림**하고, 장바구니와 주문은 할인율을 **설정 대신 `0.9`로 직접** 적었다. 헤더 배너도 「10%」를 직접 적었다.

| 화면 | 코드의 식 | 계산 | 잰 값 (재현 표) |
|---|---|---|---|
| 목록 | `member.py:17-18` 버림 | 4,350 × 90 ÷ 100 = 3,915 → 3,910 | 3,910원 ✔ |
| 상세 | `shop_views.py:18-19` 버림 | 3,915 → 3,910 | 3,910원 ✔ |
| 장바구니 단가 / 합계 | `shop_views.py:70` 반올림(ROUND_HALF_UP, 10원 단위) | 4,350 × 0.9 = 3915.0 → 3,920 / × 2 = 7,840 | 3,920원 / 7,840원 ✔ |
| 주문 완료 | `shop_views.py:92` 버림 | int(3915.0) = 3915 → 3,910 × 2 = 7,820 | 7,820원 ✔ |
| 헤더 배너 | `header_extra.html:11` 직접 적은 문구 | — | 「골드 회원 10% 할인」 ✔ |

할인율 15%로 덮어썼을 때(측정 출력)도 같은 원인으로 설명된다: 목록 · 상세는 설정을 읽으니 3,690원(O), 장바구니는 `0.9`라 그대로 3,920원(X), 주문은 `0.9`라 3,910원(X), 배너는 그대로 「10%」(X). 결과: 설정 반영 2/5, 설정 참조 2곳, 하드코딩 3곳.

## 3. 할인율을 15%로 바꿀 때 고칠 곳의 수

| | 지금 코드 | 고친 뒤 (목표) |
|---|---|---|
| 설정 | `bakery/settings.py:69` | `bakery/settings.py:69` |
| 장바구니 | `catalog/shop_views.py:70` (`0.9`) — 숫자만 `0.85`로 바꿔도 반올림 때문에 3,697.5 → 3,700원으로 틀린다. 끝자리 처리도 고쳐야 한다 | — |
| 주문 | `catalog/shop_views.py:92` (`0.9`) | — |
| 헤더 배너 | `templates/partials/header_extra.html:11` (「10%」) | — |
| 합계 | **4곳** (측정 「15%로 바꿀 곳: 4곳」과 같다) | **1곳** |

- `shop_views.py:69` · `:92`의 주석에도 「10%」가 있다. 코드는 아니지만 함께 낡는다.
- 계산이 설정을 읽는 곳도 둘이다(`member.py:16` · `shop_views.py:17`). 같은 규칙(10원 미만 버림)이 두 파일에 적혀 있다.

## 4. 고칠 방법 두 가지

빼고 시작한 방법: 설정값 변경(제약 3), 뷰 · 템플릿에 할인 숫자 · 문구 · 끝자리 처리를 남기는 방법(제약 2), 표시 형식 · 화면 구성 변경(제약 4).

| | A. 이미 규칙대로 계산하는 `member.py`를 단 하나의 계산 자리로 삼는다 (추천) | B. 새 모듈 `catalog/pricing.py`에 계산을 모은다 |
|---|---|---|
| 방법 | `member.py`에 `discount_rate(tier)`(설정을 읽는 유일한 곳), `member_price(price, tier)`(버림 규칙), 배너용 필터 `discount_rate`를 둔다. `shop_views.py`의 상세 · 장바구니 · 주문은 이 `member_price`를 부르고, 자기 설정 읽기 · `0.9` · 반올림을 지운다. `header_extra.html`은 `{% load member %}`를 넣고 `골드 회원 {{ member_tier\|discount_rate }}% 할인`으로 바꾼다 | `pricing.py`가 설정 읽기와 버림 규칙을 갖는다. `member.py` 필터 · `shop_views.py` 세 뷰가 이를 부른다. 배너는 필터나 `context_processors.py`가 넘긴 할인율로 적는다 |
| 바꾸는 파일 | `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html` (3개) | `catalog/pricing.py`(새 파일) · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html` (+ `catalog/context_processors.py`) (4~5개) |
| 화면 값 (10%) | 목록 · 상세 · 주문은 그대로 3,910원. 장바구니만 3,920 → 3,910원(C1이 기대하는 수정) | 같다 |
| 규칙 계산 위치 | 한 곳(`member.py`). 설정 참조 1곳 · 하드코딩 0곳 | 한 곳(`pricing.py`). 설정 참조 1곳 · 하드코딩 0곳 |
| 단점 | 뷰가 템플릿 필터 모듈을 가져다 쓴다(층이 어색하다) | 파일이 1~2개 많다 |

미리 확인(앱 코드는 고치지 않고 식만 계산): 버림 식 `p*(100-r)//100`은 4,350 → 3,910 · 5,000 → 4,500 · 2,990 → 2,690(10%), 4,350 → 3,690(15%)으로 규칙과 같다. 장바구니 식에 0.85만 넣으면 3,700원이라 틀린다.

주의: 일반 등급은 정가 그대로여야 한다(P1). 할인율 0이면 정가를 돌려주게 한다(정가 끝자리가 0이 아니면 버림이 걸린다).

추천: A. 화면에 보이는 값의 계산식은 이미 규칙대로인 목록 필터 그대로이고, 장바구니만 바뀌며 그 변화가 이번 문제다. 바꾸는 파일이 가장 적고(3개), 설정 읽기 1곳 · 하드코딩 0곳이 된다.

## 5. 범위

- 수정 파일: `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html`
- 건드리지 않을 파일: `bakery/settings.py`(제약 3) · `catalog/context_processors.py` · `templates/catalog/` 화면 템플릿 · `templates/base.html`(제약 4) · `catalog/templatetags/bakery_format.py` · `catalog/views.py` · `catalog/models.py`(요청 1) · `reservations/`(요청 3) · seed · `bakery/diagnostics.py` · `harness/`의 `.py` · 제공 테스트 도구
- 함께 영향받는 화면: 헤더 배너 · 등급 선택이 있는 모든 화면(`templates/base.html:57` — 홈 · 상품 목록 · 상세 · 장바구니 · 주문 완료 · 픽업 예약), 같은 `shop_views.py`를 쓰는 상품 상세의 별점 · 재료 · 재고(문제 1), `member_price` 필터를 쓰는 상품 목록의 골드 회원가 칸
- 영향 요약: 파일 3개를 바꾸면 상품 목록 · 상세 · 장바구니 · 주문 완료의 회원가 · 줄 금액 · 합계, 모든 화면(예약 포함)의 헤더 배너 할인율과 등급 선택, 상품 상세의 별점 · 재료 · 재고가 영향을 받는다.

## 6. 영향을 받는 기능

`harness/CONTRACT-2.md` 「영향 범위」 표와 같다. 체크리스트(`notes/keep-2.md`)에 없던 기능: P2 · P3 · P4와 새 기능(상품 상세 별점 · 재료 · 재고, 상품명 → 상세 링크, 주문 저장과 장바구니 비우기, 머리글 회원 등급 선택, 모든 화면 열림).
