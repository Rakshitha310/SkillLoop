from flask import abort, current_app
from sqlalchemy import or_, select

from ..extensions import db
from ..models import Post

FIELDS = ("kind", "title", "description", "category", "level", "mode", "location", "availability", "price")


def search(q=None, category=None, kind=None, mode=None, page=1):
    stmt = select(Post)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(Post.title.ilike(like), Post.description.ilike(like)))
    if category:
        stmt = stmt.where(Post.category == category)
    if kind:
        stmt = stmt.where(Post.kind == kind)
    if mode:
        # A "both" post suits anyone looking for online or in-person.
        stmt = stmt.where(Post.mode.in_({mode, "both"}))
    stmt = stmt.order_by(Post.created_at.desc(), Post.id.desc())
    return db.paginate(stmt, page=page, per_page=current_app.config["POSTS_PER_PAGE"], error_out=False)


def recent(limit=6):
    return db.session.scalars(select(Post).order_by(Post.created_at.desc(), Post.id.desc()).limit(limit)).all()


def get(post_id):
    return db.get_or_404(Post, post_id)


def get_owned(post_id, user):
    post = get(post_id)
    if post.user_id != user.id:
        abort(403)
    return post


def save(post, data):
    for field in FIELDS:
        value = data.get(field)
        setattr(post, field, value.strip() if isinstance(value, str) else value)
    post.location = post.location or None
    post.price = post.price if post.kind == "offer" and post.price else None  # only teachers charge
    db.session.add(post)
    db.session.commit()
    return post


def create(user, data):
    return save(Post(owner=user), data)


def delete(post):
    db.session.delete(post)
    db.session.commit()
