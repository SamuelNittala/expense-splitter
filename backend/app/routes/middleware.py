from functools import wraps

from flask import g, request

from app.services.auth import AuthError, AuthService


def require_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            raise AuthError(
                code="MISSING_TOKEN",
                message="Authorization header with Bearer token required",
                status=401,
            )
        token = auth_header[7:]
        g.current_user_id = AuthService.verify_token(token)
        return f(*args, **kwargs)
    return decorated
