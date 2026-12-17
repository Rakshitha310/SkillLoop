from flask import Flask, render_template

from config import Config

from .extensions import csrf, db, login_manager, migrate

ERROR_TEXT = {
    400: ("Something was wrong with that request", "The form may have expired. Refresh the page and try again."),
    403: ("You can't do that", "Only the owner of this item can change it."),
    404: ("Page not found", "That page or post doesn't exist, or it has been deleted."),
    500: ("Something went wrong", "An unexpected error happened on our side. Please try again in a moment."),
}


def create_app(config_class=Config):
    # CSS lives in public/ so Vercel serves it from its CDN; Flask serves the same folder locally and in Docker.
    app = Flask(__name__, static_folder="../public/static", static_url_path="/static")
    app.config.from_object(config_class)
    for key in ("SECRET_KEY", "SQLALCHEMY_DATABASE_URI"):
        if not app.config.get(key):
            raise RuntimeError(f"{key} is not configured. Copy .env.example to .env and fill it in.")

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    from . import models  # noqa: F401  registers models with SQLAlchemy and Alembic
    from .routes import auth, main, payments, posts, sessions

    for bp in (main.bp, auth.bp, posts.bp, sessions.bp, payments.bp):
        app.register_blueprint(bp)

    @app.context_processor
    def nav_counts():
        """Pending incoming requests for the navigation badge (FR-17)."""
        from flask_login import current_user

        from .services.sessions import pending_incoming_count
        if current_user.is_authenticated:
            return {"pending_count": pending_incoming_count(current_user)}
        return {"pending_count": 0}

    def error_page(error):
        heading, text = ERROR_TEXT.get(error.code, ("Error", error.description))
        return render_template("errors.html", code=error.code, heading=heading, text=text), error.code

    for code in (400, 403, 404, 500):
        app.register_error_handler(code, error_page)

    return app
