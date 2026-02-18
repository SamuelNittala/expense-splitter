import pytest

from app.errors import AppError
from app.services.auth import AuthService


class TestRegister:
    def test_creates_user(self, app):
        user = AuthService.register("alice@example.com", "password123", "Alice")
        assert user.id is not None
        assert user.email == "alice@example.com"
        assert user.name == "Alice"
        assert user.password_hash != "password123"

    def test_duplicate_email_raises(self, app):
        AuthService.register("alice@example.com", "password123", "Alice")
        with pytest.raises(AppError) as exc_info:
            AuthService.register("alice@example.com", "password456", "Alice2")
        assert exc_info.value.status == 409


class TestLogin:
    def test_returns_token(self, app):
        AuthService.register("alice@example.com", "password123", "Alice")
        token = AuthService.login("alice@example.com", "password123")
        assert isinstance(token, str)
        assert len(token) > 0

    def test_wrong_password_raises(self, app):
        AuthService.register("alice@example.com", "password123", "Alice")
        with pytest.raises(AppError) as exc_info:
            AuthService.login("alice@example.com", "wrongpassword")
        assert exc_info.value.status == 401

    def test_unknown_email_raises(self, app):
        with pytest.raises(AppError) as exc_info:
            AuthService.login("nobody@example.com", "password123")
        assert exc_info.value.status == 401


class TestVerifyToken:
    def test_valid_token_returns_user_id(self, app):
        user = AuthService.register("alice@example.com", "password123", "Alice")
        token = AuthService.login("alice@example.com", "password123")
        user_id = AuthService.verify_token(token)
        assert user_id == user.id

    def test_garbage_token_raises(self, app):
        with pytest.raises(AppError) as exc_info:
            AuthService.verify_token("garbage.token.here")
        assert exc_info.value.status == 401
