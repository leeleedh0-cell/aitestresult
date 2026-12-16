"""문제 2 회원가 — 재현 테스트. 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다.

정답은 업무 규칙(docs/rules-2.md P2 · P3 · 제약 1 · 2)으로 계산한 값이다. 지금 화면의 장바구니 금액을 정답으로 옮겨 적지 않는다.
G1 · G2는 측정과 같은 잣대(harness/problems/p2_member_price.py의 follow_report · source_report)를 쓴다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import follow_report, source_report


class MemberPriceProblemTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        bread = make_category("식빵 · 하드빵", "bread", display_order=1)
        make_product("호두 깜빠뉴", bread, price=4350, slug="walnut-campagne")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_matches_detail_member_price(self):
        # Given: 할인율 골드 10%, 골드 등급, 호두 깜빠뉴(4,350원) 2개 — 규칙값 3,910원(3,915 → 버림), × 2 = 7,820원
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 10}):
            # When: 상세 → 장바구니 → 주문
            seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
        # Then: 장바구니 단가 = 상세 회원가 = 3,910원, 장바구니 합계 = 주문 금액 = 7,820원
        self.assertEqual(
            {"cart_unit": seen["cart_unit"], "cart_total": seen["cart_total"]},
            {"cart_unit": seen["detail"], "cart_total": seen["order_total"]},
            f"장바구니 단가 {seen['cart_unit']} · 상세 회원가 {seen['detail']}, 장바구니 합계 {seen['cart_total']} · 주문 금액 {seen['order_total']}",
        )
        self.assertEqual((seen["cart_unit"], seen["cart_total"]), ("3,910원", "7,820원"))

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_all_five_screens_follow_discount_setting(self):
        # Given: 테스트 안에서만 할인율을 골드 15%로 덮어쓴다 — 4,350 × 85 ÷ 100 = 3,697.5 → 3,690원, 배너 「골드 회원 15% 할인」
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            # When: 목록 → 상세 → 장바구니 → 주문
            report = follow_report(screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold"))
        # Then: 다섯 곳 모두 따른다(5/5)
        not_following = {name: value for name, (ok, value) in report.items() if not ok}
        following = len(report) - len(not_following)
        self.assertEqual(not_following, {}, f"설정 반영 화면 {following}/{len(report)}개, 따르지 않는 화면: {not_following}")

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_discount_read_once_no_hardcoding(self):
        # Given: 앱 코드(catalog/의 .py · templates/의 .html)
        # When: 설정 참조와 하드코딩 위치를 찾는다
        found = source_report()
        # Then: 설정 참조 1곳, 하드코딩 0곳
        self.assertEqual(len(found["setting_reads"]), 1, f"설정 참조 {len(found['setting_reads'])}곳: {found['setting_reads']}")
        self.assertEqual(found["literals"], [], f"하드코딩 {len(found['literals'])}곳: {found['literals']}")
