"""문제 2 회원가 — 회귀 테스트(지킬 기능). 고치기 전후 모두 통과해야 한다.

정답은 업무 규칙(docs/rules-2.md P1~P4)으로 계산한 값이다. 데이터는 notes/keep-2.md 「정답 데이터셋」 그대로다.
화면에 보이는 글자(catalog/tests/pricing_flow.py의 screen_prices)로 확인한다.
장바구니 단가가 회원가와 같은지는 지금 틀린 알려진 버그라 재현 테스트(C1)가 맡는다 — 여기서는 장바구니 단가를 정답과 비교하지 않는다.
정답 데이터셋은 할인율 10%를 전제로 하므로, 운영팀이 설정을 바꿔도(제약 3) 이 테스트가 흔들리지 않게 테스트 안에서 10%로 고정한다.
"""

from django.test import TestCase, override_settings

from catalog.models import Order
from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier

RATES_10 = {"basic": 0, "gold": 10}


def won(text):
    """화면 금액 글자 「7,820원」 → 7820."""
    return int(text.replace(",", "").replace("원", ""))


@override_settings(MEMBER_DISCOUNT_RATES=RATES_10)
class PricingFeatureTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        bread = make_category("식빵 · 하드빵", "bread", display_order=1)
        make_product("호두 깜빠뉴", bread, price=4350, slug="walnut")  # 버릴 끝자리가 있다: 3,915 → 3,910
        make_product("버터 브레드", bread, price=5000, slug="butter")  # 버릴 끝자리가 없다: 4,500
        make_product("우유 식빵", bread, price=2995, slug="milk")  # 일반 등급 3개

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_sees_list_price_everywhere(self):
        # Given: 정답 데이터셋 한 줄 = 한 행 (상품, 등급, 수량, {화면: 정답})
        rows = [
            ("walnut", "basic", 2, {"list": "4,350원", "detail": "4,350원", "cart_unit": "4,350원",
                                    "order_unit": "4,350원", "banner": ""}),
            # 같은 상품을 골드로: 4,350 × 90 ÷ 100 = 3,915 → 3,910원 (장바구니 단가는 C1이 맡는다)
            ("walnut", "gold", 2, {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원"}),
            # 일반, 2,995원 3개: 단가 2,995원 · 줄 금액 2,995 × 3 = 8,985원 · 배너 없음
            ("milk", "basic", 3, {"list": "2,995원", "detail": "2,995원", "cart_unit": "2,995원", "cart_line": "8,985원",
                                  "order_unit": "2,995원", "order_total": "8,985원", "banner": ""}),
        ]
        for slug, tier, quantity, expected in rows:
            with self.subTest(slug=slug, tier=tier, quantity=quantity):
                # When: 등급 선택 → 목록 → 상세 → 장바구니 → 주문
                seen = screen_prices(self.client, slug, quantity=quantity, tier=tier)
                # Then: 화면에 보이는 금액 · 문구
                self.assertEqual({key: seen[key] for key in expected}, expected)

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floors_to_10won(self):
        # Given: 정답 데이터셋 — 4,350 × 90 ÷ 100 = 3,915 → 3,910원 / 5,000 × 90 ÷ 100 = 4,500 → 4,500원
        for slug, expected in [("walnut", "3,910원"), ("butter", "4,500원")]:
            with self.subTest(slug=slug):
                # When: 골드로 목록 · 상세 · 주문까지 따라 한다
                seen = screen_prices(self.client, slug, quantity=1, tier="gold")
                # Then: 목록 · 상세 · 주문 완료 단가가 모두 규칙값이다 (장바구니 단가는 C1)
                self.assertEqual(
                    {"list": seen["list"], "detail": seen["detail"], "order_unit": seen["order_unit"]},
                    {"list": expected, "detail": expected, "order_unit": expected},
                )

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_is_unit_times_quantity_and_total_is_sum(self):
        # Given: 정답 데이터셋 한 줄 = 한 행 (담을 상품과 수량, 주문 완료의 줄 금액, 주문 금액)
        rows = [
            ([("walnut", 2)], {"walnut": "7,820원"}, "7,820원"),  # 3,910 × 2 = 7,820
            ([("walnut", 2), ("butter", 1)], {"walnut": "7,820원", "butter": "4,500원"}, "12,320원"),  # 7,820 + 4,500
        ]
        for items, expected_lines, expected_total in rows:
            with self.subTest(items=items):
                set_tier(self.client, "gold")
                self.client.post("/cart/clear/")
                for slug, quantity in items:
                    self.client.post(f"/cart/add/{slug}/", {"quantity": quantity})
                orders_before = Order.objects.count()
                # When: 장바구니를 열고 주문한다
                cart = self.client.get("/cart/").content.decode("utf-8")
                order_page = self.client.post("/order/", follow=True).content.decode("utf-8")
                cart_after = self.client.get("/cart/").content.decode("utf-8")
                # Then: 장바구니 줄 금액 = 표시 단가 × 수량, 합계 = 줄 금액의 합 (P3 — 단가 자체는 C1)
                cart_rows = _rows(cart, "data-line")
                for row in cart_rows:
                    self.assertEqual(won(row["line_total"]), won(row["unit_price"]) * int(row["quantity"]),
                                     f"장바구니 {row['slug']}: 줄 금액 {row['line_total']} ≠ 단가 {row['unit_price']} × {row['quantity']}")
                self.assertEqual(won(_text(cart, "cart-total")), sum(won(row["line_total"]) for row in cart_rows))
                # Then: 주문 완료의 줄 금액 · 주문 금액이 규칙값이다
                order_lines = {row["slug"]: row["line_total"] for row in _rows(order_page, "data-line")}
                self.assertEqual(order_lines, expected_lines)
                self.assertEqual(_text(order_page, "order-total"), expected_total)
                # Then: 주문 1건이 저장되고 장바구니가 비워진다
                self.assertEqual(Order.objects.count(), orders_before + 1)
                self.assertIn('id="cart-empty"', cart_after)

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_shows_applied_rate(self):
        # Given: 할인율 10%인 골드 등급 → 「골드 회원 10% 할인」, 주문까지 한 번 따라 해 둔다
        expected = "골드 회원 10% 할인"
        seen = screen_prices(self.client, "walnut", quantity=1, tier="gold")
        self.client.post("/cart/add/walnut/", {"quantity": 1})
        order_page = self.client.post("/order/", follow=True).content.decode("utf-8")
        self.assertEqual(seen["banner"], expected, "상품 상세의 배너")
        self.assertEqual(_text(order_page, "member-banner"), expected, "주문 완료의 배너")
        for url in ["/", "/products/", "/products/walnut/", "/cart/", "/reservations/new/"]:
            with self.subTest(url=url):
                # When: 골드 등급으로 화면을 연다
                response = self.client.get(url)
                # Then: 화면이 열리고 배너 문구가 실제 할인율과 같다
                self.assertEqual(response.status_code, 200)
                self.assertEqual(_text(response.content.decode("utf-8"), "member-banner"), expected)
