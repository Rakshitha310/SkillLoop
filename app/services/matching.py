"""Swap matching: find people who offer what I request AND request what I offer."""
import re

from sqlalchemy import select

from ..extensions import db
from ..models import Post

# Words that appear in many titles but say nothing about the skill itself.
STOPWORDS = {
    "and", "the", "for", "with", "from", "your", "you", "how", "into", "learn", "learning", "teach",
    "teaching", "want", "lessons", "lesson", "basics", "beginner", "beginners", "intro", "introduction",
    "help", "practice", "skills", "class", "classes", "first",
}


def keywords(title):
    return {w for w in re.findall(r"[a-z0-9+#]+", title.lower()) if len(w) >= 3 and w not in STOPWORDS}


def posts_match(a, b):
    """Same category and at least one shared title keyword (case-insensitive)."""
    return a.category == b.category and bool(keywords(a.title) & keywords(b.title))


def swap_matches(user):
    """Return [{"user", "they_offer", "they_request"}] for every two-way match, sorted by username."""
    my_offers = [p for p in user.posts if p.kind == "offer"]
    my_requests = [p for p in user.posts if p.kind == "request"]
    if not my_offers or not my_requests:
        return []

    categories = {p.category for p in user.posts}
    candidates = db.session.scalars(
        select(Post).where(Post.user_id != user.id, Post.category.in_(categories))
    ).all()

    found = {}
    for post in candidates:
        entry = found.setdefault(post.user_id, {"user": post.owner, "they_offer": [], "they_request": []})
        if post.kind == "offer" and any(posts_match(post, r) for r in my_requests):
            entry["they_offer"].append(post)
        elif post.kind == "request" and any(posts_match(post, o) for o in my_offers):
            entry["they_request"].append(post)

    matches = [m for m in found.values() if m["they_offer"] and m["they_request"]]
    return sorted(matches, key=lambda m: m["user"].username.lower())
