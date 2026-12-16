"""회원가 계산의 단 한 자리 — 할인율 설정을 읽고 회원가를 계산한다. 목록 · 상세 · 장바구니 · 주문 · 헤더 배너가 모두 여기를 쓴다.

    {% load member %}
    {{ product.price|member_price:member_tier|won }}
    골드 회원 {{ member_tier|discount_rate }}% 할인
"""

from django import template
from django.conf import settings

register = template.Library()


@register.filter
def discount_rate(tier):
    """회원 등급의 할인율(%). 할인율 설정을 읽는 곳은 여기 하나다."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


@register.filter
def member_price(price, tier):
    """정가와 회원 등급으로 회원가(원)를 계산한다 — 할인율만큼 깎고 10원 미만을 버린다. 할인이 없으면 정가."""
    rate = discount_rate(tier)
    if not rate:
        return price
    discounted = price * (100 - rate) // 100
    return discounted - discounted % 10  # 10원 미만 버림
