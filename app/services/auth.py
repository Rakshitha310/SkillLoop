"""Accounts: registration, login, profile changes and account deletion."""
from sqlalchemy import select

from ..extensions import db
from ..models import User

PROFILE_FIELDS = ("name", "city", "bio", "skills_offered", "skills_wanted")


def register(username, email, password, name="", city=""):
    """Create a member with a hashed password and return it."""
    user = User(username=username.strip(), email=email.strip().lower(), name=name.strip(), city=city.strip())
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return user


def authenticate(email, password):
    """Return the user if the credentials are valid, else None."""
    user = db.session.scalar(select(User).where(User.email == email.strip().lower()))
    return user if user and user.check_password(password) else None


def get_by_username(username):
    """Return the member with this username or raise 404."""
    return db.first_or_404(select(User).where(User.username == username))


def update_profile(user, data):
    """Save the public profile fields; empty optional fields become NULL."""
    for field in PROFILE_FIELDS:
        value = (data.get(field) or "").strip()
        setattr(user, field, value if value or field in ("name", "city") else None)
    db.session.commit()
    return user


def delete_account(user):
    """Delete the member with all listings, requests, payments and reports (FR-05)."""
    db.session.delete(user)
    db.session.commit()
