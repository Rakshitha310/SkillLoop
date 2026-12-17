from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..forms import PostForm, ReportForm, SessionRequestForm
from ..models import CATEGORIES, KINDS, MODES
from ..services import posts as post_service
from ..services import sessions as session_service

bp = Blueprint("posts", __name__, url_prefix="/listings")


def render_detail(post, form=None, report_form=None, status=200):
    """Render a listing page; also used by other routes to re-show a form with errors."""
    viewer = current_user if current_user.is_authenticated else None
    is_owner = viewer is not None and viewer.id == post.user_id
    page = render_template(
        "posts/detail.html", post=post, is_owner=is_owner,
        other_posts=post_service.other_open_posts(post),
        form=form or SessionRequestForm(), report_form=report_form or ReportForm(),
        has_pending=bool(viewer) and session_service.has_pending(viewer, post),
        can_request=bool(viewer) and not is_owner and post.is_open and not session_service.has_pending(viewer, post),
        can_report=bool(viewer) and not is_owner and not post_service.has_reported(viewer, post),
    )
    return page, status


@bp.route("/")
def browse():
    filters = {
        "q": request.args.get("q", "").strip(),
        "category": request.args.get("category") if request.args.get("category") in CATEGORIES else "",
        "kind": request.args.get("kind") if request.args.get("kind") in KINDS else "",
        "mode": request.args.get("mode") if request.args.get("mode") in MODES else "",
        "city": request.args.get("city", "").strip()[:80],
    }
    page = request.args.get("page", 1, type=int)
    pagination = post_service.search(page=max(page, 1), **filters)
    return render_template("posts/browse.html", pagination=pagination, filters=filters,
                           categories=CATEGORIES, kinds=KINDS, modes=MODES)


@bp.route("/new", methods=["GET", "POST"])
@login_required
def new():
    form = PostForm()
    if form.validate_on_submit():
        post = post_service.create(current_user, form.data)
        flash("Listing published.", "success")
        return redirect(url_for("posts.detail", post_id=post.id))
    return render_template("posts/form.html", form=form, heading="New listing")


@bp.route("/<int:post_id>")
def detail(post_id):
    return render_detail(post_service.get(post_id))


@bp.route("/<int:post_id>/edit", methods=["GET", "POST"])
@login_required
def edit(post_id):
    post = post_service.get_owned(post_id, current_user)
    form = PostForm(obj=post)
    if form.validate_on_submit():
        post_service.save(post, form.data)
        flash("Listing updated.", "success")
        return redirect(url_for("posts.detail", post_id=post.id))
    return render_template("posts/form.html", form=form, heading="Edit listing")


@bp.route("/<int:post_id>/<any(close, reopen):action>", methods=["POST"])
@login_required
def toggle(post_id, action):
    post = post_service.set_open(post_service.get_owned(post_id, current_user), action == "reopen")
    flash("Listing reopened." if post.is_open else "Listing closed. It no longer appears on the board.", "info")
    return redirect(url_for("posts.detail", post_id=post.id))


@bp.route("/<int:post_id>/delete", methods=["POST"])
@login_required
def delete(post_id):
    post_service.delete(post_service.get_owned(post_id, current_user))
    flash("Listing deleted.", "info")
    return redirect(url_for("main.dashboard"))


@bp.route("/<int:post_id>/report", methods=["POST"])
@login_required
def report(post_id):
    post = post_service.get(post_id)
    form = ReportForm()
    if not form.validate_on_submit():
        return render_detail(post, report_form=form, status=400)
    try:
        post_service.report(current_user, post, form.reason.data)
        flash("Thanks. The listing has been reported.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    return redirect(url_for("posts.detail", post_id=post.id))
