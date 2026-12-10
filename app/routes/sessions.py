from flask import Blueprint, abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from ..forms import SessionRequestForm
from ..services import posts as post_service
from ..services import sessions as session_service

bp = Blueprint("sessions", __name__, url_prefix="/sessions")


@bp.route("/request/<int:post_id>", methods=["POST"])
@login_required
def create(post_id):
    post = post_service.get(post_id)
    form = SessionRequestForm()
    if not form.validate_on_submit():
        return render_template("posts/detail.html", post=post, form=form, can_request=True), 400
    try:
        session_service.send(current_user, post, form.message.data)
        flash("Session request sent.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    return redirect(url_for("posts.detail", post_id=post.id))


@bp.route("/<int:request_id>/<action>", methods=["POST"])
@login_required
def respond(request_id, action):
    if action not in ("accept", "decline"):
        abort(404)
    try:
        req = session_service.respond(request_id, current_user, accept=action == "accept")
        flash(f"Request from {req.requester.username} {req.status}.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    return redirect(url_for("main.dashboard"))
