"""Paying for an order, built with the Strategy pattern (US-07 T2).

The checkout doesn't care how the customer pays. It asks a PaymentMethod to
pay an amount and gets back a PaymentResult. Card and gift card are two
strategies; a new way to pay later is one more class, not another if in the
checkout view.

Everything here is simulated: no real money moves and nothing is sent to a
bank (US-07 criterion 2).
"""

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal

# The test card that is always declined (US-07 criterion 5).
DECLINED_TEST_CARD = "4000000000000002"

# The gift cards the simulated store knows about, and what is left on each.
# I kept them here instead of in the database because nothing is really
# charged, so the balance never goes down.
GIFT_CARD_BALANCES = {
    "KC-GIFT-50": Decimal("50.00"),
    "KC-GIFT-10": Decimal("10.00"),
}


@dataclass(frozen=True)
class PaymentResult:
    """What happened when a PaymentMethod tried to pay."""

    approved: bool
    message: str
    # A made-up transaction id, only set when the payment was approved.
    reference: str = ""


def _approved(message):
    return PaymentResult(
        approved=True,
        message=message,
        reference="PAY-" + uuid.uuid4().hex[:8].upper(),
    )


def _declined(message):
    return PaymentResult(approved=False, message=message)


class PaymentMethod(ABC):
    """Strategy: anything that can pay for an order."""

    def pay(self, amount: Decimal) -> PaymentResult:
        """Try to pay this amount and say whether it went through."""
        # I check the amount here once, so every strategy gets the same rule
        # and the subclasses only decide approve or decline.
        if amount <= 0:
            raise ValueError("The amount to pay must be more than 0.")
        return self._pay(amount)

    @abstractmethod
    def _pay(self, amount: Decimal) -> PaymentResult: ...

    @property
    @abstractmethod
    def label(self) -> str:
        """A safe name for the confirmation page, e.g. 'Card ending in 4242'."""


class CardPayment(PaymentMethod):
    """Concrete strategy: pay with a credit or debit card."""

    def __init__(self, number: str):
        # I drop spaces and dashes so "4242 4242 4242 4242" works as typed.
        self.number = number.replace(" ", "").replace("-", "")

    @property
    def label(self) -> str:
        # I only ever show the last 4 digits, never the whole number.
        return f"Card ending in {self.number[-4:]}"

    def _pay(self, amount: Decimal) -> PaymentResult:
        if not _looks_like_a_card(self.number):
            return _declined("Card number is not valid.")
        if self.number == DECLINED_TEST_CARD:
            return _declined("Payment declined")
        return _approved(f"Paid ${amount} with {self.label.lower()}.")


class GiftCardPayment(PaymentMethod):
    """Concrete strategy: pay with a store gift card."""

    def __init__(self, code: str, balances=None):
        # I accept lowercase and extra spaces, since people type codes by hand.
        self.code = code.strip().upper()
        # Tests can pass their own balances; the store uses GIFT_CARD_BALANCES.
        self.balances = GIFT_CARD_BALANCES if balances is None else balances

    @property
    def label(self) -> str:
        return f"Gift card {self.code}"

    def _pay(self, amount: Decimal) -> PaymentResult:
        if self.code not in self.balances:
            return _declined("Gift card not recognized.")
        if self.balances[self.code] < amount:
            return _declined("Payment declined: not enough left on the gift card.")
        return _approved(f"Paid ${amount} with gift card {self.code}.")


def _looks_like_a_card(number: str) -> bool:
    """13 to 19 digits that pass the Luhn check, like a real card number."""
    if not number.isdigit() or not 13 <= len(number) <= 19:
        return False
    # Luhn: double every second digit from the right; the sum must end in 0.
    total = 0
    for i, digit in enumerate(reversed(number)):
        n = int(digit)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0
