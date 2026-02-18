import logging
import uuid

from flask import jsonify
from marshmallow import ValidationError

logger = logging.getLogger(__name__)


class AppError(Exception):
    def __init__(self, code: str, message: str, status: int = 400, details: list | None = None):
        self.code = code
        self.message = message
        self.status = status
        self.details = details or []


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(error):
        correlation_id = str(uuid.uuid4())[:8]
        logger.warning(
            "app_error",
            extra={"error_code": error.code, "error_message": error.message, "correlation_id": correlation_id},
        )
        return jsonify({
            "error": {
                "code": error.code,
                "message": error.message,
                "details": error.details,
                "correlation_id": correlation_id,
            }
        }), error.status

    @app.errorhandler(ValidationError)
    def handle_validation_error(error):
        correlation_id = str(uuid.uuid4())[:8]
        return jsonify({
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Invalid input",
                "details": error.messages,
                "correlation_id": correlation_id,
            }
        }), 400

    @app.errorhandler(404)
    def handle_not_found(error):
        correlation_id = str(uuid.uuid4())[:8]
        return jsonify({
            "error": {
                "code": "NOT_FOUND",
                "message": "Resource not found",
                "correlation_id": correlation_id,
            }
        }), 404
