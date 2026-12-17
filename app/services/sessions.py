"""Session (exchange) requests: send, accept/decline, cancel, and the contact-reveal rule."""
from flask import abort
from sqlalchemy import func, select

from ..extensions import db
from ..models import Post, SessionRequest


def send(user, post, message, proposed_time):
    """Create a pending request; refused for own, closed or already-requested listings (FR-13)."""
    if post.user_id == user.id:
        raise ValueError("You can't request a session on your own post.")
    if not post.is_open:
        raise ValueError("This listing is closed and no longer takes requests.")
    if has_pending(user, post):
        raise ValueError("You already have a pending request for this post.")
    req = SessionRequest(post=post, requester=user, message=message.strip(), proposed_time=proposed_time.strip())
    db.session.add(req)
    db.session.commit()
    return req


def has_pending(user, post):
    """True if the user has a pending request on this listing."""
    return db.session.scalar(
        select(SessionRequest.id).filter_by(post_id=post.id, requester_id=user.id, status="pending")
    ) is not None


def respond(request_id, user, accept):
    """The listing owner accepts or declines a pending request (FR-14)."""
    req = db.get_or_404(SessionRequest, request_id)
    if req.post.user_id != user.id:
        abort(403)
    if req.status != "pending":
        raise ValueError("This request has already been answered.")
    req.status = "accepted" if accept else "declined"
    db.session.commit()
    return req


def cancel(request_id, user):
    """The requester withdraws their own pending request (FR-15)."""
    req = db.get_or_404(SessionRequest, request_id)
    if req.requester_id != user.id:
        abort(403)
    if req.status != "pending":
        raise ValueError("Only pending requests can be cancelled.")
    req.status = "cancelled"
    db.session.commit()
    return req


def contact_email(req, viewer):
    """The other party's e-mail, only on accepted requests and only for the two people involved (FR-16)."""
    if req.status != "accepted":
        return None
    if viewer.id == req.requester_id:
        return req.post.owner.email
    if viewer.id == req.post.user_id:
        return req.requester.email
    return None


def incoming(user):
    """Requests on the user's listings, newest first."""
    stmt = (select(SessionRequest).join(Post).where(Post.user_id == user.id)
            .order_by(SessionRequest.created_at.desc(), SessionRequest.id.desc()))
    return db.session.scalars(stmt).all()


def outgoing(user):
    """Requests the user sent, newest first."""
    stmt = (select(SessionRequest).where(SessionRequest.requester_id == user.id)
            .order_by(SessionRequest.created_at.desc(), SessionRequest.id.desc()))
    return db.session.scalars(stmt).all()


def pending_incoming_count(user):
    """Number of pending requests waiting for this owner (FR-17)."""
    stmt = (select(func.count(SessionRequest.id)).join(Post)
            .where(Post.user_id == user.id, SessionRequest.status == "pending"))
    return db.session.scalar(stmt)
