from flask import abort
from sqlalchemy import select

from ..extensions import db
from ..models import Post, SessionRequest


def send(user, post, message):
    if post.user_id == user.id:
        raise ValueError("You can't request a session on your own post.")
    if has_pending(user, post):
        raise ValueError("You already have a pending request for this post.")
    req = SessionRequest(post=post, requester=user, message=message.strip())
    db.session.add(req)
    db.session.commit()
    return req


def has_pending(user, post):
    return db.session.scalar(
        select(SessionRequest.id).filter_by(post_id=post.id, requester_id=user.id, status="pending")
    ) is not None


def respond(request_id, user, accept):
    req = db.get_or_404(SessionRequest, request_id)
    if req.post.user_id != user.id:
        abort(403)
    if req.status != "pending":
        raise ValueError("This request has already been answered.")
    req.status = "accepted" if accept else "declined"
    db.session.commit()
    return req


def incoming(user):
    stmt = (select(SessionRequest).join(Post).where(Post.user_id == user.id)
            .order_by(SessionRequest.created_at.desc(), SessionRequest.id.desc()))
    return db.session.scalars(stmt).all()


def outgoing(user):
    stmt = (select(SessionRequest).where(SessionRequest.requester_id == user.id)
            .order_by(SessionRequest.created_at.desc(), SessionRequest.id.desc()))
    return db.session.scalars(stmt).all()
