"""Tests for the Phase 1 requirements added after v1.0.0: FR-04/05/07/11/12/15/16/17/20 and NFR-06."""
from app.extensions import db
from app.models import Post, Report, SessionRequest, User
from app.services import sessions as session_service

from .conftest import login, make_post, make_user


def request_session(client, post, message="Can we meet?", when="Saturday 3pm"):
    return client.post(f"/sessions/request/{post.id}", data={"message": message, "proposed_time": when},
                       follow_redirects=True)


def test_profile_edit_and_public_page_hide_email(client):
    make_user("alice")
    login(client, "alice")
    resp = client.post("/account", data={"name": "Alice Smith", "city": "Hamburg", "bio": "I love languages.",
                                         "skills_offered": "German", "skills_wanted": "Piano"},
                       follow_redirects=True)
    assert b"Profile saved" in resp.data
    page = client.get("/members/alice").data
    assert b"Alice Smith" in page and b"Hamburg" in page and b"I love languages." in page and b"Piano" in page
    assert b"alice@example.com" not in page
    assert client.get("/members/nobody").status_code == 404


def test_listing_detail_shows_owner_profile_and_other_listings(client):
    alice = make_user("alice")
    alice.city = "Hamburg"
    post = make_post(alice, title="Spanish conversation")
    make_post(alice, title="German grammar")
    page = client.get(f"/listings/{post.id}").data
    assert b"Hamburg" in page and b"German grammar" in page and b"alice@example.com" not in page


def test_delete_account_removes_all_data(client):
    alice, bob = make_user("alice"), make_user("bob")
    post = make_post(alice)
    login(client, "bob")
    request_session(client, post)
    client.post("/logout")
    make_post(bob, title="Bob's offer")

    login(client, "bob")
    assert b"Password incorrect" in client.post("/account/delete", data={"password": "wrong"},
                                                follow_redirects=True).data
    resp = client.post("/account/delete", data={"password": "password123"}, follow_redirects=True)
    assert b"have been deleted" in resp.data
    assert User.query.filter_by(username="bob").first() is None
    assert Post.query.count() == 1 and SessionRequest.query.count() == 0
    assert b"Invalid email or password" in login(client, "bob").data


def test_close_and_reopen_listing(client):
    alice = make_user("alice")
    post = make_post(alice, title="Spanish conversation")
    login(client, "alice")
    client.post(f"/listings/{post.id}/close")
    assert db.session.get(Post, post.id).is_open is False
    assert b"Spanish conversation" not in client.get("/listings/").data
    client.post("/logout")

    make_user("bob")
    login(client, "bob")
    assert client.post(f"/listings/{post.id}/close").status_code == 403
    assert b"closed and no longer takes requests" in request_session(client, post).data
    client.post("/logout")

    login(client, "alice")
    client.post(f"/listings/{post.id}/reopen")
    assert b"Spanish conversation" in client.get("/listings/").data


def test_city_filter(client):
    alice = make_user("alice")
    make_post(alice, title="Hamburg yoga", location="Hamburg")
    make_post(alice, title="Berlin yoga", location="Berlin")
    page = client.get("/listings/?city=hamburg").data
    assert b"Hamburg yoga" in page and b"Berlin yoga" not in page


def test_cancel_pending_request(client):
    post = make_post(make_user("alice"))
    make_user("bob")
    make_user("carol")
    login(client, "bob")
    request_session(client, post)
    req = SessionRequest.query.one()
    assert req.proposed_time == "Saturday 3pm"
    client.post("/logout")

    login(client, "carol")
    assert client.post(f"/sessions/{req.id}/cancel").status_code == 403
    client.post("/logout")

    login(client, "bob")
    client.post(f"/sessions/{req.id}/cancel")
    assert db.session.get(SessionRequest, req.id).status == "cancelled"
    assert b"Only pending" in client.post(f"/sessions/{req.id}/cancel", follow_redirects=True).data


def test_email_revealed_only_after_acceptance_to_both_parties(client):
    alice, bob, carol = make_user("alice"), make_user("bob"), make_user("carol")
    post = make_post(alice)
    login(client, "bob")
    request_session(client, post)
    req = SessionRequest.query.one()
    assert b"alice@example.com" not in client.get("/dashboard").data
    assert session_service.contact_email(req, bob) is None

    req.status = "accepted"
    db.session.commit()
    assert b"alice@example.com" in client.get("/dashboard").data
    assert session_service.contact_email(req, bob) == "alice@example.com"
    assert session_service.contact_email(req, alice) == "bob@example.com"
    assert session_service.contact_email(req, carol) is None


def test_nav_shows_pending_request_count(client):
    alice = make_user("alice")
    post = make_post(alice)
    for name in ("bob", "carol"):
        make_user(name)
        login(client, name)
        request_session(client, post)
        client.post("/logout")
    login(client, "alice")
    assert b'<span class="badge"' in client.get("/").data
    assert session_service.pending_incoming_count(alice) == 2


def test_report_listing_once(client):
    alice = make_user("alice")
    post = make_post(alice)
    login(client, "alice")
    assert b"can&#39;t report your own" in client.post(f"/listings/{post.id}/report",
                                                       data={"reason": "Testing my own"}, follow_redirects=True).data
    client.post("/logout")

    make_user("bob")
    login(client, "bob")
    assert b"has been reported" in client.post(f"/listings/{post.id}/report", data={"reason": "Spam and ads"},
                                               follow_redirects=True).data
    assert b"already reported" in client.post(f"/listings/{post.id}/report", data={"reason": "Spam again"},
                                              follow_redirects=True).data
    report = Report.query.one()
    assert (report.post_id, report.reason) == (post.id, "Spam and ads")


def test_script_input_is_escaped(client):
    alice = make_user("alice")
    post = make_post(alice, title="<script>alert(1)</script> guitar")
    page = client.get(f"/listings/{post.id}").data
    assert b"<script>alert(1)</script>" not in page and b"&lt;script&gt;" in page
