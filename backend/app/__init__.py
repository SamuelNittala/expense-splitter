import logging
import time

from flask import Flask, g, request
from flask_cors import CORS

from app.config import Config
from app.errors import register_error_handlers
from app.extensions import db


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_object(config or Config)

    _configure_logging(app)

    db.init_app(app)
    CORS(app)
    register_error_handlers(app)

    from app.routes.auth import auth_bp
    from app.routes.groups import groups_bp
    from app.routes.expenses import expenses_bp
    from app.routes.settlements import settlements_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(groups_bp, url_prefix="/api/groups")
    app.register_blueprint(expenses_bp, url_prefix="/api/groups")
    app.register_blueprint(settlements_bp, url_prefix="/api/groups")

    @app.before_request
    def before_request():
        g.start_time = time.time()

    @app.after_request
    def after_request(response):
        duration_ms = (time.time() - g.get("start_time", time.time())) * 1000
        logger = logging.getLogger("app.request")
        logger.info(
            "request_completed",
            extra={
                "method": request.method,
                "path": request.path,
                "status": response.status_code,
                "duration_ms": round(duration_ms, 2),
                "user_id": getattr(g, "current_user_id", None),
            },
        )
        return response

    return app


def _configure_logging(app):
    logging.basicConfig(
        level=logging.INFO,
        format='{"time":"%(asctime)s","level":"%(levelname)s","logger":"%(name)s","message":"%(message)s"}',
    )
