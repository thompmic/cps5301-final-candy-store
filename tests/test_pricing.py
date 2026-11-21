from decimal import Decimal

import pytest

from cart.pricing import BundleDeal, LinePrice, Price, PriceRule


def test_a_line_price_is_unit_price_times_quantity():
    price = LinePrice(Decimal("2.25"), 3)

    assert price.amount() == Decimal("6.75")


def test_a_line_price_is_a_price():
    assert isinstance(LinePrice(Decimal("1.00"), 1), Price)


def test_price_is_abstract_and_cannot_be_used_on_its_own():
    with pytest.raises(TypeError):
        Price()


def test_a_plain_price_rule_does_not_change_the_amount():
    price = PriceRule(LinePrice(Decimal("2.25"), 3))

    assert price.amount() == Decimal("6.75")


def test_the_bundle_deal_makes_the_third_unit_free():
    price = BundleDeal(LinePrice(Decimal("2.25"), 3))

    assert price.amount() == Decimal("4.50")


def test_the_bundle_deal_does_nothing_below_three_units():
    price = BundleDeal(LinePrice(Decimal("2.25"), 2))

    assert price.amount() == Decimal("4.50")


def test_the_bundle_deal_frees_one_unit_per_three():
    price = BundleDeal(LinePrice(Decimal("2.25"), 6))

    assert price.amount() == Decimal("9.00")


def test_a_bundle_deal_is_a_price_and_reads_the_wrapped_line():
    price = BundleDeal(LinePrice(Decimal("2.25"), 4))

    assert isinstance(price, Price)
    assert price.unit_price == Decimal("2.25")
    assert price.quantity == 4
