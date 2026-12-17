import hashlib
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager

CATEGORIES = ["Languages", "Music", "Programming", "Cooking", "Fitness", "Art", "Crafts", "Business", "Other"]
KINDS = ["offer", "request"]
LEVELS = ["beginner", "intermediate", "advanced"]
MODES = ["online", "in-person", "both"]
STATUSES = ["pending", "accepted", "declined", "cancelled"]
PAYMENT_METHODS = ["card", "paypal"]

# scrypt (NFR-04) everywhere it exists; macOS system Python is built on LibreSSL without it, so fall back to pbkdf2.
PASSWORD_METHOD = "scrypt" if hasattr(hashlib, "scrypt") else "pbkdf2"


def utcnow():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(40), unique=True, nullable=False)
    name = db.Column(db.String(80), nullable=False, default="")
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    city = db.Column(db.String(80), nullable=False, default="")
    bio = db.Column(db.String(500))
    skills_offered = db.Column(db.String(300))
    skills_wanted = db.Column(db.String(300))
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    # Deleting an account removes everything that belongs to it (FR-05, GDPR Art. 17).
    posts = db.relationship("Post", back_populates="owner", cascade="all, delete-orphan")
    sent_requests = db.relationship("SessionRequest", back_populates="requester", cascade="all, delete-orphan")
    reports = db.relationship("Report", back_populates="reporter", cascade="all, delete-orphan")

    @property
    def display_name(self):
        return self.name or self.username

    def set_password(self, password):
        self.password_hash = generate_password_hash(password, method=PASSWORD_METHOD)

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
    is_open = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    owner = db.relationship("User", back_populates="posts")
    session_requests = db.relationship("SessionRequest", back_populates="post", cascade="all, delete-orphan")
    reports = db.relationship("Report", back_populates="post", cascade="all, delete-orphan")


class SessionRequest(db.Model):
    __tablename__ = "session_requests"
    id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey("posts.id"), nullable=False, index=True)
    requester_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    message = db.Column(db.String(500), nullable=False)
    proposed_time = db.Column(db.String(100))
    status = db.Column(db.String(10), nullable=False, default="pending")
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    post = db.relationship("Post", back_populates="session_requests")
    requester = db.relationship("User", back_populates="sent_requests")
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
        if self.method == "card":
            return f"{self.card_brand} ending {self.card_last4}"
        return f"PayPal ({self.paypal_email})"


class Report(db.Model):
    """A member flags a listing as inappropriate (FR-20). One report per member and listing."""
    __tablename__ = "reports"
    __table_args__ = (db.UniqueConstraint("post_id", "reporter_id", name="uq_reports_post_reporter"),)
    id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey("posts.id"), nullable=False, index=True)
    reporter_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    reason = db.Column(db.String(500), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    post = db.relationship("Post", back_populates="reports")
    reporter = db.relationship("User", back_populates="reports")


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
