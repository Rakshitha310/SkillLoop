from app.services.matching import keywords, swap_matches

from .conftest import make_post, make_user


def offer(user, title, category):
    return make_post(user, kind="offer", title=title, category=category)


def request(user, title, category):
    return make_post(user, kind="request", title=title, category=category)


def test_keywords_ignore_case_short_and_filler_words():
    assert keywords("Learn SPANISH for Beginners") == {"spanish"}
    assert keywords("Guitar & Piano basics") == {"guitar", "piano"}


def test_two_way_match_found(app):
    maria, james = make_user("maria"), make_user("james")
    offer(maria, "Spanish conversation", "Languages")
    request(maria, "Guitar for beginners", "Music")
    offer(james, "Acoustic guitar lessons", "Music")
    request(james, "spanish practice", "Languages")

    matches = swap_matches(maria)
    assert len(matches) == 1
    assert matches[0]["user"] is james
    assert [p.title for p in matches[0]["they_offer"]] == ["Acoustic guitar lessons"]
    assert [p.title for p in matches[0]["they_request"]] == ["spanish practice"]
    assert swap_matches(james)[0]["user"] is maria


def test_one_way_match_listed_after_two_way(app):
    maria, james, kim = make_user("maria"), make_user("james"), make_user("kim")
    offer(maria, "Spanish conversation", "Languages")
    request(maria, "Guitar for beginners", "Music")
    offer(kim, "Guitar chords", "Music")  # one-way: kim wants nothing maria offers
    offer(james, "Acoustic guitar lessons", "Music")
    request(james, "Spanish practice", "Languages")
    matches = swap_matches(maria)
    assert [(m["user"].username, m["two_way"]) for m in matches] == [("james", True), ("kim", False)]


def test_closed_listings_are_ignored(app):
    from app.services.posts import set_open
    maria, james = make_user("maria"), make_user("james")
    request(maria, "Guitar for beginners", "Music")
    set_open(offer(james, "Acoustic guitar lessons", "Music"), False)
    assert swap_matches(maria) == []


def test_category_must_match_too(app):
    maria, james = make_user("maria"), make_user("james")
    offer(maria, "Spanish conversation", "Languages")
    request(maria, "Guitar for beginners", "Music")
    offer(james, "Guitar painting", "Art")  # shared keyword, wrong category
    request(james, "Spanish practice", "Languages")
    assert swap_matches(maria) == []


def test_no_matches_without_both_offer_and_request(app):
    maria = make_user("maria")
    offer(maria, "Spanish conversation", "Languages")
    assert swap_matches(maria) == []


def test_matches_show_on_dashboard(client):
    from .conftest import login
    maria, james = make_user("maria"), make_user("james")
    offer(maria, "Spanish conversation", "Languages")
    request(maria, "Guitar for beginners", "Music")
    offer(james, "Acoustic guitar lessons", "Music")
    request(james, "Spanish practice", "Languages")
    login(client, "maria")
    page = client.get("/dashboard").data
    assert b"Acoustic guitar lessons" in page and b"Spanish practice" in page
