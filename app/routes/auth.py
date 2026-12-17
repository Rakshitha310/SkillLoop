from urllib.parse import urlsplit

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from ..forms import DeleteAccountForm, LoginForm, ProfileForm, RegisterForm
from ..services import auth as auth_service

bp = Blueprint("auth", __name__)


def _safe_next():
    """Only follow ?next= to a path on this site, never to another host."""
    target = request.args.get("next", "")
    parts = urlsplit(target)
    if target.startswith("/") and "\\" not in target and not parts.netloc and not parts.scheme:
        return target
    return url_for("main.dashboard")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    form = RegisterForm()
    if form.validate_on_submit():
        user = auth_service.register(form.username.data, form.email.data, form.password.data,
                                     name=form.name.data, city=form.city.data)
        login_user(user)
        flash(f"Welcome to SkillLoop, {user.display_name}!", "success")
        return redirect(url_for("main.dashboard"))
    return render_template("auth/register.html", form=form)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        user = auth_service.authenticate(form.email.data, form.password.data)
        if user:
            login_user(user, remember=form.remember.data)
            flash("Logged in.", "success")
            return redirect(_safe_next())
        flash("Invalid email or password.", "danger")
    return render_template("auth/login.html", form=form)


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("Logged out.", "info")
    return redirect(url_for("main.index"))


@bp.route("/account", methods=["GET", "POST"])
@login_required
def account():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        auth_service.update_profile(current_user, form.data)
        flash("Profile saved.", "success")
        return redirect(url_for("main.profile", username=current_user.username))
    return render_template("auth/account.html", form=form, delete_form=DeleteAccountForm())


@bp.route("/account/delete", methods=["POST"])
@login_required
def delete_account():
    form = DeleteAccountForm()
    if form.validate_on_submit() and current_user.check_password(form.password.data):
        user = current_user._get_current_object()
        logout_user()
        auth_service.delete_account(user)
        flash("Your account and all its data have been deleted.", "info")
        return redirect(url_for("main.index"))
    flash("Password incorrect. Your account was not deleted.", "danger")
    return redirect(url_for("auth.account"))
