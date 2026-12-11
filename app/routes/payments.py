from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from ..forms import PaymentForm
from ..services import payments as payment_service

bp = Blueprint("payments", __name__, url_prefix="/payments")


@bp.route("/<int:request_id>", methods=["GET", "POST"])
@login_required
def checkout(request_id):
    try:
        req = payment_service.get_payable(request_id, current_user)
    except ValueError as e:
        flash(str(e), "danger")
        return redirect(url_for("main.dashboard"))

    form = PaymentForm()
    if form.validate_on_submit():
        try:
            if form.method.data == "card":
                payment = payment_service.pay_by_card(req, form.card_number.data)
            else:
                payment = payment_service.pay_by_paypal(req, form.paypal_email.data)
            flash(f"Payment of ${payment.amount} confirmed with {payment.summary}. Reference {payment.reference}.",
                  "success")
            return redirect(url_for("main.dashboard"))
        except ValueError as e:
            flash(str(e), "danger")
    return render_template("payments/checkout.html", form=form, req=req)
