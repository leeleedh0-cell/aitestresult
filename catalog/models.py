"""상품 카탈로그: 종류 · 재료 · 매장 · 상품 · 재고 · 리뷰."""

from decimal import ROUND_HALF_UP, Decimal

from django.db import models
from django.db.models import Count, IntegerField, OuterRef, Prefetch, Subquery, Sum

INGREDIENT_ORDER = "name"  # 주요 재료는 이름 가나다순(R3)


class Category(models.Model):
    """상품 종류(케이크, 식빵 ...). display_order 순서로 목록에 나온다."""

    name = models.CharField(max_length=50)
    slug = models.SlugField(unique=True)
    display_order = models.PositiveIntegerField()

    class Meta:
        ordering = ["display_order"]

    def __str__(self):
        return self.name


class Ingredient(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name


class Store(models.Model):
    """매장. is_open=False는 휴업 중인 매장(재고가 있어도 팔 수 없다)."""

    name = models.CharField(max_length=50, unique=True)
    is_open = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    price = models.PositiveIntegerField(help_text="정가(원)")
    is_active = models.BooleanField(default=True, help_text="False면 판매 중지")
    ingredients = models.ManyToManyField(Ingredient, related_name="products", blank=True)

    def __str__(self):
        return self.name

    @property
    def ingredient_names(self):
        """재료 이름을 가나다순으로 최대 3개, 나머지는 '외 N개'로 줄인다. (요구사항 R3)"""
        if "ingredients" in getattr(self, "_prefetched_objects_cache", {}):
            names = [i.name for i in self.ingredients.all()]  # 목록 뷰가 이름순으로 미리 읽어 둔 값
        else:
            names = [i.name for i in self.ingredients.order_by(INGREDIENT_ORDER)]
        if len(names) <= 3:
            return ", ".join(names)
        return f"{', '.join(names[:3])} 외 {len(names) - 3}개"

    @property
    def stock_total(self):
        """영업 중인 매장의 재고만 더한다. 휴업 매장 재고는 팔 수 없으므로 빼야 한다. (요구사항 R4)"""
        if hasattr(self, "open_stock_total"):  # 목록 뷰가 미리 집계해 둔 값
            return self.open_stock_total or 0
        total = open_stocks(self).aggregate(total=Sum("quantity"))["total"]
        return total or 0

    @property
    def rating_summary(self):
        """숨김 리뷰를 뺀 평균 별점을 소수 첫째 자리까지(둘째 자리에서 반올림) 보여 준다. (요구사항 R5)"""
        if hasattr(self, "visible_review_count"):  # 목록 뷰가 미리 집계해 둔 값
            agg = {"total": self.visible_review_total, "count": self.visible_review_count}
        else:
            agg = visible_reviews(self).aggregate(total=Sum("rating"), count=Count("id"))
        if not agg["count"]:
            return "리뷰 없음"
        average = (Decimal(agg["total"]) / Decimal(agg["count"])).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        return f"{average} ({agg['count']})"


class Stock(models.Model):
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name="stocks")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="stocks")
    quantity = models.PositiveIntegerField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["store", "product"], name="unique_stock_per_store")]


class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
    rating = models.PositiveSmallIntegerField(help_text="1~5")
    body = models.CharField(max_length=200, blank=True)
    is_hidden = models.BooleanField(default=False, help_text="True면 운영자가 숨긴 리뷰(평균에서 뺀다)")



def open_stocks(product):
    """영업 중인 매장의 재고 행(R4). product는 상품 하나 또는 목록 서브쿼리의 OuterRef("pk")."""
    return Stock.objects.filter(product=product, store__is_open=True)


def visible_reviews(product):
    """숨기지 않은 리뷰(R5). product는 상품 하나 또는 목록 서브쿼리의 OuterRef("pk")."""
    return Review.objects.filter(product=product, is_hidden=False)


def with_list_columns(products):
    """목록 칸(종류 · 재료 · 재고 · 별점)에 쓰는 관련 데이터를 상품 수와 상관없이 한 번에 미리 읽는다.

    종류는 조인, 재료는 이름순으로 한 번에, 재고 합과 보이는 리뷰 합 · 수는 상품마다 따로 집계하는
    서브쿼리로 붙인다(재고와 리뷰를 한 조인에서 함께 더하면 행이 곱해져 합이 틀린다). 어느 재고 · 리뷰를
    세는지는 open_stocks · visible_reviews 한 곳에서 정하고, Product의 속성들도 같은 함수를 쓴다.
    요청마다 새로 읽으므로 바뀐 재고 · 리뷰가 다음 요청에 바로 보인다(R7).
    """
    ref = OuterRef("pk")
    reviews = visible_reviews(ref).values("product")
    return (
        products.select_related("category")
        .prefetch_related(Prefetch("ingredients", queryset=Ingredient.objects.order_by(INGREDIENT_ORDER)))
        .annotate(
            open_stock_total=Subquery(
                open_stocks(ref).values("product").annotate(total=Sum("quantity")).values("total"),
                output_field=IntegerField(),
            ),
            visible_review_total=Subquery(reviews.annotate(total=Sum("rating")).values("total"), output_field=IntegerField()),
            visible_review_count=Subquery(reviews.annotate(count=Count("id")).values("count"), output_field=IntegerField()),
        )
    )


class Order(models.Model):
    """주문. 회원 등급과 주문 금액(원)을 저장한다."""

    tier = models.CharField(max_length=10, help_text="주문할 때의 회원 등급(basic/gold)")
    total = models.PositiveIntegerField(help_text="주문 금액(원)")
    created_at = models.DateTimeField(auto_now_add=True)


class OrderLine(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_lines")
    quantity = models.PositiveIntegerField()
    unit_price = models.PositiveIntegerField(help_text="주문할 때 적용한 단가(원)")
    line_total = models.PositiveIntegerField()
