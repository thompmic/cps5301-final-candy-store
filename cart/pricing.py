"""Prices for one cart line, built with the Decorator pattern.

A line's price can change through rules that stack (today the bundle deal,
later maybe a sale or a coupon). Each rule wraps another Price instead of
adding another if to one big function.
"""

from abc import ABC, abstractmethod
from decimal import Decimal


class Price(ABC):
    """Component: anything that can tell you how much a cart line costs."""

    # I made this abstract so every price, plain or wrapped by a rule,
    # answers the same question: amount().
    @abstractmethod
    def amount(self) -> Decimal: ...

    # Michael S suggested these in his review of !8: PriceRule reads
    # unit_price and quantity from whatever it wraps, so I made them part of
    # the contract. Now a Price that forgets them fails right away instead of
    # crashing later inside a rule.
    @property
    @abstractmethod
    def unit_price(self) -> Decimal: ...

    @property
    @abstractmethod
    def quantity(self) -> int: ...


class LinePrice(Price):
    """Concrete component: the plain price, unit price times quantity."""

    # I kept the unit price and quantity on the object because the rules
    # that wrap this later (like the bundle deal) need to read them. They are
    # properties now so they count as implementing the abstract ones on Price.
    def __init__(self, unit_price: Decimal, quantity: int):
        self._unit_price = unit_price
        self._quantity = quantity

    @property
    def unit_price(self) -> Decimal:
        return self._unit_price

    @property
    def quantity(self) -> int:
        return self._quantity

    def amount(self) -> Decimal:
        return self.unit_price * self.quantity


class PriceRule(Price):
    """Decorator base: wraps another Price and changes its amount."""

    # I made every rule hold the Price it wraps, so rules can stack:
    # a coupon could wrap a bundle deal that wraps the plain line price.
    def __init__(self, wrapped: Price):
        self.wrapped = wrapped

    # I pass these through so a rule can read the line's unit price and
    # quantity no matter how many other rules sit underneath it.
    @property
    def unit_price(self) -> Decimal:
        return self.wrapped.unit_price

    @property
    def quantity(self) -> int:
        return self.wrapped.quantity

    # I made the base rule change nothing; each concrete rule overrides this.
    def amount(self) -> Decimal:
        return self.wrapped.amount()


class BundleDeal(PriceRule):
    """Concrete decorator: every third unit of the candy is free."""

    # I take one unit price off for every full group of 3, so 3 units
    # cost the price of 2, and 6 units cost the price of 4.
    def amount(self) -> Decimal:
        free_units = self.quantity // 3
        return self.wrapped.amount() - self.unit_price * free_units


def line_total(candy, quantity: int) -> Decimal:
    """What one cart line costs, after every rule that applies to it."""
    # I start from the plain price and only wrap it in the bundle deal when
    # the candy is bundle-eligible. A new rule later is one more wrap here.
    price: Price = LinePrice(candy.price, quantity)
    if candy.bundle_eligible:
        price = BundleDeal(price)
    return price.amount()
