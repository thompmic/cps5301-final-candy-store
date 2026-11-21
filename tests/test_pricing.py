from decimal import Decimal

import pytest

from cart.pricing import LinePrice, Price


def test_a_line_price_is_unit_price_times_quantity():
    price = LinePrice(Decimal("2.25"), 3)

    assert price.amount() == Decimal("6.75")


def test_a_line_price_is_a_price():
    assert isinstance(LinePrice(Decimal("1.00"), 1), Price)


def test_price_is_abstract_and_cannot_be_used_on_its_own():
    with pytest.raises(TypeError):
        Price()
