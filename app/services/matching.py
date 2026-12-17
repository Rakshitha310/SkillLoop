"""Swap matching (FR-19): people whose open offers fit my open requests; two-way if they also want what I offer."""
import re

from sqlalchemy import select

from ..extensions import db
from ..models import Post

# Words that appear in many titles but say nothing about the skill itself.
STOPWORDS = {
    "and", "the", "for", "with", "from", "your", "you", "how", "into", "learn", "learning", "teach",
    "teaching", "want", "lessons", "lesson", "basics", "beginner", "beginners", "intro", "introduction",
    "help", "practice", "skills", "class", "classes", "first", "conversation", "cooking", "training", "plan",
    "home", "adults", "adult", "everyday", "complete", "simple",
}


def keywords(title):
    """Lower-case title words of 3+ characters, without filler words."""
    return {w for w in re.findall(r"[a-z0-9+#]+", title.lower()) if len(w) >= 3 and w not in STOPWORDS}


def posts_match(a, b):
    """Same category and at least one shared title keyword (case-insensitive)."""
    return a.category == b.category and bool(keywords(a.title) & keywords(b.title))


def swap_matches(user):
    """Return [{"user", "they_offer", "they_request", "two_way"}], two-way matches first.

    A member is listed when one of their open offers fits one of my open requests;
    the match is two-way when they also request something I offer.
    """
    mine = [p for p in user.posts if p.is_open]
    my_offers = [p for p in mine if p.kind == "offer"]
    my_requests = [p for p in mine if p.kind == "request"]
    if not my_requests:
        return []

    candidates = db.session.scalars(
        select(Post).where(Post.user_id != user.id, Post.is_open.is_(True),
                           Post.category.in_({p.category for p in mine}))
    ).all()

    found = {}
    for post in candidates:
        entry = found.setdefault(post.user_id, {"user": post.owner, "they_offer": [], "they_request": []})
        if post.kind == "offer" and any(posts_match(post, r) for r in my_requests):
            entry["they_offer"].append(post)
        elif post.kind == "request" and any(posts_match(post, o) for o in my_offers):
            entry["they_request"].append(post)

    matches = [dict(m, two_way=bool(m["they_request"])) for m in found.values() if m["they_offer"]]
    return sorted(matches, key=lambda m: (not m["two_way"], -len(m["they_offer"]), m["user"].username.lower()))
