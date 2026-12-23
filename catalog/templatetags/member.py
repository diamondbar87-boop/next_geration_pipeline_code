"""상품 목록 표의 회원가 칸에 쓰는 템플릿 필터.

    {% load member %}
    {{ product.price|member_price:member_tier|won }}
"""

from django import template
from django.conf import settings

register = template.Library()


def discount_rate(tier):
    """회원 등급의 할인율(%). 할인율은 설정 MEMBER_DISCOUNT_RATES에서만 읽는다."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


@register.filter
def member_price(price, tier):
    """정가와 회원 등급으로 화면에 보일 회원가(원)를 계산한다. 목록 · 상세 · 장바구니 · 주문이 모두 이 값을 쓴다."""
    rate = discount_rate(tier)
    if not rate:  # 할인이 없으면 정가 그대로(P1) — 10원 미만 버림도 하지 않는다
        return price
    discounted = price * (100 - rate) // 100
    return discounted - discounted % 10  # 10원 미만 버림
