from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager

CATEGORIES = ["Languages", "Music", "Programming", "Cooking", "Fitness", "Art", "Crafts", "Business", "Other"]
KINDS = ["offer", "request"]
LEVELS = ["beginner", "intermediate", "advanced"]
MODES = ["online", "in-person", "both"]
STATUSES = ["pending", "accepted", "declined"]
PAYMENT_METHODS = ["card", "paypal"]


def utcnow():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(40), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    posts = db.relationship("Post", back_populates="owner", cascade="all, delete-orphan")

    def set_password(self, password):
        # pbkdf2 works on every Python build; scrypt is missing on LibreSSL builds such as macOS system Python.
        self.password_hash = generate_password_hash(password, method="pbkdf2")

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Post(db.Model):
    __tablename__ = "posts"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    kind = db.Column(db.String(10), nullable=False)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(30), nullable=False, index=True)
    level = db.Column(db.String(20), nullable=False)
    mode = db.Column(db.String(20), nullable=False)
    location = db.Column(db.String(100))
    availability = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Numeric(8, 2))  # per session; empty or 0 means a free swap
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    owner = db.relationship("User", back_populates="posts")
    session_requests = db.relationship("SessionRequest", back_populates="post", cascade="all, delete-orphan")


class SessionRequest(db.Model):
    __tablename__ = "session_requests"
    id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey("posts.id"), nullable=False, index=True)
    requester_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    message = db.Column(db.String(500), nullable=False)
    status = db.Column(db.String(10), nullable=False, default="pending")
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    post = db.relationship("Post", back_populates="session_requests")
    requester = db.relationship("User")
    payment = db.relationship("Payment", back_populates="session_request", uselist=False, cascade="all, delete-orphan")


class Payment(db.Model):
    """A simulated payment. Only the card brand and last four digits are stored, never the full number or CVC."""
    __tablename__ = "payments"
    id = db.Column(db.Integer, primary_key=True)
    session_request_id = db.Column(db.Integer, db.ForeignKey("session_requests.id"), nullable=False, unique=True)
    amount = db.Column(db.Numeric(8, 2), nullable=False)
    method = db.Column(db.String(10), nullable=False)
    card_brand = db.Column(db.String(20))
    card_last4 = db.Column(db.String(4))
    paypal_email = db.Column(db.String(120))
    reference = db.Column(db.String(20), nullable=False, unique=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    session_request = db.relationship("SessionRequest", back_populates="payment")

    @property
    def summary(self):
        return f"{self.card_brand} ending {self.card_last4}" if self.method == "card" else f"PayPal ({self.paypal_email})"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
