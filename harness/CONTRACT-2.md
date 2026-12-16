# 문제 2 회원가 검증 기준 — 지킬 기능과 재현 테스트

- 검증 기준 = 고치기 전후에 바뀌면 안 되는 기능(회귀 테스트)과, 1단계(문제 재현)에서 본 문제를 재현하는 조건(재현 테스트)의 목록이다. 회귀 테스트가 「지킬 기능」 표를, 재현 테스트가 「재현 테스트」 표를 검사한다.
- 개선 요청서: `docs/request-2.md` · 업무 규칙: `docs/rules-2.md`(P1~P4 · 제약 사항)
- 테스트가 「맞다」고 볼 금액은 **업무 규칙으로 계산한 값**이다. 지금 화면에 나오는 금액을 베끼지 않는다(베끼면 버그까지 정답이 된다).
- 표의 번호(R4 · C1 …)는 「기능 한 줄 → 테스트(`test_r4_…`) → 검사 출력에서 그 기능의 한 줄」을 잇는 고리다. 사람은 기능 이름으로 읽는다.

| 이 문서의 절 | 채우는 때 | 채우는 사람 |
|---|---|---|
| 문제 기록 · 재현 | 1단계 문제 재현 | Claude(재서 채우고 내가 승인) |
| 문제 기록 · 원인 분석 추천안, 영향 범위 표의 앞 세 칸 | 2단계 원인 · 범위 | Claude(내가 읽고 판단) |
| 지킬 기능 · 재현 테스트 표의 비어 있는 칸, 영향 범위 표의 마지막 칸, 비교표 | 3단계 기능 중심 테스트 | Claude(내가 쓰기 확인 창에서 확인) |

## 문제 기록

### 재현 — 1단계에 Claude가 재서 채운다(쓰기 확인 창에서 내가 보고 승인한다)

보낼 말: 교안 「1단계 문제 재현」 장의 측정 프롬프트를 내가 Claude 창에 보낸다. 측정 조건: 골드 등급, 호두 깜빠뉴(정가 4,350원) 2개.

| 화면 | 보인 금액·문구 |
|---|---|
| 목록(식빵·하드빵)의 골드 회원가 | 3,910원 |
| 상세 회원가 | 3,910원 |
| 장바구니 단가 / 합계 | 3,920원 / 7,840원 |
| 주문 완료 금액 | 7,820원 |
| 헤더 배너 문구 | 「골드 회원 10% 할인」 |

- 업무 규칙으로 계산한 회원가와 다른 화면: 규칙값은 4,350 × 90 ÷ 100 = 3,915 → 10원 미만 버림 3,910원, × 2 = 7,820원(배너 「골드 회원 10% 할인」)이고, 다른 화면은 장바구니(단가 3,920원 / 합계 7,840원) 하나다(목록 · 상세 · 주문 완료 · 헤더 배너는 규칙값과 같다). 측정 출력 기준으로 할인율을 15%로 덮어쓰면 설정 반영 화면은 2/5(목록 O, 상세 O, 장바구니 X 3,920원, 주문 X 3,910원, 헤더 배너 X 「골드 회원 10% 할인」)이고, 설정 참조 2곳 · 하드코딩 3곳(`catalog/shop_views.py:70` · `catalog/shop_views.py:92` · `templates/partials/header_extra.html:11`)이라 15%로 바꿀 곳이 4곳(설정 1 + 설정을 반영하지 않는 화면 3)이다.

### 원인 분석 추천안 — 2단계(원인 · 범위)에 분석이 끝나면 Claude가 채운다(내가 쓰기 확인 창에서 읽고 판단한다)

「함께 영향받는 화면」 = 바꿀 코드를 함께 쓰는 다른 화면이다(예: 문제 1에서는 상품 상세의 별점 · 홈의 종류 메뉴).

- 원인: 같은 골드 회원가를 세 곳이 각자 계산한다. 목록(`catalog/templatetags/member.py:16-18`)과 상세(`catalog/shop_views.py:17-19`)는 설정을 읽고 10원 미만을 버리고(4,350 × 90 ÷ 100 = 3,915 → 3,910원), 장바구니(`catalog/shop_views.py:70`)는 `0.9`를 직접 적고 10원 단위로 반올림하며(3,915 → 3,920원, × 2 = 7,840원), 주문(`catalog/shop_views.py:92`)은 `0.9`를 직접 적고 버린다(3,910원 × 2 = 7,820원). 헤더 배너(`templates/partials/header_extra.html:11`)는 「10%」를 직접 적었다. 그래서 15%로 바꾸면 목록 · 상세만 따라가고(2/5), 고칠 곳이 4곳이다.
- 추천 방법과 이유: 이미 규칙대로 계산하는 `catalog/templatetags/member.py`를 단 하나의 계산 자리로 삼는다 — `discount_rate`(설정을 읽는 유일한 곳)와 `member_price`(10원 미만 버림, 할인율 0이면 정가)를 두고 배너용 필터를 더한다. 상세 · 장바구니 · 주문 뷰는 이 함수를 부르고, 배너는 필터로 할인율을 적는다. 목록 · 상세 · 주문 금액은 그대로이고 장바구니만 규칙값(3,910원)으로 맞춰지며, 설정 참조 1곳 · 하드코딩 0곳이 된다. 바꾸는 파일이 3개로 새 모듈 `catalog/pricing.py`를 두는 방법(4~5개)보다 적다.
- 수정 파일(이 파일만 수정 스킬이 고친다 — 경로만): catalog/shop_views.py · catalog/templatetags/member.py · templates/partials/header_extra.html
- 건드리지 않을 파일: bakery/settings.py(할인율 값, 제약 3) · catalog/context_processors.py · templates/base.html · templates/catalog/(화면 구성 · 표시 형식, 제약 4) · catalog/templatetags/bakery_format.py · catalog/views.py · catalog/models.py(요청 1) · reservations/(요청 3) · seed · bakery/diagnostics.py · harness/의 .py · catalog/tests/ 제공 도구
- 함께 영향받는 화면: 헤더 배너 · 등급 선택이 있는 모든 화면(`templates/base.html:57` — 홈 · 상품 목록 · 상세 · 장바구니 · 주문 완료 · 픽업 예약 `templates/reservations/new.html:1` · `done.html:1`), 같은 `catalog/shop_views.py`를 쓰는 상품 상세의 별점 · 재료 · 재고(문제 1), `member_price` 필터를 쓰는 상품 목록의 골드 회원가 칸
- 영향 요약(한 문장 — 기능마다의 근거는 아래 「영향 범위」 표): 파일 3개를 바꾸면 상품 목록 · 상세 · 장바구니 · 주문 완료의 회원가 · 줄 금액 · 합계와 모든 화면(예약 포함)의 헤더 배너 할인율 · 등급 선택, 상품 상세의 별점 · 재료 · 재고가 영향을 받는다.
- 자세한 분석: `notes/analysis-2.md`

## 지킬 기능 (회귀 테스트: 고치기 전후 모두 통과)

데이터 · 금액 칸은 3단계(기능 중심 테스트)에 테스트 스킬이 채운다. 금액은 업무 규칙으로 계산한 값과 그 식이다.

| 번호 | 지킬 기능 (사람이 읽는 이름) | 확인할 화면과 입력 | 규칙으로 계산한 금액·문구 (식) |
|---|---|---|---|
| P1 | 일반 등급에는 모든 화면에서 정가가 보인다 | 할인율 설정 일반 0% · 골드 10%. 정가 4,350원 상품 일반 2개 / 같은 상품 골드 2개 / 정가 2,995원 상품 일반 3개 — 목록 · 상세 · 장바구니 · 주문 완료 · 배너(일반 행), 골드 행은 목록 · 상세 · 주문(장바구니 단가는 C1) | 4,350원(정가 그대로, 장바구니 · 주문 단가도 4,350원) / 3,910원(4,350 × 90 ÷ 100 = 3,915 → 10원 미만 버림) / 단가 2,995원 · 줄 금액 8,985원(2,995 × 3) · 배너 없음 |
| P2 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | 골드(할인율 10%), 정가 4,350원(버릴 끝자리 있음) · 5,000원(버릴 끝자리 없음) 각 1개 — 목록 · 상세 · 주문 완료 단가(장바구니 단가는 C1) | 3,910원(4,350 × 90 ÷ 100 = 3,915 → 3,910) / 4,500원(5,000 × 90 ÷ 100 = 4,500 → 4,500) |
| P3 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | 골드, 4,350원 상품 2개 / 4,350원 상품 2개 + 5,000원 상품 1개 담고 주문 — 주문 완료의 줄 금액 · 주문 금액, 장바구니의 줄 금액 · 합계, 주문 1건 저장 · 장바구니 비워짐 | 주문: 줄 금액 7,820원(3,910 × 2), 주문 금액 7,820원 / 줄 금액 7,820원 · 4,500원(4,500 × 1), 주문 금액 12,320원(7,820 + 4,500). 장바구니: 줄 금액 = 표시 단가 × 수량, 합계 = 줄 금액의 합(장바구니 단가 자체는 C1) |
| P4 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | 할인율 설정 골드 10%, 골드 등급으로 홈 · 상품 목록 · 상품 상세 · 장바구니 · 주문 완료 · 픽업 예약 화면 | 「골드 회원 10% 할인」(설정의 골드 할인율 10 → 「골드 회원 10% 할인」), 모든 화면 같은 문구 |

## 재현 테스트 (1단계의 문제를 재현: 고치기 전에는 실패가 정상, 고친 뒤 통과)

| 번호 | 문제 (한 줄) | 확인할 화면과 입력 | 통과 조건 |
|---|---|---|---|
| C1 | 장바구니 단가도 상세 화면의 회원가와 같다 | 할인율 설정 골드 10%, 골드 등급, 호두 깜빠뉴(정가 4,350원) 2개 — 상세 → 장바구니 → 주문 | 골드, 호두 깜빠뉴 2개: 장바구니 단가 = 상세 회원가, 장바구니 합계 = 주문 금액 |
| G1 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | 골드 등급, 호두 깜빠뉴(정가 4,350원) 2개, 할인율을 골드 15%로 덮어씀 — 목록 · 상세 · 장바구니 · 주문 · 헤더 배너 | 테스트 안에서만 할인율을 15%로 덮어쓰고(`override_settings`) `follow_report()`로 다섯 곳 모두 따름(5/5) |
| G2 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | 앱 코드(`catalog/`의 `.py` · `templates/`의 `.html`, tests · migrations 제외) | `source_report()`: 설정 참조 1곳, 하드코딩 0곳 |

- C1은 지금 틀린 **알려진 버그**다. 지금 화면의 장바구니 단가를 정답으로 옮겨 적지 않는다.
- 설정 참조 = 앱 코드가 할인율 설정 `MEMBER_DISCOUNT_RATES`에 접근하는 곳이다. 하드코딩 = 앱 코드(`catalog/`의 `.py`, `templates/`의 `.html`)에 할인 숫자나 문구(`0.9`, `10%` 등)를 직접 적은 곳이다.

## 영향 범위 — 바꿀 코드가 영향을 주는 기능과 그 기능을 지키는 테스트

이번 수정이 어디까지 영향을 주는지를 **기능의 말로** 적는 표다. 왼쪽에서 오른쪽으로 읽는다: 무엇을 바꾸나 → 어느 기능이 영향을 받나 → 근거 → 그 기능을 어느 테스트가 지키나.

- 2단계(원인 · 범위): 원인 분석이 앞의 세 칸을 채운다. 바꿀 함수 · 템플릿마다 그것을 쓰는 곳을 검색해, 영향을 받는 기능을 화면의 말로 적는다. 「지킬 기능」 표에 있는 기능이면 번호를 괄호에 적고, 없으면 「새 기능」이라고 적는다.
- 3단계(기능 중심 테스트): 테스트 스킬이 마지막 칸을 채운다. 영향을 받는 기능마다 그 코드를 실행하는 테스트 번호를 적고, 테스트가 없는 기능은 이유를 적는다.
- 영향을 받는 기능이 내 체크리스트(`notes/keep-2.md`)에 없으면 ★ 줄로 더한다. 검사 출력은 이 표의 기능에 ★를 붙이고, 테스트가 없는 기능을 `[영향 범위]` 줄로 알린다.

| 바꿀 코드 (파일:함수) | 영향을 받는 기능 (어느 화면의 무엇) | 근거 (쓰는 곳 파일:줄) | 실행하는 테스트 |
|---|---|---|---|
| `catalog/templatetags/member.py:member_price` | 상품 목록 골드 회원가 칸 (P2) | `templates/catalog/product_list.html:22` · `catalog/templatetags/member.py:16-18` | P2 · P1 (골드 행의 목록 칸) · G1 |
| `catalog/templatetags/member.py:member_price` | 상품 목록에서 일반 등급은 회원가 칸 없이 정가만 보인다 (P1) | `templates/catalog/product_list.html:14,21-22` · `catalog/context_processors.py:11` | P1 (일반 행의 목록 칸 4,350원 · 2,995원) |
| `catalog/templatetags/member.py:discount_rate`(새 필터) | 헤더 배너의 할인율 문구 (P4) | `templates/partials/header_extra.html:11` · `templates/base.html:57` | P4 · G1 (15%일 때 배너) |
| `catalog/templatetags/member.py` (설정 읽기 한 곳) | 할인율 설정만 바꾸면 다섯 화면이 따라간다 (G1) · 할인율은 설정 한 곳에서만 읽는다 (G2) | `catalog/templatetags/member.py:16` · `catalog/shop_views.py:17` · `bakery/settings.py:69` | G1 · G2 |
| `catalog/shop_views.py:product_detail` | 상품 상세 골드 회원가 (P2), 일반 등급은 정가 (P1) | `catalog/shop_views.py:17-23` · `templates/catalog/product_detail.html:8-9` | P1 · P2 · C1 (상세 회원가와 비교) · G1 |
| `catalog/shop_views.py:product_detail` | 상품 상세 리뷰 제목 옆 평균 별점 (새 기능 · 문제 1 R5) | `catalog/shop_views.py:21` · `templates/catalog/product_detail.html:21` | P1 · P2 (상세를 연다 — 별점 글자는 문제 1의 test_r5_detail_rating_matches_list가 확인) |
| `catalog/shop_views.py:product_detail` | 상품 상세 재료 · 영업 매장 재고 · 리뷰 목록 (새 기능) | `catalog/shop_views.py:24-26` · `templates/catalog/product_detail.html:14,18,22` | P1 · P2 · P4 (상세를 열어 응답 200까지 확인 — 재료 · 재고 · 리뷰 목록 글자를 확인하는 테스트는 없다: 업무 규칙 2에 없는 값이고 keep-1 · keep-2에도 상세의 재료 · 재고 줄이 없다. 상세 열림은 F-COMMON-001 test_pages_open도 확인) |
| `catalog/shop_views.py:product_detail` | 목록의 상품명을 누르면 상세가 열린다 (새 기능 · 문제 1 R6) | `catalog/urls.py:10` · `templates/catalog/product_list.html:19` · `templates/catalog/cart.html:12` | P1 · P2 (screen_prices가 상품 목록 → 상세를 연다 — 링크 주소는 문제 1의 test_r6_name_links_to_detail이 확인) |
| `catalog/shop_views.py:cart_view` | 장바구니 단가가 상세 회원가와 같다 (C1) | `catalog/shop_views.py:68-70` · `templates/catalog/cart.html:13` | C1 · G1 |
| `catalog/shop_views.py:cart_view` | 장바구니 줄 금액 = 단가 × 수량, 합계 = 줄 금액의 합 (P3) | `catalog/shop_views.py:73-74` · `templates/catalog/cart.html:15,20` | P3 (줄 금액 = 표시 단가 × 수량 · 합계 = 줄 금액의 합) · P1 (일반 2,995원 3개 → 줄 금액 8,985원) |
| `catalog/shop_views.py:cart_view` | 장바구니에서 일반 등급은 정가 (P1) | `catalog/shop_views.py:71-72` · `templates/catalog/cart.html:13` | P1 |
| `catalog/shop_views.py:order_create` | 주문 완료 단가가 회원가 규칙값이다 (P2), 장바구니 합계 = 주문 금액 (C1) | `catalog/shop_views.py:91-92,96` · `templates/catalog/order_complete.html:12,19` | P2 · C1 · G1 |
| `catalog/shop_views.py:order_create` | 주문 완료 줄 금액 · 주문 금액 (P3), 일반 등급은 정가 (P1) | `catalog/shop_views.py:93-99` · `catalog/shop_views.py:104-106` · `templates/catalog/order_complete.html:12,14,19` | P3 · P1 |
| `catalog/shop_views.py:order_create` | 주문하면 주문이 저장되고 장바구니가 비워진다 (새 기능) | `catalog/shop_views.py:85,96-100` · `templates/catalog/cart.html:21` | P3 (주문 1건 저장 · 주문 뒤 장바구니가 「비어 있습니다」) |
| `catalog/shop_views.py` (파일 전체) | 할인율은 설정 한 곳에서만 읽고 화면 코드에 숫자를 적지 않는다 (G2) | `catalog/shop_views.py:17,70,92` (지금 설정 참조 1 · 하드코딩 2) | G2 |
| `templates/partials/header_extra.html` | 헤더 배너 「골드 회원 N% 할인」이 실제 할인율과 같다 (P4), 설정만 바꾸면 따라간다 (G1) | `templates/partials/header_extra.html:11` · `templates/base.html:57` | P4 · G1 · P1 (일반 등급은 배너 없음) |
| `templates/partials/header_extra.html` | 모든 화면 머리글의 회원 등급 선택(일반 · 골드 → 적용) (새 기능) | `templates/partials/header_extra.html:2-10` · `catalog/shop_views.py:31-37` · `catalog/urls.py:11` | P1 · P2 · P3 · P4 (모든 테스트가 set_tier로 등급 선택을 보내고, 등급마다 다른 금액 · 배너를 확인) |
| `templates/partials/header_extra.html` (공용) | 홈 · 상품 목록 · 상품 상세 · 장바구니 · 주문 완료 화면이 열린다 (새 기능 · F-COMMON-001) | `templates/base.html:57` · `templates/catalog/home.html:1` · `product_list.html:1` · `product_detail.html:1` · `cart.html:1` · `order_complete.html:1` | P4 (홈 · 상품 목록 · 상품 상세 · 장바구니 · 주문 완료를 골드로 열어 응답 200과 배너 확인) · F-COMMON-001 (test_pages_open) |
| `templates/partials/header_extra.html` (공용) | 픽업 예약 화면(예약 · 예약 완료)이 열리고 골드면 배너가 보인다 (새 기능) | `templates/base.html:57` · `templates/reservations/new.html:1` · `templates/reservations/done.html:1` · `reservations/views.py:27,39,75,84` | P4 (픽업 예약 화면 `/reservations/new/`를 골드로 열어 응답 200과 배너 확인 — 예약 완료 화면은 예약을 실제로 받아야 열리며, 그 흐름은 문제 3 영역(`reservations/`)이라 이 테스트가 열지 않는다. 문제 3 회귀 테스트가 생기면 그 테스트가 연다) |

## 비교표 — 규칙으로 계산한 값과 지금 코드가 낸 값 (3단계에 테스트를 돌린 뒤 Claude가 채운다)

회귀는 같아야 하고(지금 코드도 규칙을 지킨다), 재현은 지금 달라야 한다(4단계 수정에서 고칠 이번 문제다). 회귀인데 다르면 Claude가 멈추고 묻는다.

| 번호 | 규칙으로 계산한 값 | 지금 코드가 낸 값 | 같나 | 뜻 |
|---|---|---|---|---|
| P1 | 일반 4,350원 → 목록 · 상세 · 장바구니 · 주문 4,350원, 배너 없음 / 골드 → 3,910원 / 일반 2,995원 3개 → 단가 2,995원 · 줄 금액 8,985원 · 배너 없음 | 같은 값 | 같다 | 회귀 — 지금 코드도 규칙을 지킨다 |
| P2 | 4,350원 → 3,910원 · 5,000원 → 4,500원 (목록 · 상세 · 주문 단가) | 3,910원 · 4,500원 | 같다 | 회귀 — 지금 코드도 규칙을 지킨다 |
| P3 | 주문: 7,820원 / 7,820원 + 4,500원 = 12,320원. 장바구니: 줄 금액 = 표시 단가 × 수량, 합계 = 줄 금액의 합. 주문 1건 저장 · 장바구니 비워짐 | 같은 값 | 같다 | 회귀 — 지금 코드도 규칙을 지킨다 |
| P4 | 「골드 회원 10% 할인」 (홈 · 목록 · 상세 · 장바구니 · 주문 완료 · 픽업 예약) | 「골드 회원 10% 할인」 (모든 화면) | 같다 | 회귀 — 지금 코드도 규칙을 지킨다(설정 10%일 때) |
| C1 | 장바구니 단가 3,910원 = 상세 회원가 · 장바구니 합계 7,820원 = 주문 금액 | 장바구니 단가 3,920원 · 상세 회원가 3,910원 (장바구니 합계 7,840원 · 주문 금액 7,820원) | 다르다 | 재현 — 4단계에서 고칠 이번 문제(장바구니가 10원 단위 반올림) |
| G1 | 15%일 때 다섯 곳 3,690원 · 「골드 회원 15% 할인」 → 5/5 | 설정 반영 화면 2/5 (장바구니 3,920원 · 주문 3,910원 · 배너 「골드 회원 10% 할인」) | 다르다 | 재현 — 4단계에서 고칠 이번 문제 |
| G2 | 설정 참조 1곳 · 하드코딩 0곳 | 설정 참조 2곳 · 하드코딩 3곳 (`catalog/shop_views.py:70` · `:92` · `templates/partials/header_extra.html:11`) | 다르다 | 재현 — 4단계에서 고칠 이번 문제 |

## 테스트 작성 규칙

- 테스트 파일: `catalog/tests/test_2_features.py`(회귀) · `catalog/tests/test_2_problem.py`(재현). 테스트 이름은 이 문서의 번호로 시작한다(`test_p2_…` · `test_c1_…` · `test_g1_…`).
- 제공 도구(고치지 않는다):
  - `catalog/tests/pricing_flow.py`: `screen_prices(client, slug, quantity, tier)` — 등급 선택 → 목록 → 상세 → 장바구니 → 주문을 따라 하고, 다섯 곳에 보이는 금액과 문구를 읽는다
  - `harness/problems/p2_member_price.py`: `follow_report(seen)`(할인율 15%일 때 다섯 곳이 따르는가), `source_report()`(설정 참조와 하드코딩 위치)
  - `catalog/tests/factories.py`: `make_category` · `make_product`

## 하지 말 것

- 베이스라인 커밋(`baseline-2` 태그) 뒤 테스트 · 검증 기준(「문제 기록」 절은 빼고) · 검증 도구 · seed 수정
