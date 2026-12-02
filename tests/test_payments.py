from decimal import Decimal

import pytest

from checkout.payments import (
    DECLINED_TEST_CARD,
    CardPayment,
    GiftCardPayment,
    PaymentMethod,
    PaymentResult,
)

GOOD_CARD = "4242424242424242"
AMOUNT = Decimal("12.50")


# --- card ---
def test_a_good_card_is_approved():
    result = CardPayment(GOOD_CARD).pay(AMOUNT)

    assert result.approved
    assert result.reference.startswith("PAY-")


def test_the_declined_test_card_is_declined():
    result = CardPayment(DECLINED_TEST_CARD).pay(AMOUNT)

    assert not result.approved
    assert result.message == "Payment declined"
    assert result.reference == ""


def test_the_declined_test_card_is_declined_when_typed_with_spaces():
    result = CardPayment("4000 0000 0000 0002").pay(AMOUNT)

    assert result.message == "Payment declined"


def test_a_card_typed_with_spaces_or_dashes_is_approved():
    assert CardPayment("4242 4242 4242 4242").pay(AMOUNT).approved
    assert CardPayment("4242-4242-4242-4242").pay(AMOUNT).approved


@pytest.mark.parametrize(
    "bad_number",
    [
        "4242424242424241",  # fails the Luhn check
        "424242",  # too short
        "4242 4242 abcd 4242",  # letters
        "",
    ],
)
def test_a_card_number_that_is_not_valid_is_declined(bad_number):
    result = CardPayment(bad_number).pay(AMOUNT)

    assert not result.approved
    assert result.message == "Card number is not valid."


def test_the_card_label_shows_only_the_last_4_digits():
    card = CardPayment(GOOD_CARD)

    assert card.label == "Card ending in 4242"
    assert GOOD_CARD not in card.pay(AMOUNT).message


# --- gift card ---
BALANCES = {"KC-TEST-20": Decimal("20.00")}


def test_a_gift_card_with_enough_left_is_approved():
    result = GiftCardPayment("KC-TEST-20", balances=BALANCES).pay(AMOUNT)

    assert result.approved
    assert result.reference.startswith("PAY-")


def test_a_gift_card_can_pay_its_exact_balance():
    result = GiftCardPayment("KC-TEST-20", balances=BALANCES).pay(Decimal("20.00"))

    assert result.approved


def test_a_gift_card_without_enough_left_is_declined():
    result = GiftCardPayment("KC-TEST-20", balances=BALANCES).pay(Decimal("20.01"))

    assert not result.approved
    assert result.message.startswith("Payment declined")


def test_an_unknown_gift_card_is_declined():
    result = GiftCardPayment("KC-NOPE", balances=BALANCES).pay(AMOUNT)

    assert not result.approved
    assert result.message == "Gift card not recognized."


def test_a_gift_card_code_is_read_without_case_or_extra_spaces():
    gift_card = GiftCardPayment("  kc-test-20 ", balances=BALANCES)

    assert gift_card.pay(AMOUNT).approved
    assert gift_card.label == "Gift card KC-TEST-20"


def test_the_store_gift_cards_work_without_passing_balances():
    assert GiftCardPayment("KC-GIFT-50").pay(AMOUNT).approved


# --- the Strategy pattern ---
@pytest.mark.parametrize(
    "method",
    [CardPayment(GOOD_CARD), GiftCardPayment("KC-TEST-20", balances=BALANCES)],
)
def test_every_method_is_a_payment_method_and_returns_a_result(method):
    # The checkout only knows about PaymentMethod, so any strategy must
    # plug in the same way.
    assert isinstance(method, PaymentMethod)
    assert isinstance(method.pay(AMOUNT), PaymentResult)


@pytest.mark.parametrize("amount", [Decimal("0"), Decimal("-1.00")])
@pytest.mark.parametrize(
    "method",
    [CardPayment(GOOD_CARD), GiftCardPayment("KC-TEST-20", balances=BALANCES)],
)
def test_paying_nothing_or_less_is_refused(method, amount):
    with pytest.raises(ValueError):
        method.pay(amount)


def test_payment_method_cannot_be_used_on_its_own():
    with pytest.raises(TypeError):
        PaymentMethod()


def test_each_approved_payment_gets_its_own_reference():
    card = CardPayment(GOOD_CARD)

    assert card.pay(AMOUNT).reference != card.pay(AMOUNT).reference
