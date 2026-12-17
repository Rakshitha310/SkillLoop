import re
from datetime import date

from flask_wtf import FlaskForm
from sqlalchemy import func, select
from wtforms import (
    BooleanField,
    DecimalField,
    PasswordField,
    RadioField,
    SelectField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange, Optional, Regexp, ValidationError

from .extensions import db
from .models import CATEGORIES, KINDS, LEVELS, MODES, User
from .services.payments import clean_number, luhn_valid


def _choices(values):
    return [(v, v.capitalize()) for v in values]


class RegisterForm(FlaskForm):
    username = StringField("Username", validators=[
        DataRequired(), Length(3, 40),
        Regexp(r"^[A-Za-z0-9_.-]+$", message="Use letters, numbers, dots, dashes or underscores."),
    ])
    name = StringField("Full name", validators=[DataRequired(), Length(2, 80)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=120)])
    city = StringField("City", validators=[DataRequired(), Length(2, 80)])
    password = PasswordField("Password", validators=[DataRequired(), Length(8, 128)])
    confirm = PasswordField("Confirm password", validators=[
        DataRequired(), EqualTo("password", message="Passwords must match."),
    ])
    submit = SubmitField("Create account")

    def validate_username(self, field):
        if db.session.scalar(select(User).where(func.lower(User.username) == field.data.lower())):
            raise ValidationError("That username is taken.")

    def validate_email(self, field):
        if db.session.scalar(select(User).where(User.email == field.data.strip().lower())):
            raise ValidationError("An account with that email already exists.")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    remember = BooleanField("Remember me")
    submit = SubmitField("Log in")


class PostForm(FlaskForm):
    kind = SelectField("Type", choices=list(zip(KINDS, ["Offer: I can teach this", "Request: I want to learn this"])),
                       validators=[DataRequired()])
    title = StringField("Title", validators=[DataRequired(), Length(3, 100)])
    description = TextAreaField("Description", validators=[DataRequired(), Length(10, 2000)])
    category = SelectField("Category", choices=_choices(CATEGORIES), validators=[DataRequired()])
    level = SelectField("Level", choices=_choices(LEVELS), validators=[DataRequired()])
    mode = SelectField("Mode", choices=_choices(MODES), validators=[DataRequired()])
    location = StringField("Location (optional)", validators=[Optional(), Length(max=100)])
    availability = StringField("Availability", validators=[DataRequired(), Length(max=100)],
                               render_kw={"placeholder": "e.g. Weekday evenings, Saturday mornings"})
    price = DecimalField("Price per session in USD (optional, offers only)", places=2,
                         validators=[Optional(), NumberRange(0, 500, message="Enter a price between 0 and 500.")],
                         render_kw={"placeholder": "Leave empty for a free swap"})
    submit = SubmitField("Save post")


class SessionRequestForm(FlaskForm):
    message = TextAreaField("Message", validators=[DataRequired(), Length(5, 500)],
                            render_kw={"placeholder": "Say hello and tell them what you'd like to learn."})
    proposed_time = StringField("Proposed time", validators=[DataRequired(), Length(3, 100)],
                                render_kw={"placeholder": "e.g. Saturday afternoon, or 20 Dec 6pm"})
    submit = SubmitField("Send session request")


class PaymentForm(FlaskForm):
    """Simulated checkout. Card details are validated, then dropped: only brand and last four digits are kept."""
    method = RadioField("Payment method", choices=[("card", "Credit or debit card"), ("paypal", "PayPal")],
                        default="card", validators=[DataRequired()])
    card_name = StringField("Name on card", render_kw={"autocomplete": "off"})
    card_number = StringField("Card number", render_kw={"autocomplete": "off", "inputmode": "numeric",
                                                        "placeholder": "4242 4242 4242 4242"})
    expiry = StringField("Expiry (MM/YY)", render_kw={"autocomplete": "off", "placeholder": "12/29"})
    cvc = StringField("CVC", render_kw={"autocomplete": "off", "inputmode": "numeric", "placeholder": "123"})
    paypal_email = StringField("PayPal email", render_kw={"placeholder": "you@example.com"})
    submit = SubmitField("Pay now")

    def validate(self, extra_validators=None):
        if not super().validate(extra_validators):
            return False
        errors = self._card_errors() if self.method.data == "card" else self._paypal_errors()
        for field, message in errors:
            field.errors.append(message)
        return not errors

    def _card_errors(self):
        errors = []
        if not (self.card_name.data or "").strip():
            errors.append((self.card_name, "Enter the name on the card."))
        if not luhn_valid(clean_number(self.card_number.data)):
            errors.append((self.card_number, "Enter a valid card number."))
        match = re.fullmatch(r"\s*(0[1-9]|1[0-2])\s*/\s*(\d{2})\s*", self.expiry.data or "")
        today = date.today()
        if not match:
            errors.append((self.expiry, "Use the format MM/YY."))
        elif (2000 + int(match.group(2)), int(match.group(1))) < (today.year, today.month):
            errors.append((self.expiry, "This card has expired."))
        if not re.fullmatch(r"\d{3,4}", (self.cvc.data or "").strip()):
            errors.append((self.cvc, "Enter the 3 or 4 digit CVC."))
        return errors

    def _paypal_errors(self):
        try:
            Email()(self, self.paypal_email)
        except ValidationError:
            return [(self.paypal_email, "Enter the email address of your PayPal account.")]
        return []


class ProfileForm(FlaskForm):
    name = StringField("Full name", validators=[DataRequired(), Length(2, 80)])
    city = StringField("City", validators=[DataRequired(), Length(2, 80)])
    bio = TextAreaField("Short bio (optional)", validators=[Optional(), Length(max=500)])
    skills_offered = StringField("Skills I can teach (optional)", validators=[Optional(), Length(max=300)],
                                 render_kw={"placeholder": "e.g. Spanish, guitar, Excel"})
    skills_wanted = StringField("Skills I want to learn (optional)", validators=[Optional(), Length(max=300)])
    submit = SubmitField("Save profile")


class DeleteAccountForm(FlaskForm):
    password = PasswordField("Confirm with your password", validators=[DataRequired()])
    submit = SubmitField("Delete my account")


class ReportForm(FlaskForm):
    reason = TextAreaField("Why is this listing inappropriate?", validators=[DataRequired(), Length(5, 500)])
    submit = SubmitField("Report listing")
