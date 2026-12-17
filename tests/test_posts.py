from app.extensions import db
from app.models import Post

from .conftest import login, make_post, make_user

FORM = dict(kind="request", title="Learn the ukulele", description="I have a ukulele and no idea how to play it.",
            category="Music", level="beginner", mode="in-person", location="Bloomington", availability="Weekends")


def test_create_view_edit_delete_own_post(client):
    make_user("alice")
    login(client, "alice")
    resp = client.post("/listings/new", data=FORM, follow_redirects=True)
    assert b"Listing published" in resp.data and b"Learn the ukulele" in resp.data
    post = Post.query.one()

    resp = client.post(f"/listings/{post.id}/edit", data={**FORM, "title": "Ukulele chords"}, follow_redirects=True)
    assert b"Listing updated" in resp.data
    assert db.session.get(Post, post.id).title == "Ukulele chords"

    assert b"Listing deleted" in client.post(f"/listings/{post.id}/delete", follow_redirects=True).data
    assert Post.query.count() == 0


def test_invalid_post_is_rejected(client):
    make_user("alice")
    login(client, "alice")
    resp = client.post("/listings/new", data={**FORM, "title": "", "category": "Wizardry"})
    assert resp.status_code == 200 and Post.query.count() == 0


def test_only_owner_can_edit_or_delete(client):
    post = make_post(make_user("alice"))
    make_user("bob")
    login(client, "bob")
    assert client.get(f"/listings/{post.id}/edit").status_code == 403
    assert client.post(f"/listings/{post.id}/edit", data=FORM).status_code == 403
    assert client.post(f"/listings/{post.id}/delete").status_code == 403
    assert db.session.get(Post, post.id) is not None


def test_create_requires_login(client):
    assert client.get("/listings/new").status_code == 302


def test_missing_post_shows_friendly_404(client):
    resp = client.get("/listings/999")
    assert resp.status_code == 404 and b"Page not found" in resp.data


def test_browse_search_filters_and_pagination(client, app):
    alice = make_user("alice")
    make_post(alice, title="Spanish conversation", category="Languages", mode="online")
    make_post(alice, title="Guitar chords", category="Music", kind="request", mode="in-person")
    make_post(alice, title="Piano basics", category="Music", mode="both")

    assert b"Guitar chords" in client.get("/listings/?q=guitar").data
    assert b"Spanish" not in client.get("/listings/?q=guitar").data
    music = client.get("/listings/?category=Music").data
    assert b"Guitar chords" in music and b"Spanish" not in music
    assert b"Spanish" not in client.get("/listings/?kind=request").data
    online = client.get("/listings/?mode=online").data  # "both" counts as online too
    assert b"Spanish" in online and b"Piano basics" in online and b"Guitar chords" not in online

    app.config["POSTS_PER_PAGE"] = 2
    assert b"Page 1 of 2" in client.get("/listings/").data
    assert b"Page 2 of 2" in client.get("/listings/?page=2").data
