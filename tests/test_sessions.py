from app.models import SessionRequest

from .conftest import login, make_post, make_user


def test_request_accept_flow(client):
    alice = make_user("alice")
    post = make_post(alice)
    make_user("bob")

    login(client, "bob")
    resp = client.post(f"/sessions/request/{post.id}", data={"message": "Hi, can we meet on Tuesday?", "proposed_time": "Tuesday 6pm"},
                       follow_redirects=True)
    assert b"Session request sent" in resp.data
    req = SessionRequest.query.one()
    assert req.status == "pending"
    assert b"Hi, can we meet on Tuesday?" in client.get("/dashboard").data  # outgoing list
    client.post("/logout")

    login(client, "alice")
    assert b"bob" in client.get("/dashboard").data  # incoming list
    assert b"accepted" in client.post(f"/sessions/{req.id}/accept", follow_redirects=True).data
    assert SessionRequest.query.one().status == "accepted"
    assert b"already been answered" in client.post(f"/sessions/{req.id}/decline", follow_redirects=True).data
    assert SessionRequest.query.one().status == "accepted"


def test_decline(client):
    post = make_post(make_user("alice"))
    make_user("bob")
    login(client, "bob")
    client.post(f"/sessions/request/{post.id}", data={"message": "Hello there!", "proposed_time": "Friday"})
    client.post("/logout")
    login(client, "alice")
    client.post(f"/sessions/{SessionRequest.query.one().id}/decline")
    assert SessionRequest.query.one().status == "declined"


def test_cannot_request_own_post_or_duplicate(client):
    alice = make_user("alice")
    own = make_post(alice)
    login(client, "alice")
    assert b"your own post" in client.post(f"/sessions/request/{own.id}", data={"message": "Hello me", "proposed_time": "Friday"},
                                           follow_redirects=True).data
    client.post("/logout")

    make_user("bob")
    login(client, "bob")
    client.post(f"/sessions/request/{own.id}", data={"message": "First request", "proposed_time": "Friday"})
    assert b"already have a pending" in client.post(f"/sessions/request/{own.id}", data={"message": "Again!", "proposed_time": "Friday"},
                                                    follow_redirects=True).data
    assert SessionRequest.query.count() == 1


def test_only_post_owner_can_respond(client):
    post = make_post(make_user("alice"))
    make_user("bob")
    make_user("carol")
    login(client, "bob")
    client.post(f"/sessions/request/{post.id}", data={"message": "Hello there!", "proposed_time": "Friday"})
    client.post("/logout")
    login(client, "carol")
    req = SessionRequest.query.one()
    assert client.post(f"/sessions/{req.id}/accept").status_code == 403
    assert SessionRequest.query.one().status == "pending"


def test_empty_message_rejected(client):
    post = make_post(make_user("alice"))
    make_user("bob")
    login(client, "bob")
    assert client.post(f"/sessions/request/{post.id}", data={"message": "", "proposed_time": "Friday"}).status_code == 400
    assert SessionRequest.query.count() == 0
