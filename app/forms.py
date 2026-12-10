from flask_wtf import FlaskForm
from sqlalchemy import func, select
from wtforms import BooleanField, PasswordField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, Regexp, ValidationError

from .extensions import db
from .models import CATEGORIES, KINDS, LEVELS, MODES, User


def _choices(values):
    return [(v, v.capitalize()) for v in values]


class RegisterForm(FlaskForm):
    username = StringField("Username", validators=[
        DataRequired(), Length(3, 40),
        Regexp(r"^[A-Za-z0-9_.-]+$", message="Use letters, numbers, dots, dashes or underscores."),
    ])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=120)])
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
    submit = SubmitField("Save post")


class SessionRequestForm(FlaskForm):
    message = TextAreaField("Message", validators=[DataRequired(), Length(5, 500)],
                            render_kw={"placeholder": "Say hello and suggest a time that works for you."})
    submit = SubmitField("Send session request")
