from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager

CATEGORIES = ["Languages", "Music", "Programming", "Cooking", "Fitness", "Art", "Crafts", "Business", "Other"]
KINDS = ["offer", "request"]
LEVELS = ["beginner", "intermediate", "advanced"]
MODES = ["online", "in-person", "both"]
STATUSES = ["pending", "accepted", "declined"]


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


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
