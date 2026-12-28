"""Application factory: builds and configures the Flask app."""
import os
import secrets

from flask import Flask, abort, render_template, request, session

from . import database


def _secret_key(folder):
    """Create a random key once and reuse it, so it is never written in the code."""
    path = os.path.join(folder, ".secret_key")
    if not os.path.exists(path):
        with open(path, "w") as handle:
            handle.write(secrets.token_hex(32))
    with open(path) as handle:
        return handle.read().strip()


def create_app(config=None):
    app = Flask(__name__)
    project = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    app.config.update(
        DATABASE=os.environ.get("GREENLEAF_DB", os.path.join(project, "greenleaf.db")),
        MAX_CONTENT_LENGTH=2 * 1024 * 1024,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    if config:
        app.config.update(config)
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or _secret_key(project)

    database.init_db(app.config["DATABASE"])
    app.teardown_appcontext(database.close_db)

    from .routes import auth, billing, dashboard, products, reports
    for module in (auth, dashboard, products, billing, reports):
        app.register_blueprint(module.bp)

    def csrf_token():
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(16)
        return session["csrf"]

    app.jinja_env.globals["csrf_token"] = csrf_token
    app.jinja_env.filters["money"] = lambda value: f"₹{value:,.2f}"

    @app.before_request
    def check_csrf():
        """Stop other websites from submitting our forms."""
        if request.method == "POST" and not app.config.get("TESTING"):
            if request.form.get("csrf") != session.get("csrf"):
                abort(400)

    def error_page(error):
        messages = {
            400: "That request was not valid. Reload the page and try again.",
            403: "You do not have permission to open this page.",
            404: "We could not find that page.",
            413: "That file is too large (limit 2 MB).",
            500: "Something went wrong on our side. Please try again.",
        }
        code = getattr(error, "code", 500)
        return render_template("error.html", code=code, message=messages.get(code, "Error")), code

    for code in (400, 403, 404, 413, 500):
        app.register_error_handler(code, error_page)

    return app
