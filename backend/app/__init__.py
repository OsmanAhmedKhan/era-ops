import logging
import os
from flask import Flask
from app.core.config import CONFIG_MAP
from app.core.extensions import db, migrate, cors, limiter
from app.core.errors import register_error_handlers
from app.core.cli import register_cli_commands
from app.api.health import health_bp
from app.api.v1.users import users_bp
from app.api.v1.incidents import incidents_bp
from app.api.v1.comments import comments_bp
from app.api.v1.audit import audit_bp
from app.api.v1.notifications import notifications_bp
from app.api.v1.dashboard import dashboard_bp
import app.models  # noqa: F401 - ensures Alembic sees all models


def create_app(config_name: str | None = None) -> Flask:
    env = config_name or os.getenv("FLASK_ENV", "development")
    app = Flask(__name__)
    app.config.from_object(CONFIG_MAP.get(env, CONFIG_MAP["development"]))

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    db.init_app(app)
    migrate.init_app(app, db)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=True,
    )
    limiter.init_app(app)

    @app.after_request
    def add_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    app.register_blueprint(health_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(incidents_bp)
    app.register_blueprint(comments_bp)
    app.register_blueprint(audit_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(dashboard_bp)
    register_error_handlers(app)
    register_cli_commands(app)

    return app