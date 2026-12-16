# 문제 1 원인 분석 — 상품 목록이 점점 느려진다

근거: `docs/request-1.md` · `docs/rules-1.md` · `notes/problems.md` 「요청 1」 · `harness/CONTRACT-1.md` 「문제 기록 · 재현」 · 아래 코드 줄.
이번 단계에서는 코드를 고치지 않았다.

## 1. 코드 따라가기 (요청 주소 → 뷰 → 템플릿 → 모델)

| 순서 | 위치 | 하는 일 | 쿼리 |
|---|---|---|---|
| 요청 주소 | `catalog/urls.py:9` | `/products/` → `views.product_list` | — |
| 뷰 | `catalog/views.py:33` | `?category=` 가 있으면 종류를 slug로 찾는다 | 1번 (종류 선택 때만) |
| 뷰 | `catalog/views.py:29` | 판매 중 상품을 종류 순서 · 이름 순으로 고른다. 관련 데이터는 미리 읽지 않는다 | 1번 (`products\|length`가 처음 실행) |
| 뷰 | `catalog/views.py:11` (`category_nav`) | 종류 필터와 종류별 판매 중 상품 수 | 1번 |
| 템플릿 반복문 | `templates/catalog/product_list.html:17` | 상품 한 줄마다 아래 다섯 값을 부른다 | 상품마다 5번 |
| ㄴ 종류 칸 | `product_list.html:20` `product.category.name` | 외래 키를 그때그때 읽는다 | 1번 |
| ㄴ 재료 칸 | `product_list.html:23` → `catalog/models.py:54` `ingredients.order_by("name")` | 상품마다 재료를 조회한다 | 1번 |
| ㄴ 재고 칸 | `product_list.html:24` → `catalog/models.py:62` `stocks.filter(store__is_open=True).aggregate(...)` | 상품마다 영업 매장 재고 합을 조회한다 | 1번 |
| ㄴ 별점 칸 | `product_list.html:27` → `catalog/models.py:68` `reviews.filter(is_hidden=False).aggregate(...)` | `rating_summary`를 같은 줄에서 두 번 부른다(`class` 판단 1번 + 글자 1번). 속성이라 결과를 기억하지 않는다 | 2번 |

## 2. 원인 — 잰 숫자와 맞춰 보기

목록 템플릿이 상품 한 줄마다 종류 · 재료 · 재고 · 별점(두 번)을 따로 읽어 상품마다 쿼리가 5번 나간다(N+1 쿼리).

| 화면 | 고정 쿼리 | 상품 수 × 5 | 계산 | 잰 값 (`harness/CONTRACT-1.md` 재현 표) |
|---|---|---|---|---|
| 케이크 | 3 (종류 찾기 · 목록 · 종류 필터) | 20 × 5 | 103 | 103 ✔ |
| 식빵·하드빵 | 3 | 120 × 5 | 603 | 603 ✔ |
| 전체 | 2 (목록 · 종류 필터, 종류 찾기 없음) | 600 × 5 | 3,002 | 3,002 ✔ |

디버그 바 「쿼리 패턴별로 보기」(케이크)도 같다: 별점 집계 40번, 종류 20번, 재료 20번, 재고 합 20번, 나머지 1번씩 3개.

## 3. 고칠 방법 두 가지

제약 1(페이지를 나누지 않는다) · 제약 2(화면 결과를 저장해 두지 않는다 — 캐시 금지)로 「페이지 나누기」와 「캐시」는 처음부터 뺐다.

| | A. 뷰에서 미리 읽고, 모델 속성이 그 값을 쓴다 (추천) | B. 뷰에서 미리 읽고, 템플릿이 직접 계산한다 |
|---|---|---|
| 방법 | 뷰가 목록을 만들 때 종류(`select_related`) · 재료(이름순 `Prefetch`) · 영업 매장 재고 합과 보이는 리뷰 합 · 수(`Subquery` 집계)를 한 번에 읽는다. 모델 속성 셋은 미리 읽은 값이 있으면 그것으로 계산하고, 없으면(상품 상세 등) 지금처럼 조회한다 | 뷰가 같은 값을 미리 읽고, 템플릿이 새 필드를 바로 쓴다. 「외 N개」 자르기와 반올림은 새 템플릿 필터로 옮긴다 |
| 바꾸는 파일 | `catalog/views.py` · `catalog/models.py` (2개) | `catalog/views.py` · `templates/catalog/product_list.html` · 템플릿 필터 파일 (3개 이상) |
| 화면 값 | 규칙 계산(R3 자르기 · R5 반올림)이 모델 한 곳에 그대로 남아 값이 같다 | 같은 규칙이 모델과 필터 두 곳에 생겨, 상품 상세 별점과 어긋날 위험이 있다 |
| 쿼리 수 | 전체 3개 · 종류 선택 4개 — 상품 수와 무관 (G1: 8개 이하) | 같다 |

미리 확인(코드는 고치지 않고 `manage.py shell`에서 A의 쿼리를 따로 돌려 봄):
- 전체 목록 600개를 읽는 데 쿼리 2개(목록 + 재료). 종류 필터 1개를 더하면 3개, 종류 선택이면 4개.
- 600개 모두 종류 이름 · 재료(이름순) · 영업 매장 재고 합 · 보이는 리뷰 합과 수가 지금 코드의 값과 같았다(다른 상품 0개).
- 주의: 재고와 리뷰를 `annotate(Sum(...))` 두 개로 한꺼번에 조인하면 행이 곱해져 합이 틀린다. 그래서 `Subquery`로 따로 집계한다.
- 주의: 재료 속성은 `ingredients.order_by("name")`를 쓰면 미리 읽은 값을 버리고 다시 조회한다. 미리 읽은 값을 쓰도록 바꿔야 한다.

추천: A. 화면에 보이는 값의 계산식은 그대로 두고, 바꾸는 파일이 적다(2개).

## 4. 범위

- 수정 파일: `catalog/views.py` · `catalog/models.py`
- 건드리지 않을 파일:
  - `templates/catalog/product_list.html` — A에서는 고칠 필요가 없다
  - `catalog/shop_views.py` · `templates/catalog/product_detail.html` — 상품 상세(속성만 함께 쓴다)
  - `catalog/templatetags/` — 회원가는 요청 2
  - `catalog/seeding.py` · `bakery/diagnostics.py` · `harness/`의 `.py` · `catalog/tests/` 제공 도구 — 고치지 않는다(CLAUDE.md 「폴더」 표)
- 함께 영향받는 화면: 상품 상세 `/products/<slug>/` — 리뷰 제목 옆 평균 별점이 같은 `Product.rating_summary`를 쓴다(`templates/catalog/product_detail.html:21`). 홈 `/`은 `category_nav`를 쓰지만 이번에 바꾸지 않는다.
- 영향 요약: 파일 2개를 바꾸면 상품 목록의 종류 · 재료 · 재고 · 별점 칸과 나열 순서, 상품 상세의 리뷰 별점이 영향을 받는다.

## 5. 영향을 받는 기능 (`harness/CONTRACT-1.md` 「영향 범위」 표와 같다)

| 바꿀 코드 | 영향을 받는 기능 | 근거 |
|---|---|---|
| `catalog/views.py:product_list` | 상품 목록에 판매 중인 상품만 보인다 (R1) | `catalog/views.py:29` |
| `catalog/views.py:product_list` | 상품 목록이 종류 순서, 같은 종류 안에서 가나다순으로 나열된다 (R2) | `catalog/views.py:29` |
| `catalog/views.py:product_list` | 상품 목록 「종류」 칸에 종류 이름이 보인다 (새 기능) | `templates/catalog/product_list.html:20` |
| `catalog/views.py:product_list` | 상품명을 누르면 상세 화면으로 간다 (R6) | `templates/catalog/product_list.html:19` |
| `catalog/models.py:Product.ingredient_names` | 상품 목록 「주요 재료」 칸 (R3) | `catalog/models.py:52` · `templates/catalog/product_list.html:23` |
| `catalog/models.py:Product.stock_total` | 상품 목록 「재고」 칸과 「품절」 (R4) | `catalog/models.py:60` · `templates/catalog/product_list.html:24` |
| `catalog/models.py:Product.rating_summary` | 상품 목록 「평균 별점」 칸 (R5) | `catalog/models.py:66` · `templates/catalog/product_list.html:27` |
| `catalog/models.py:Product.rating_summary` | 상품 상세 리뷰 제목 옆 평균 별점 (새 기능) | `templates/catalog/product_detail.html:21` · `catalog/shop_views.py:15` |
| `catalog/views.py:product_list` · `catalog/models.py` 속성 셋 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 (R7) | 미리 읽기는 요청마다 새로 읽는다 — 결과를 저장하면 안 된다(제약 2) |

체크리스트 `notes/keep-1.md`에는 지금 「★ 재고가 없으면 품절」 한 줄뿐이다. 위 기능 중 나머지(특히 새 기능 둘: 목록 종류 칸, 상품 상세 별점)가 빠져 있다.
