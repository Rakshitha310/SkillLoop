from flask import Blueprint, abort, flash, redirect, url_for
from flask_login import current_user, login_required

from ..forms import SessionRequestForm
from ..services import posts as post_service
from ..services import sessions as session_service
from .posts import render_detail

bp = Blueprint("sessions", __name__, url_prefix="/sessions")


@bp.route("/request/<int:post_id>", methods=["POST"])
@login_required
def create(post_id):
    post = post_service.get(post_id)
    form = SessionRequestForm()
    if not form.validate_on_submit():
        return render_detail(post, form=form, status=400)
    try:
        session_service.send(current_user, post, form.message.data, form.proposed_time.data)
        flash("Session request sent.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    return redirect(url_for("posts.detail", post_id=post.id))


@bp.route("/<int:request_id>/<action>", methods=["POST"])
@login_required
def respond(request_id, action):
    try:
        if action == "cancel":
            session_service.cancel(request_id, current_user)
            flash("Request cancelled.", "info")
        elif action in ("accept", "decline"):
            req = session_service.respond(request_id, current_user, accept=action == "accept")
            flash(f"Request from {req.requester.display_name} {req.status}.", "success")
        else:
            abort(404)
    except ValueError as e:
        flash(str(e), "danger")
    return redirect(url_for("main.dashboard"))
