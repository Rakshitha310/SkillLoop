from flask import Blueprint, render_template
from flask_login import current_user, login_required

from ..services import matching
from ..services import posts as post_service
from ..services import sessions as session_service

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    return render_template("index.html", posts=post_service.recent())


@bp.route("/dashboard")
@login_required
def dashboard():
    return render_template(
        "dashboard.html",
        my_posts=sorted(current_user.posts, key=lambda p: p.created_at, reverse=True),
        incoming=session_service.incoming(current_user),
        outgoing=session_service.outgoing(current_user),
        matches=matching.swap_matches(current_user),
    )
