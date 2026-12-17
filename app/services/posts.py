"""Listings: search, ownership checks, create/update/delete, close/reopen and reports."""
from flask import abort, current_app
from sqlalchemy import or_, select

from ..extensions import db
from ..models import Post, Report

FIELDS = ("kind", "title", "description", "category", "level", "mode", "location", "availability", "price")


def search(q=None, category=None, kind=None, mode=None, city=None, page=1):
    """Open listings matching every given filter, newest first, paginated."""
    stmt = select(Post).where(Post.is_open.is_(True))
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(Post.title.ilike(like), Post.description.ilike(like)))
    if category:
        stmt = stmt.where(Post.category == category)
    if kind:
        stmt = stmt.where(Post.kind == kind)
    if mode:
        # A "both" listing suits anyone looking for online or in-person.
        stmt = stmt.where(Post.mode.in_({mode, "both"}))
    if city:
        stmt = stmt.where(Post.location.ilike(f"%{city.strip()}%"))
    stmt = stmt.order_by(Post.created_at.desc(), Post.id.desc())
    return db.paginate(stmt, page=page, per_page=current_app.config["POSTS_PER_PAGE"], error_out=False)


def recent(limit=6):
    """The newest open listings for the home page."""
    stmt = select(Post).where(Post.is_open.is_(True)).order_by(Post.created_at.desc(), Post.id.desc()).limit(limit)
    return db.session.scalars(stmt).all()


def other_open_posts(post):
    """The owner's other open listings, shown on the detail page (FR-12)."""
    return [p for p in post.owner.posts if p.is_open and p.id != post.id]


def get(post_id):
    """Return the listing or raise 404."""
    return db.get_or_404(Post, post_id)


def get_owned(post_id, user):
    """Return the listing if the user owns it; 404 if missing, 403 if it belongs to someone else."""
    post = get(post_id)
    if post.user_id != user.id:
        abort(403)
    return post


def save(post, data):
    """Copy validated form data onto the listing and commit."""
    for field in FIELDS:
        value = data.get(field)
        setattr(post, field, value.strip() if isinstance(value, str) else value)
    post.location = post.location or None
    post.price = post.price if post.kind == "offer" and post.price else None  # only teachers charge
    db.session.add(post)
    db.session.commit()
    return post


def create(user, data):
    """Create a listing owned by the user."""
    return save(Post(owner=user), data)


def set_open(post, is_open):
    """Close or reopen a listing (FR-07). Closed listings leave the board and take no new requests."""
    post.is_open = is_open
    db.session.commit()
    return post


def delete(post):
    """Delete a listing with its requests and reports."""
    db.session.delete(post)
    db.session.commit()


def has_reported(user, post):
    """True if this member already reported this listing."""
    return db.session.scalar(select(Report.id).filter_by(post_id=post.id, reporter_id=user.id)) is not None


def report(user, post, reason):
    """Store a report (FR-20). Members can't report their own listing or report the same listing twice."""
    if post.user_id == user.id:
        raise ValueError("You can't report your own listing.")
    if has_reported(user, post):
        raise ValueError("You have already reported this listing.")
    db.session.add(Report(post=post, reporter=user, reason=reason.strip()))
    db.session.commit()
