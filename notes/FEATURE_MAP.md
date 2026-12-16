# 기능–코드–테스트 매핑

파일을 고쳤을 때 돌릴 테스트를 찾는 표다. 한 행 = 기능 하나. 규칙은 CLAUDE.md 「이름 규칙」 · 「공통 규칙」(선별 규칙 · 매핑 유지 규칙)을 따른다.

- 코드 칸: 이 기능을 만드는 `파일:함수`(템플릿은 파일만). 모든 화면이 실행하는 코드에는 「공용」을 붙인다.
- 테스트 칸: `테스트 ID → 테스트 이름`을 ` · `로 잇는다. 아직 테스트를 만들기 전인 기능은 비워 둔다(ID 검사가 건너뛴다).
- 고친 파일이 어느 행의 코드 칸에 있으면 그 행의 테스트만 먼저 돌리고, 「공용」이거나 어느 행에도 없으면 전부 돌린다. 끝에는 늘 `check.py all`.

## 문제 1 — 상품 목록 (CATALOG)

| 기능 ID | 기능 | 코드 | 테스트 | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list` | T-CATALOG-001-FUNC-001 → test_r1_only_active_products_listed | R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-002-FUNC-001 → test_r2_sorted_by_category_order_then_name · T-CATALOG-002-FUNC-002 → test_r2_category_column_shows_category_name | R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/models.py:Product.ingredient_names` · `templates/catalog/product_list.html` | T-CATALOG-003-FUNC-001 → test_r3_three_ingredients_shown_in_full · T-CATALOG-003-FUNC-002 → test_r3_four_ingredients_sorted_and_shortened | R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/models.py:Product.stock_total` · `templates/catalog/product_list.html` | T-CATALOG-004-FUNC-001 → test_r4_stock_counts_open_stores_only · T-CATALOG-004-FUNC-002 → test_r4_soldout_boundary | R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다(목록 · 상세) | `catalog/models.py:Product.rating_summary` · `templates/catalog/product_list.html` · `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` | T-CATALOG-005-FUNC-001 → test_r5_rating_excludes_hidden_and_rounds_half_up · T-CATALOG-005-FUNC-002 → test_r5_no_review_boundary · T-CATALOG-005-FUNC-003 → test_r5_detail_rating_matches_list | R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `templates/catalog/product_list.html` · `catalog/shop_views.py:product_detail` | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail | R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list` · `catalog/models.py:Product` | T-CATALOG-007-FUNC-001 → test_r7_changes_show_on_next_request | R7 |
| F-CATALOG-008 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | `catalog/views.py:product_list` | T-CATALOG-008-PERF-001 → test_g1_query_count_independent_of_product_count | G1 |

## 문제 2 — 회원가 (PRICING)

| 기능 ID | 기능 | 코드 | 테스트 | 검증 기준 번호 |
|---|---|---|---|---|
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `templates/catalog/product_list.html` · `catalog/context_processors.py:member` 「공용」 | T-PRICING-001-FUNC-001 → test_p1_basic_sees_list_price_everywhere | P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/templatetags/member.py:member_price` · `templates/catalog/product_list.html` · `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `templates/catalog/order_complete.html` | T-PRICING-002-FUNC-001 → test_p2_gold_price_floors_to_10won | P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | `catalog/shop_views.py:cart_view` · `templates/catalog/cart.html` · `catalog/shop_views.py:order_create` · `catalog/shop_views.py:order_complete` · `templates/catalog/order_complete.html` | T-PRICING-003-FUNC-001 → test_p3_line_is_unit_times_quantity_and_total_is_sum | P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `templates/partials/header_extra.html` 「공용」 · `templates/base.html` 「공용」 · `catalog/templatetags/member.py:discount_rate` 「공용」(헤더 배너가 모든 화면에서 부른다) · `catalog/context_processors.py:member` 「공용」 | T-PRICING-004-FUNC-001 → test_p4_banner_shows_applied_rate | P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/templatetags/member.py:member_price` | T-PRICING-005-REG-001 → test_c1_cart_unit_matches_detail_member_price | C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `bakery/settings.py:MEMBER_DISCOUNT_RATES` · `catalog/templatetags/member.py` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `templates/partials/header_extra.html` 「공용」 | T-PRICING-006-REG-001 → test_g1_all_five_screens_follow_discount_setting | G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | `catalog/templatetags/member.py` · `catalog/shop_views.py` · `templates/partials/header_extra.html` 「공용」 (검사 대상: `catalog/`의 `.py` · `templates/`의 `.html` 전체) | T-PRICING-007-REG-001 → test_g2_discount_read_once_no_hardcoding | G2 |

## 문제 3 — 픽업 예약 (PICKUP)

| 기능 ID | 기능 | 코드 | 테스트 | 검증 기준 번호 |
|---|---|---|---|---|
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new` · `reservations/models.py:Reservation.confirmation_code` · `templates/reservations/done.html` · `reservations/status.py:daily_status` · `templates/reservations/_status.html` | T-PICKUP-001-FUNC-001 → test_ok_valid_reservation_saved_with_notification · T-PICKUP-001-FUNC-002 → test_ok_invalid_input_shows_check_message_and_saves_nothing · T-PICKUP-001-FUNC-003 → test_ok_status_table_shows_daily_total_and_limit | OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new` · `templates/reservations/new.html` | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_hours_until_30min_before_close | RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new` · `templates/reservations/new.html` | T-PICKUP-003-FUNC-001 → test_rp3_pickup_from_two_hours_after_now | RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new` · `templates/reservations/new.html` | T-PICKUP-004-FUNC-001 → test_rp4_pickup_date_within_seven_days | RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new` · `templates/reservations/new.html` | T-PICKUP-005-FUNC-001 → test_rp5_quantity_one_to_ten | RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new` · `reservations/models.py:DailyCapacity` · `templates/reservations/new.html` | T-PICKUP-006-FUNC-001 → test_rp6_same_time_over_daily_limit_shows_left | RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new` · `templates/reservations/new.html` | T-PICKUP-007-FUNC-001 → test_prio_only_highest_priority_message_shown | PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new` · `reservations/models.py:PickupSetting` · `templates/reservations/new.html` | T-PICKUP-008-REG-001 → test_c1_closed_weekday_rejected_open_weekday_accepted · T-PICKUP-008-REG-002 → test_c1_other_stores_closed_weekday | C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new` · `reservations/models.py:DailyCapacity` · `templates/reservations/new.html` | T-PICKUP-009-REG-001 → test_c2_daily_limit_counts_whole_day · T-PICKUP-009-REG-002 → test_c2_day_boundary_is_seoul_date | C2 |

## 공통 (COMMON)

| 기능 ID | 기능 | 코드 | 테스트 | 검증 기준 번호 |
|---|---|---|---|---|
| F-COMMON-001 | 홈 · 상품 목록 · 종류별 목록 · 상품 상세 화면이 열린다 | `templates/base.html` 「공용」 · `templates/partials/nav_extra.html` 「공용」 · `templates/partials/header_extra.html` 「공용」 · `catalog/context_processors.py:member` 「공용」 · `catalog/views.py:home` · `catalog/views.py:category_nav` | T-COMMON-001-FUNC-001 → test_pages_open | - |
| F-COMMON-002 | 픽업 예약 화면이 열린다(메뉴 「픽업 예약」에서) | `templates/base.html` 「공용」 · `templates/partials/nav_extra.html` 「공용」 · `templates/partials/header_extra.html` 「공용」 · `reservations/urls.py` · `reservations/views.py:reservation_new` · `templates/reservations/new.html` · `templates/reservations/_status.html` · `reservations/status.py:daily_status` | T-COMMON-002-FUNC-001 → test_ok_reservation_page_opens_from_menu | - |
