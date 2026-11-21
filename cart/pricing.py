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


class LinePrice(Price):
    """Concrete component: the plain price, unit price times quantity."""

    # I kept the unit price and quantity on the object because the rules
    # that wrap this later (like the bundle deal) need to read them.
    def __init__(self, unit_price: Decimal, quantity: int):
        self.unit_price = unit_price
        self.quantity = quantity

    def amount(self) -> Decimal:
        return self.unit_price * self.quantity
