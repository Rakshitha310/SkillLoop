from decimal import Decimal

from app.extensions import db
from app.models import Payment, SessionRequest
from app.services.payments import card_brand, luhn_valid

from .conftest import login, make_post, make_user

CARD = {"method": "card", "card_name": "Bob Smith", "card_number": "4242 4242 4242 4242", "expiry": "12/99",
        "cvc": "123"}


def accepted_request(client, price="25.00", status="accepted"):
    """alice offers a paid session, bob requests it, alice's answer is `status`; bob ends up logged in."""
    post = make_post(make_user("alice"), price=Decimal(price) if price else None)
    bob = make_user("bob")
    req = SessionRequest(post=post, requester=bob, message="Hello!", status=status)
    db.session.add(req)
    db.session.commit()
    login(client, "bob")
    return req


def test_luhn_and_brand():
    assert luhn_valid("4242424242424242") and not luhn_valid("4242424242424241") and not luhn_valid("abc")
    assert card_brand("4242424242424242") == "Visa"
    assert card_brand("5555555555554444") == "Mastercard"
    assert card_brand("378282246310005") == "Amex"


def test_card_payment_stores_only_last_four(client):
    req = accepted_request(client)
    resp = client.post(f"/payments/{req.id}", data=CARD, follow_redirects=True)
    assert b"Payment of $25.00 confirmed with Visa ending 4242" in resp.data
    payment = Payment.query.one()
    assert (payment.method, payment.card_last4, payment.amount) == ("card", "4242", Decimal("25.00"))
    assert payment.reference.startswith("SIM-")
    assert b"4242424242424242" not in resp.data and b"paid $25.00" in resp.data


def test_paypal_payment(client):
    req = accepted_request(client)
    client.post(f"/payments/{req.id}", data={"method": "paypal", "paypal_email": "Bob@Example.com"})
    assert Payment.query.one().summary == "PayPal (bob@example.com)"


def test_declined_and_invalid_cards_are_not_recorded(client):
    req = accepted_request(client)
    resp = client.post(f"/payments/{req.id}", data={**CARD, "card_number": "4000 0000 0000 0002"})
    assert b"declined" in resp.data
    resp = client.post(f"/payments/{req.id}", data={**CARD, "card_number": "1234", "expiry": "01/20", "cvc": "x"})
    assert b"valid card number" in resp.data and b"expired" in resp.data and b"CVC" in resp.data
    resp = client.post(f"/payments/{req.id}", data={"method": "paypal", "paypal_email": "not-an-email"})
    assert b"PayPal account" in resp.data
    assert Payment.query.count() == 0


def test_cannot_pay_twice_or_before_acceptance(client):
    req = accepted_request(client)
    client.post(f"/payments/{req.id}", data=CARD)
    assert b"already paid" in client.post(f"/payments/{req.id}", data=CARD, follow_redirects=True).data
    assert Payment.query.count() == 1


def test_pending_session_cannot_be_paid(client):
    req = accepted_request(client, status="pending")
    assert b"Only accepted sessions" in client.get(f"/payments/{req.id}", follow_redirects=True).data


def test_only_requester_can_pay(client):
    req = accepted_request(client)
    client.post("/logout")
    make_user("carol")
    login(client, "carol")
    assert client.get(f"/payments/{req.id}").status_code == 403


def test_price_is_dropped_on_request_posts(client):
    alice = make_user("alice")
    assert make_post(alice, kind="request", price=Decimal("10")).price is None
    assert make_post(alice, kind="offer", price=Decimal("0")).price is None
    assert make_post(alice, kind="offer", price=Decimal("15.50")).price == Decimal("15.50")
