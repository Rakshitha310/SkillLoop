from sqlalchemy import select

from ..extensions import db
from ..models import User


def register(username, email, password):
    user = User(username=username.strip(), email=email.strip().lower())
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return user


def authenticate(email, password):
    """Return the user if the credentials are valid, else None."""
    user = db.session.scalar(select(User).where(User.email == email.strip().lower()))
    return user if user and user.check_password(password) else None
