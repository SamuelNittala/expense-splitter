import datetime

import bcrypt
import jwt
from flask import current_app
from sqlalchemy.exc import IntegrityError

from app.errors import AppError
from app.extensions import db
from app.models.user import User


class AuthError(AppError):
    pass


class AuthService:
    @staticmethod
    def register(email: str, password: str, name: str) -> User:
        password_hash = bcrypt.hashpw(
            password.encode("utf-8"), bcrypt.gensalt()
        ).decode("utf-8")

        user = User(email=email, password_hash=password_hash, name=name)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise AuthError(
                code="DUPLICATE_EMAIL",
                message="A user with this email already exists",
                status=409,
            )
        return user

    @staticmethod
    def login(email: str, password: str) -> str:
        user = User.query.filter_by(email=email).first()
        if user is None:
            raise AuthError(
                code="INVALID_CREDENTIALS",
                message="Invalid email or password",
                status=401,
            )

        if not bcrypt.checkpw(
            password.encode("utf-8"), user.password_hash.encode("utf-8")
        ):
            raise AuthError(
                code="INVALID_CREDENTIALS",
                message="Invalid email or password",
                status=401,
            )

        expiry = current_app.config.get("JWT_EXPIRY_SECONDS", 3600)
        payload = {
            "user_id": user.id,
            "exp": datetime.datetime.now(datetime.timezone.utc)
            + datetime.timedelta(seconds=expiry),
        }
        token = jwt.encode(payload, current_app.config["SECRET_KEY"], algorithm="HS256")
        return token

    @staticmethod
    def verify_token(token: str) -> int:
        try:
            payload = jwt.decode(
                token, current_app.config["SECRET_KEY"], algorithms=["HS256"]
            )
            return payload["user_id"]
        except (jwt.InvalidTokenError, KeyError):
            raise AuthError(
                code="INVALID_TOKEN",
                message="Invalid or expired token",
                status=401,
            )
