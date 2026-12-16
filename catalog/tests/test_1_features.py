"""문제 1 상품 목록 — 회귀 테스트(지킬 기능). 고치기 전후 모두 통과해야 한다.

정답은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 데이터는 notes/keep-1.md 「정답 데이터셋」 그대로다.
화면에 보이는 글자(catalog/tests/pages.py의 read_rows)로 확인한다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

LIST_URL = "/products/"
RATING_HEAD = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


class ProductListFeatureTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.cake = make_category("케이크", "cake", display_order=1)
        cls.bread = make_category("식빵", "bread", display_order=2)
        cls.main = make_store("본점")
        cls.gangnam = make_store("강남점")
        cls.suwon = make_store("수원점", is_open=False)

        # 등록 순서를 종류 순서 · 이름순과 다르게 넣는다(R2).
        cls.milk = make_product(
            "우유 식빵", cls.bread, slug="p-milk-bread", stocks=[(cls.main, 0)]  # 영업 매장 재고 0개 → 품절, 리뷰 0개
        )
        cls.walnut = make_product(
            "호두 롤", cls.cake, slug="p-walnut-roll",
            ingredients=["설탕", "버터", "밀가루"],  # 재료 3개(경계) → 모두 표시
            stocks=[(cls.main, 1)],  # 영업 매장 재고 1개(경계) → 1개
            reviews=[5],  # 리뷰 1개 → 5.0 (1)
        )
        cls.baguette = make_product(
            "바게트", cls.bread, slug="p-baguette",
            stocks=[(cls.suwon, 5)],  # 휴업 매장에만 재고 → 품절
            reviews=[(2, True)],  # 숨김 리뷰만 → 리뷰 없음
        )
        cls.tea = make_product(
            "녹차 롤", cls.cake, slug="p-tea-roll",
            ingredients=["호두", "버터", "밀가루", "달걀"],  # 이름순과 다르게 넣은 재료 4개 → 3개 + 외 1개
            stocks=[(cls.main, 3), (cls.gangnam, 4), (cls.suwon, 10)],  # 영업 3 + 4, 휴업 10 → 7개
            reviews=[4, 4, 5, 4, (1, True)],  # 보이는 4 · 4 · 5 · 4 + 숨김 1 → 4.25 → 4.3 (4). 리뷰 5개
        )
        cls.stopped = make_product("판매 중지 케이크", cls.cake, slug="p-stopped", is_active=False, stocks=[(cls.main, 9)])

    def rows(self, url=LIST_URL):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, f"{url} 응답 코드 {response.status_code}")
        return read_rows(response.content)

    def detail_rating(self, product):
        html = self.client.get(f"/products/{product.slug}/").content.decode("utf-8")
        found = RATING_HEAD.search(html)
        self.assertIsNotNone(found, f"상품 상세 {product.slug}에서 리뷰 제목 옆 별점을 찾지 못했다")
        return " ".join(found.group(1).split())

    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products_listed(self):
        rows = self.rows()
        self.assertNotIn("판매 중지 케이크", names(rows), "판매 중지 상품이 목록에 보인다")
        self.assertEqual(len(rows), 4, f"판매 중 4개 + 판매 중지 1개 → 4줄이어야 하는데 {len(rows)}줄")
        self.assertNotIn("판매 중지 케이크", names(self.rows("/products/?category=cake")), "종류 선택 목록에 판매 중지 상품이 보인다")

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_sorted_by_category_order_then_name(self):
        self.assertEqual(names(self.rows()), ["녹차 롤", "호두 롤", "바게트", "우유 식빵"])
        self.assertEqual(names(self.rows("/products/?category=cake")), ["녹차 롤", "호두 롤"])

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_column_shows_category_name(self):
        rows = by_name(self.rows())
        self.assertEqual(rows["녹차 롤"]["category"], "케이크")
        self.assertEqual(rows["우유 식빵"]["category"], "식빵")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_three_ingredients_shown_in_full(self):
        self.assertEqual(by_name(self.rows())["호두 롤"]["ingredients"], "밀가루, 버터, 설탕", "재료 3개는 「외」 없이 모두 보여야 한다")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_four_ingredients_sorted_and_shortened(self):
        self.assertEqual(
            by_name(self.rows())["녹차 롤"]["ingredients"], "달걀, 밀가루, 버터 외 1개",
            "호두 · 버터 · 밀가루 · 달걀 순서로 넣은 재료 4개 → 가나다순 3개 + 「외 1개」",
        )

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_stock_counts_open_stores_only(self):
        rows = by_name(self.rows())
        self.assertEqual(rows["녹차 롤"]["stock"], "7개", "영업 3개 + 4개 + 휴업 10개(리뷰 5개) → 「7개」")
        self.assertEqual(rows["바게트"]["stock"], "품절", "휴업 매장에만 재고 5개 → 「품절」")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_soldout_boundary(self):
        rows = by_name(self.rows())
        self.assertEqual(rows["우유 식빵"]["stock"], "품절", "영업 매장 재고 0개 → 「품절」")
        self.assertEqual(rows["호두 롤"]["stock"], "1개", "영업 매장 재고 1개 → 「1개」")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating_excludes_hidden_and_rounds_half_up(self):
        self.assertEqual(by_name(self.rows())["녹차 롤"]["rating"], "4.3 (4)", "보이는 4 · 4 · 5 · 4 + 숨김 1 → 평균 4.25 → 「4.3 (4)」")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_no_review_boundary(self):
        rows = by_name(self.rows())
        self.assertEqual(rows["우유 식빵"]["rating"], "리뷰 없음", "리뷰 0개 → 「리뷰 없음」")
        self.assertEqual(rows["호두 롤"]["rating"], "5.0 (1)", "리뷰 1개(5점) → 「5.0 (1)」")
        self.assertEqual(rows["바게트"]["rating"], "리뷰 없음", "숨김 리뷰만 1개 → 「리뷰 없음」")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_detail_rating_matches_list(self):
        self.assertEqual(self.detail_rating(self.tea), "4.3 (4)", "상품 상세 리뷰 제목 옆 별점 → 「4.3 (4)」")
        self.assertEqual(self.detail_rating(self.milk), "리뷰 없음", "상품 상세(리뷰 0개) → 「리뷰 없음」")

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        row = by_name(self.rows())["녹차 롤"]
        self.assertEqual(row["href"], "/products/p-tea-roll/")
        response = self.client.get(row["href"])
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "녹차 롤")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_changes_show_on_next_request(self):
        before = by_name(self.rows())["녹차 롤"]
        self.assertEqual((before["stock"], before["rating"]), ("7개", "4.3 (4)"))
        Stock.objects.filter(product=self.tea, store=self.main).update(quantity=8)
        Review.objects.create(product=self.tea, rating=5)
        after = by_name(self.rows())["녹차 롤"]
        self.assertEqual(after["stock"], "12개", "본점 재고 3 → 8 뒤 다시 열기 → 「12개」(8 + 4)")
        self.assertEqual(after["rating"], "4.4 (5)", "보이는 5점 리뷰를 더한 뒤 다시 열기 → 「4.4 (5)」(22 ÷ 5)")
