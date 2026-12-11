"""Simulated payments: no real provider is contacted and no full card number or CVC is ever stored."""
import re
import secrets

from flask import abort

from ..extensions import db
from ..models import Payment, SessionRequest

DECLINED_TEST_CARD = "4000000000000002"  # this number always fails, so the declined path can be demoed


def clean_number(number):
    return re.sub(r"[\s-]", "", number or "")


def luhn_valid(number):
    if not number.isdigit() or not 12 <= len(number) <= 19:
        return False
    total = 0
    for i, ch in enumerate(reversed(number)):
        n = int(ch)
        if i % 2:
            n = n * 2 - 9 if n > 4 else n * 2
        total += n
    return total % 10 == 0


def card_brand(number):
    if number.startswith("4"):
        return "Visa"
    if 51 <= int(number[:2]) <= 55 or 2221 <= int(number[:4]) <= 2720:
        return "Mastercard"
    if number[:2] in ("34", "37"):
        return "Amex"
    if number.startswith(("6011", "65")):
        return "Discover"
    return "Card"


def get_payable(request_id, user):
    req = db.get_or_404(SessionRequest, request_id)
    if req.requester_id != user.id:
        abort(403)
    if req.payment:
        raise ValueError("This session is already paid.")
    if req.status != "accepted" or not req.post.price:
        raise ValueError("Only accepted sessions with a price can be paid.")
    return req


def pay_by_card(req, number):
    number = clean_number(number)
    if number == DECLINED_TEST_CARD:
        raise ValueError("Your card was declined (simulated). Try another card.")
    return _record(req, method="card", card_brand=card_brand(number), card_last4=number[-4:])


def pay_by_paypal(req, email):
    return _record(req, method="paypal", paypal_email=email.strip().lower())


def _record(req, **details):
    payment = Payment(session_request=req, amount=req.post.price,
                      reference="SIM-" + secrets.token_hex(4).upper(), **details)
    db.session.add(payment)
    db.session.commit()
    return payment
