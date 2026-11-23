from decimal import Decimal

import pytest

from cart.pricing import BundleDeal, LinePrice, Price, PriceRule, line_total
from store.models import Candy


def test_a_line_price_is_unit_price_times_quantity():
    price = LinePrice(Decimal("2.25"), 3)

    assert price.amount() == Decimal("6.75")


def test_a_line_price_is_a_price():
    assert isinstance(LinePrice(Decimal("1.00"), 1), Price)


def test_price_is_abstract_and_cannot_be_used_on_its_own():
    with pytest.raises(TypeError):
        Price()


def test_a_price_must_say_its_unit_price_and_quantity():
    # I check that a Price with only amount() can't be made, because the
    # rules that wrap it need unit_price and quantity too.
    class AmountOnly(Price):
        def amount(self):
            return Decimal("1.00")

    with pytest.raises(TypeError):
        AmountOnly()


def test_a_line_price_reports_its_unit_price_and_quantity():
    price = LinePrice(Decimal("2.25"), 3)

    assert price.unit_price == Decimal("2.25")
    assert price.quantity == 3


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


# These candies are never saved, so these tests don't need the database.
GUMMY_BEARS = Candy(name="Gummy Bears", price=Decimal("2.25"), bundle_eligible=True)
FUDGE = Candy(name="Fudge", price=Decimal("2.25"), bundle_eligible=False)


@pytest.mark.parametrize(
    ("quantity", "expected"),
    [(1, "2.25"), (2, "4.50"), (3, "4.50"), (4, "6.75"), (6, "9.00")],
)
def test_line_total_for_a_bundle_eligible_candy(quantity, expected):
    assert line_total(GUMMY_BEARS, quantity) == Decimal(expected)


@pytest.mark.parametrize(
    ("quantity", "expected"),
    [(1, "2.25"), (2, "4.50"), (3, "6.75"), (4, "9.00"), (6, "13.50")],
)
def test_line_total_for_a_candy_without_the_bundle_deal(quantity, expected):
    assert line_total(FUDGE, quantity) == Decimal(expected)
