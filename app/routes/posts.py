from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..forms import PostForm, SessionRequestForm
from ..models import CATEGORIES, KINDS, MODES
from ..services import posts as post_service
from ..services import sessions as session_service

bp = Blueprint("posts", __name__, url_prefix="/posts")


@bp.route("/")
def browse():
    filters = {
        "q": request.args.get("q", "").strip(),
        "category": request.args.get("category") if request.args.get("category") in CATEGORIES else "",
        "kind": request.args.get("kind") if request.args.get("kind") in KINDS else "",
        "mode": request.args.get("mode") if request.args.get("mode") in MODES else "",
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
        flash("Post published.", "success")
        return redirect(url_for("posts.detail", post_id=post.id))
    return render_template("posts/form.html", form=form, heading="New post")


@bp.route("/<int:post_id>")
def detail(post_id):
    post = post_service.get(post_id)
    can_request = (current_user.is_authenticated and post.user_id != current_user.id
                   and not session_service.has_pending(current_user, post))
    return render_template("posts/detail.html", post=post, form=SessionRequestForm(), can_request=can_request)


@bp.route("/<int:post_id>/edit", methods=["GET", "POST"])
@login_required
def edit(post_id):
    post = post_service.get_owned(post_id, current_user)
    form = PostForm(obj=post)
    if form.validate_on_submit():
        post_service.save(post, form.data)
        flash("Post updated.", "success")
        return redirect(url_for("posts.detail", post_id=post.id))
    return render_template("posts/form.html", form=form, heading="Edit post")


@bp.route("/<int:post_id>/delete", methods=["POST"])
@login_required
def delete(post_id):
    post_service.delete(post_service.get_owned(post_id, current_user))
    flash("Post deleted.", "info")
    return redirect(url_for("main.dashboard"))
