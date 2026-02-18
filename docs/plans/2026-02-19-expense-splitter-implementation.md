# Expense Splitter Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a group expense splitting app where users create groups, log shared expenses, view balances, and record payments.

**Architecture:** Strict client-server separation. Flask API with SQLAlchemy/Marshmallow serves REST endpoints. React frontend with React Query consumes the API. SQLite database. TDD throughout.

**Tech Stack:** Python 3.12+, Flask, SQLAlchemy, Marshmallow, PyJWT, bcrypt, pytest | React 18, React Router, React Query (TanStack Query), Vite, Vitest

**Design doc:** `docs/plans/2026-02-19-expense-splitter-design.md`

---

## Task 1: Backend Project Scaffolding

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/app/__init__.py`
- Create: `backend/app/config.py`
- Create: `backend/app/errors.py`
- Create: `backend/app/extensions.py`
- Create: `backend/app/models/__init__.py`
- Create: `backend/app/schemas/__init__.py`
- Create: `backend/app/routes/__init__.py`
- Create: `backend/app/services/__init__.py`
- Create: `backend/tests/__init__.py`
- Create: `backend/tests/conftest.py`

**Step 1: Create pyproject.toml with dependencies**

```toml
[project]
name = "expense-splitter-api"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "flask>=3.1,<4",
    "flask-sqlalchemy>=3.1,<4",
    "flask-cors>=5,<6",
    "marshmallow>=3.23,<4",
    "pyjwt>=2.10,<3",
    "bcrypt>=4.2,<5",
]

[project.optional-dependencies]
dev = [
    "pytest>=8,<9",
    "pytest-cov>=6,<7",
]

[build-system]
requires = ["setuptools>=75"]
build-backend = "setuptools.backends._legacy:_Backend"
```

**Step 2: Create config.py**

```python
import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///expense_splitter.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_EXPIRY_SECONDS = 3600


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SECRET_KEY = "test-secret-key"
```

**Step 3: Create extensions.py**

Shared extensions to avoid circular imports.

```python
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
```

**Step 4: Create errors.py**

```python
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
            extra={"code": error.code, "message": error.message, "correlation_id": correlation_id},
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
        return jsonify({
            "error": {"code": "NOT_FOUND", "message": "Resource not found"}
        }), 404
```

**Step 5: Create app factory (__init__.py)**

```python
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
```

Note: The blueprint imports will fail until we create the route files. That's fine - we'll create stub blueprints next.

**Step 6: Create stub route blueprints**

Create four files with minimal blueprints so the app factory doesn't crash:

`backend/app/routes/auth.py`:
```python
from flask import Blueprint

auth_bp = Blueprint("auth", __name__)
```

`backend/app/routes/groups.py`:
```python
from flask import Blueprint

groups_bp = Blueprint("groups", __name__)
```

`backend/app/routes/expenses.py`:
```python
from flask import Blueprint

expenses_bp = Blueprint("expenses", __name__)
```

`backend/app/routes/settlements.py`:
```python
from flask import Blueprint

settlements_bp = Blueprint("settlements", __name__)
```

**Step 7: Create test conftest.py**

```python
import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db as _db


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        _db.create_all()
        yield app
        _db.session.rollback()
        _db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app):
    return _db
```

**Step 8: Write smoke test and verify it passes**

Create `backend/tests/test_app.py`:
```python
def test_app_creates_successfully(app):
    assert app is not None
    assert app.config["TESTING"] is True


def test_404_returns_json(client):
    response = client.get("/nonexistent")
    assert response.status_code == 404
    data = response.get_json()
    assert data["error"]["code"] == "NOT_FOUND"
```

Run: `cd backend && pip install -e ".[dev]" && pytest tests/test_app.py -v`
Expected: 2 PASS

**Step 9: Commit**

```bash
git add backend/
git commit -m "feat: backend scaffolding with Flask app factory, config, error handling, and test fixtures"
```

---

## Task 2: User Model and Auth Service

**Files:**
- Create: `backend/app/models/user.py`
- Modify: `backend/app/models/__init__.py`
- Create: `backend/app/services/auth.py`
- Create: `backend/app/schemas/auth.py`
- Create: `backend/tests/test_auth_service.py`

**Step 1: Write failing tests for auth service**

Create `backend/tests/test_auth_service.py`:
```python
import pytest

from app.services.auth import AuthService, AuthError


class TestRegister:
    def test_register_creates_user(self, app):
        with app.app_context():
            user = AuthService.register("alice@example.com", "password123", "Alice")
            assert user.email == "alice@example.com"
            assert user.name == "Alice"
            assert user.password_hash != "password123"

    def test_register_duplicate_email_raises(self, app):
        with app.app_context():
            AuthService.register("alice@example.com", "password123", "Alice")
            with pytest.raises(AuthError, match="Email already registered"):
                AuthService.register("alice@example.com", "other", "Alice2")


class TestLogin:
    def test_login_returns_token(self, app):
        with app.app_context():
            AuthService.register("alice@example.com", "password123", "Alice")
            token = AuthService.login("alice@example.com", "password123")
            assert isinstance(token, str)
            assert len(token) > 0

    def test_login_wrong_password_raises(self, app):
        with app.app_context():
            AuthService.register("alice@example.com", "password123", "Alice")
            with pytest.raises(AuthError, match="Invalid credentials"):
                AuthService.login("alice@example.com", "wrong")

    def test_login_unknown_email_raises(self, app):
        with app.app_context():
            with pytest.raises(AuthError, match="Invalid credentials"):
                AuthService.login("nobody@example.com", "password123")


class TestVerifyToken:
    def test_verify_valid_token(self, app):
        with app.app_context():
            user = AuthService.register("alice@example.com", "password123", "Alice")
            token = AuthService.login("alice@example.com", "password123")
            user_id = AuthService.verify_token(token)
            assert user_id == user.id

    def test_verify_invalid_token_raises(self, app):
        with app.app_context():
            with pytest.raises(AuthError, match="Invalid token"):
                AuthService.verify_token("garbage-token")
```

**Step 2: Run tests to verify they fail**

Run: `cd backend && pytest tests/test_auth_service.py -v`
Expected: FAIL (ImportError - module doesn't exist yet)

**Step 3: Implement User model**

Create `backend/app/models/user.py`:
```python
from datetime import datetime, timezone

from app.extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
```

Update `backend/app/models/__init__.py`:
```python
from app.models.user import User

__all__ = ["User"]
```

**Step 4: Implement AuthService**

Create `backend/app/services/auth.py`:
```python
import datetime

import bcrypt
import jwt
from flask import current_app

from app.errors import AppError
from app.extensions import db
from app.models.user import User


class AuthError(AppError):
    pass


class AuthService:
    @staticmethod
    def register(email: str, password: str, name: str) -> User:
        existing = User.query.filter_by(email=email).first()
        if existing:
            raise AuthError("DUPLICATE_EMAIL", "Email already registered", 409)

        password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        user = User(email=email, password_hash=password_hash, name=name)
        db.session.add(user)
        db.session.commit()
        return user

    @staticmethod
    def login(email: str, password: str) -> str:
        user = User.query.filter_by(email=email).first()
        if not user or not bcrypt.checkpw(password.encode(), user.password_hash.encode()):
            raise AuthError("INVALID_CREDENTIALS", "Invalid credentials", 401)

        payload = {
            "user_id": user.id,
            "exp": datetime.datetime.now(datetime.timezone.utc)
            + datetime.timedelta(seconds=current_app.config["JWT_EXPIRY_SECONDS"]),
        }
        return jwt.encode(payload, current_app.config["SECRET_KEY"], algorithm="HS256")

    @staticmethod
    def verify_token(token: str) -> int:
        try:
            payload = jwt.decode(token, current_app.config["SECRET_KEY"], algorithms=["HS256"])
            return payload["user_id"]
        except jwt.InvalidTokenError:
            raise AuthError("INVALID_TOKEN", "Invalid token", 401)
```

**Step 5: Run tests to verify they pass**

Run: `cd backend && pytest tests/test_auth_service.py -v`
Expected: All 6 PASS

**Step 6: Create auth schemas**

Create `backend/app/schemas/auth.py`:
```python
from marshmallow import Schema, fields, validate


class RegisterSchema(Schema):
    email = fields.Email(required=True)
    password = fields.String(required=True, validate=validate.Length(min=8, max=128))
    name = fields.String(required=True, validate=validate.Length(min=1, max=255))


class LoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.String(required=True)


class UserResponseSchema(Schema):
    id = fields.Integer(dump_only=True)
    email = fields.Email(dump_only=True)
    name = fields.String(dump_only=True)
    created_at = fields.DateTime(dump_only=True)
```

**Step 7: Commit**

```bash
git add backend/app/models/ backend/app/services/auth.py backend/app/schemas/auth.py backend/tests/test_auth_service.py
git commit -m "feat: User model and AuthService with register, login, token verification"
```

---

## Task 3: Auth Routes

**Files:**
- Modify: `backend/app/routes/auth.py`
- Create: `backend/app/routes/middleware.py`
- Create: `backend/tests/test_auth_routes.py`

**Step 1: Write failing tests for auth routes**

Create `backend/tests/test_auth_routes.py`:
```python
import pytest


class TestRegister:
    def test_register_success(self, client):
        response = client.post("/api/auth/register", json={
            "email": "alice@example.com",
            "password": "password123",
            "name": "Alice",
        })
        assert response.status_code == 201
        data = response.get_json()
        assert data["email"] == "alice@example.com"
        assert data["name"] == "Alice"
        assert "password" not in data
        assert "password_hash" not in data

    def test_register_invalid_email(self, client):
        response = client.post("/api/auth/register", json={
            "email": "not-an-email",
            "password": "password123",
            "name": "Alice",
        })
        assert response.status_code == 400
        assert response.get_json()["error"]["code"] == "VALIDATION_ERROR"

    def test_register_short_password(self, client):
        response = client.post("/api/auth/register", json={
            "email": "alice@example.com",
            "password": "short",
            "name": "Alice",
        })
        assert response.status_code == 400

    def test_register_duplicate_email(self, client):
        client.post("/api/auth/register", json={
            "email": "alice@example.com",
            "password": "password123",
            "name": "Alice",
        })
        response = client.post("/api/auth/register", json={
            "email": "alice@example.com",
            "password": "password456",
            "name": "Alice2",
        })
        assert response.status_code == 409


class TestLogin:
    def test_login_success(self, client):
        client.post("/api/auth/register", json={
            "email": "alice@example.com",
            "password": "password123",
            "name": "Alice",
        })
        response = client.post("/api/auth/login", json={
            "email": "alice@example.com",
            "password": "password123",
        })
        assert response.status_code == 200
        assert "token" in response.get_json()

    def test_login_wrong_password(self, client):
        client.post("/api/auth/register", json={
            "email": "alice@example.com",
            "password": "password123",
            "name": "Alice",
        })
        response = client.post("/api/auth/login", json={
            "email": "alice@example.com",
            "password": "wrong",
        })
        assert response.status_code == 401


class TestMe:
    def test_me_authenticated(self, client):
        client.post("/api/auth/register", json={
            "email": "alice@example.com",
            "password": "password123",
            "name": "Alice",
        })
        login_resp = client.post("/api/auth/login", json={
            "email": "alice@example.com",
            "password": "password123",
        })
        token = login_resp.get_json()["token"]
        response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        assert response.get_json()["email"] == "alice@example.com"

    def test_me_unauthenticated(self, client):
        response = client.get("/api/auth/me")
        assert response.status_code == 401
```

**Step 2: Run to verify failure**

Run: `cd backend && pytest tests/test_auth_routes.py -v`
Expected: FAIL (routes not implemented)

**Step 3: Create auth middleware**

Create `backend/app/routes/middleware.py`:
```python
from functools import wraps

from flask import g, request

from app.services.auth import AuthService, AuthError


def require_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            raise AuthError("MISSING_TOKEN", "Authorization header required", 401)

        token = auth_header.split(" ", 1)[1]
        g.current_user_id = AuthService.verify_token(token)
        return f(*args, **kwargs)

    return decorated
```

**Step 4: Implement auth routes**

Replace `backend/app/routes/auth.py`:
```python
from flask import Blueprint, g, jsonify, request
from marshmallow import ValidationError

from app.models.user import User
from app.routes.middleware import require_auth
from app.schemas.auth import LoginSchema, RegisterSchema, UserResponseSchema
from app.services.auth import AuthService

auth_bp = Blueprint("auth", __name__)

register_schema = RegisterSchema()
login_schema = LoginSchema()
user_response_schema = UserResponseSchema()


@auth_bp.route("/register", methods=["POST"])
def register():
    data = register_schema.load(request.get_json())
    user = AuthService.register(data["email"], data["password"], data["name"])
    return jsonify(user_response_schema.dump(user)), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = login_schema.load(request.get_json())
    token = AuthService.login(data["email"], data["password"])
    return jsonify({"token": token}), 200


@auth_bp.route("/me", methods=["GET"])
@require_auth
def me():
    user = User.query.get(g.current_user_id)
    return jsonify(user_response_schema.dump(user)), 200
```

**Step 5: Run tests to verify they pass**

Run: `cd backend && pytest tests/test_auth_routes.py -v`
Expected: All 7 PASS

**Step 6: Commit**

```bash
git add backend/app/routes/ backend/tests/test_auth_routes.py
git commit -m "feat: auth routes (register, login, me) with JWT middleware"
```

---

## Task 4: Group Model and Routes

**Files:**
- Create: `backend/app/models/group.py`
- Modify: `backend/app/models/__init__.py`
- Create: `backend/app/schemas/group.py`
- Modify: `backend/app/routes/groups.py`
- Create: `backend/tests/test_group_routes.py`
- Modify: `backend/tests/conftest.py` (add auth helper)

**Step 1: Add auth helper to conftest**

Add to `backend/tests/conftest.py`:
```python
@pytest.fixture
def auth_headers(client):
    """Register a user and return auth headers."""
    def _auth_headers(email="alice@example.com", name="Alice"):
        client.post("/api/auth/register", json={
            "email": email,
            "password": "password123",
            "name": name,
        })
        resp = client.post("/api/auth/login", json={
            "email": email,
            "password": "password123",
        })
        token = resp.get_json()["token"]
        return {"Authorization": f"Bearer {token}"}
    return _auth_headers
```

**Step 2: Write failing tests for group routes**

Create `backend/tests/test_group_routes.py`:
```python
class TestCreateGroup:
    def test_create_group(self, client, auth_headers):
        headers = auth_headers()
        response = client.post("/api/groups", json={"name": "Trip to Paris"}, headers=headers)
        assert response.status_code == 201
        data = response.get_json()
        assert data["name"] == "Trip to Paris"
        assert len(data["members"]) == 1  # Creator is auto-added

    def test_create_group_unauthenticated(self, client):
        response = client.post("/api/groups", json={"name": "Trip"})
        assert response.status_code == 401

    def test_create_group_missing_name(self, client, auth_headers):
        response = client.post("/api/groups", json={}, headers=auth_headers())
        assert response.status_code == 400


class TestListGroups:
    def test_list_own_groups(self, client, auth_headers):
        headers = auth_headers()
        client.post("/api/groups", json={"name": "Group 1"}, headers=headers)
        client.post("/api/groups", json={"name": "Group 2"}, headers=headers)
        response = client.get("/api/groups", headers=headers)
        assert response.status_code == 200
        assert len(response.get_json()) == 2

    def test_list_groups_excludes_others(self, client, auth_headers):
        auth_headers("alice@example.com", "Alice")
        headers_bob = auth_headers("bob@example.com", "Bob")
        client.post("/api/groups", json={"name": "Bob's Group"}, headers=headers_bob)
        headers_alice = auth_headers("alice@example.com", "Alice")
        # Alice re-login needed since auth_headers registers fresh
        # Actually, auth_headers creates new users, so Alice's groups = 0
        response = client.get("/api/groups", headers=headers_bob)
        assert len(response.get_json()) == 1


class TestGetGroup:
    def test_get_group_detail(self, client, auth_headers):
        headers = auth_headers()
        create_resp = client.post("/api/groups", json={"name": "Trip"}, headers=headers)
        group_id = create_resp.get_json()["id"]
        response = client.get(f"/api/groups/{group_id}", headers=headers)
        assert response.status_code == 200
        assert response.get_json()["name"] == "Trip"

    def test_get_group_non_member(self, client, auth_headers):
        headers_alice = auth_headers("alice@example.com", "Alice")
        create_resp = client.post("/api/groups", json={"name": "Trip"}, headers=headers_alice)
        group_id = create_resp.get_json()["id"]
        headers_bob = auth_headers("bob@example.com", "Bob")
        response = client.get(f"/api/groups/{group_id}", headers=headers_bob)
        assert response.status_code == 403


class TestAddMember:
    def test_add_member_by_email(self, client, auth_headers):
        headers_alice = auth_headers("alice@example.com", "Alice")
        auth_headers("bob@example.com", "Bob")  # Register Bob
        create_resp = client.post("/api/groups", json={"name": "Trip"}, headers=headers_alice)
        group_id = create_resp.get_json()["id"]
        response = client.post(
            f"/api/groups/{group_id}/members",
            json={"email": "bob@example.com"},
            headers=headers_alice,
        )
        assert response.status_code == 201

    def test_add_nonexistent_user(self, client, auth_headers):
        headers = auth_headers()
        create_resp = client.post("/api/groups", json={"name": "Trip"}, headers=headers)
        group_id = create_resp.get_json()["id"]
        response = client.post(
            f"/api/groups/{group_id}/members",
            json={"email": "nobody@example.com"},
            headers=headers,
        )
        assert response.status_code == 404


class TestRemoveMember:
    def test_remove_member(self, client, auth_headers):
        headers_alice = auth_headers("alice@example.com", "Alice")
        auth_headers("bob@example.com", "Bob")
        create_resp = client.post("/api/groups", json={"name": "Trip"}, headers=headers_alice)
        group_id = create_resp.get_json()["id"]
        client.post(
            f"/api/groups/{group_id}/members",
            json={"email": "bob@example.com"},
            headers=headers_alice,
        )
        # Get Bob's user ID
        group_resp = client.get(f"/api/groups/{group_id}", headers=headers_alice)
        members = group_resp.get_json()["members"]
        bob_member = [m for m in members if m["name"] == "Bob"][0]
        response = client.delete(
            f"/api/groups/{group_id}/members/{bob_member['user_id']}",
            headers=headers_alice,
        )
        assert response.status_code == 200
```

**Step 3: Run to verify failure**

Run: `cd backend && pytest tests/test_group_routes.py -v`
Expected: FAIL

**Step 4: Create Group model**

Create `backend/app/models/group.py`:
```python
from datetime import datetime, timezone

from app.extensions import db


class Group(db.Model):
    __tablename__ = "groups"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    members = db.relationship("GroupMember", backref="group", lazy="joined", cascade="all, delete-orphan")
    creator = db.relationship("User", foreign_keys=[created_by])


class GroupMember(db.Model):
    __tablename__ = "group_members"

    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey("groups.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    joined_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    user = db.relationship("User", foreign_keys=[user_id])

    __table_args__ = (db.UniqueConstraint("group_id", "user_id"),)
```

Update `backend/app/models/__init__.py`:
```python
from app.models.user import User
from app.models.group import Group, GroupMember

__all__ = ["User", "Group", "GroupMember"]
```

**Step 5: Create group schemas**

Create `backend/app/schemas/group.py`:
```python
from marshmallow import Schema, fields, validate


class CreateGroupSchema(Schema):
    name = fields.String(required=True, validate=validate.Length(min=1, max=255))


class AddMemberSchema(Schema):
    email = fields.Email(required=True)


class MemberResponseSchema(Schema):
    user_id = fields.Integer(attribute="user_id")
    name = fields.String(attribute="user.name")
    email = fields.String(attribute="user.email")
    joined_at = fields.DateTime()


class GroupResponseSchema(Schema):
    id = fields.Integer()
    name = fields.String()
    created_by = fields.Integer()
    created_at = fields.DateTime()
    members = fields.Nested(MemberResponseSchema, many=True)


class GroupListSchema(Schema):
    id = fields.Integer()
    name = fields.String()
    created_at = fields.DateTime()
    member_count = fields.Method("get_member_count")

    def get_member_count(self, obj):
        return len(obj.members)
```

**Step 6: Implement group routes**

Replace `backend/app/routes/groups.py`:
```python
from flask import Blueprint, g, jsonify, request

from app.errors import AppError
from app.extensions import db
from app.models.group import Group, GroupMember
from app.models.user import User
from app.routes.middleware import require_auth
from app.schemas.group import (
    AddMemberSchema,
    CreateGroupSchema,
    GroupListSchema,
    GroupResponseSchema,
)

groups_bp = Blueprint("groups", __name__)

create_group_schema = CreateGroupSchema()
add_member_schema = AddMemberSchema()
group_response_schema = GroupResponseSchema()
group_list_schema = GroupListSchema(many=True)


def _require_membership(group_id: int) -> Group:
    group = Group.query.get(group_id)
    if not group:
        raise AppError("NOT_FOUND", "Group not found", 404)
    is_member = any(m.user_id == g.current_user_id for m in group.members)
    if not is_member:
        raise AppError("FORBIDDEN", "You are not a member of this group", 403)
    return group


@groups_bp.route("", methods=["POST"])
@require_auth
def create_group():
    data = create_group_schema.load(request.get_json())
    group = Group(name=data["name"], created_by=g.current_user_id)
    db.session.add(group)
    db.session.flush()
    member = GroupMember(group_id=group.id, user_id=g.current_user_id)
    db.session.add(member)
    db.session.commit()
    return jsonify(group_response_schema.dump(group)), 201


@groups_bp.route("", methods=["GET"])
@require_auth
def list_groups():
    groups = (
        Group.query
        .join(GroupMember)
        .filter(GroupMember.user_id == g.current_user_id)
        .all()
    )
    return jsonify(group_list_schema.dump(groups)), 200


@groups_bp.route("/<int:group_id>", methods=["GET"])
@require_auth
def get_group(group_id):
    group = _require_membership(group_id)
    return jsonify(group_response_schema.dump(group)), 200


@groups_bp.route("/<int:group_id>/members", methods=["POST"])
@require_auth
def add_member(group_id):
    group = _require_membership(group_id)
    data = add_member_schema.load(request.get_json())
    user = User.query.filter_by(email=data["email"]).first()
    if not user:
        raise AppError("NOT_FOUND", "User not found", 404)
    existing = GroupMember.query.filter_by(group_id=group_id, user_id=user.id).first()
    if existing:
        raise AppError("ALREADY_MEMBER", "User is already a member", 409)
    member = GroupMember(group_id=group_id, user_id=user.id)
    db.session.add(member)
    db.session.commit()
    return jsonify({"message": "Member added"}), 201


@groups_bp.route("/<int:group_id>/members/<int:user_id>", methods=["DELETE"])
@require_auth
def remove_member(group_id, user_id):
    _require_membership(group_id)
    member = GroupMember.query.filter_by(group_id=group_id, user_id=user_id).first()
    if not member:
        raise AppError("NOT_FOUND", "Member not found", 404)
    db.session.delete(member)
    db.session.commit()
    return jsonify({"message": "Member removed"}), 200
```

**Step 7: Run tests**

Run: `cd backend && pytest tests/test_group_routes.py -v`
Expected: All PASS

**Step 8: Commit**

```bash
git add backend/
git commit -m "feat: Group model and CRUD routes with membership enforcement"
```

---

## Task 5: Expense Model and Split Service

**Files:**
- Create: `backend/app/models/expense.py`
- Modify: `backend/app/models/__init__.py`
- Create: `backend/app/services/splits.py`
- Create: `backend/tests/test_splits_service.py`

**Step 1: Write failing tests for split logic**

This is the core domain logic. Tests first.

Create `backend/tests/test_splits_service.py`:
```python
import pytest

from app.services.splits import calculate_equal_split, SplitError


class TestEqualSplit:
    def test_split_evenly_divisible(self):
        """$10.00 among 2 people = 500 cents each."""
        splits = calculate_equal_split(1000, [1, 2])
        assert splits == {1: 500, 2: 500}
        assert sum(splits.values()) == 1000

    def test_split_with_remainder(self):
        """$10.00 among 3 people = 334 + 333 + 333 cents."""
        splits = calculate_equal_split(1000, [1, 2, 3])
        assert sum(splits.values()) == 1000
        assert set(splits.values()) == {333, 334}
        # First members get the extra cents
        assert splits[1] == 334

    def test_split_one_cent_among_three(self):
        """1 cent among 3 - only first person gets it."""
        splits = calculate_equal_split(1, [1, 2, 3])
        assert splits == {1: 1, 2: 0, 3: 0}
        assert sum(splits.values()) == 1

    def test_split_single_person(self):
        splits = calculate_equal_split(1000, [1])
        assert splits == {1: 1000}

    def test_split_zero_amount_raises(self):
        with pytest.raises(SplitError, match="Amount must be positive"):
            calculate_equal_split(0, [1, 2])

    def test_split_negative_amount_raises(self):
        with pytest.raises(SplitError, match="Amount must be positive"):
            calculate_equal_split(-100, [1, 2])

    def test_split_empty_members_raises(self):
        with pytest.raises(SplitError, match="At least one member required"):
            calculate_equal_split(1000, [])

    def test_split_always_sums_to_total(self):
        """Property: splits always sum to exact total, for various amounts and member counts."""
        for amount in [1, 7, 100, 999, 10000, 99999]:
            for num_members in range(1, 6):
                members = list(range(1, num_members + 1))
                splits = calculate_equal_split(amount, members)
                assert sum(splits.values()) == amount, f"Failed for amount={amount}, members={num_members}"
```

**Step 2: Run to verify failure**

Run: `cd backend && pytest tests/test_splits_service.py -v`
Expected: FAIL (ImportError)

**Step 3: Implement split service**

Create `backend/app/services/splits.py`:
```python
from app.errors import AppError


class SplitError(AppError):
    pass


def calculate_equal_split(total_cents: int, member_ids: list[int]) -> dict[int, int]:
    """Split total_cents equally among members. Remainder distributed one cent at a time."""
    if total_cents <= 0:
        raise SplitError("INVALID_AMOUNT", "Amount must be positive")
    if not member_ids:
        raise SplitError("NO_MEMBERS", "At least one member required")

    base = total_cents // len(member_ids)
    remainder = total_cents % len(member_ids)

    return {
        member_id: base + (1 if i < remainder else 0)
        for i, member_id in enumerate(member_ids)
    }
```

**Step 4: Run tests**

Run: `cd backend && pytest tests/test_splits_service.py -v`
Expected: All 8 PASS

**Step 5: Create Expense model**

Create `backend/app/models/expense.py`:
```python
from datetime import datetime, timezone

from app.extensions import db


class Expense(db.Model):
    __tablename__ = "expenses"

    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey("groups.id"), nullable=False)
    paid_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    amount = db.Column(db.Integer, nullable=False)  # cents
    description = db.Column(db.String(500), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    splits = db.relationship("ExpenseSplit", backref="expense", lazy="joined", cascade="all, delete-orphan")
    payer = db.relationship("User", foreign_keys=[paid_by])
    group = db.relationship("Group", backref="expenses")

    __table_args__ = (db.CheckConstraint("amount > 0", name="expense_amount_positive"),)


class ExpenseSplit(db.Model):
    __tablename__ = "expense_splits"

    id = db.Column(db.Integer, primary_key=True)
    expense_id = db.Column(db.Integer, db.ForeignKey("expenses.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    amount = db.Column(db.Integer, nullable=False)  # cents

    user = db.relationship("User", foreign_keys=[user_id])
```

Update `backend/app/models/__init__.py`:
```python
from app.models.user import User
from app.models.group import Group, GroupMember
from app.models.expense import Expense, ExpenseSplit

__all__ = ["User", "Group", "GroupMember", "Expense", "ExpenseSplit"]
```

**Step 6: Commit**

```bash
git add backend/
git commit -m "feat: Expense model and equal split service with cent-accurate distribution"
```

---

## Task 6: Expense Routes

**Files:**
- Create: `backend/app/schemas/expense.py`
- Modify: `backend/app/routes/expenses.py`
- Create: `backend/tests/test_expense_routes.py`

**Step 1: Write failing tests**

Create `backend/tests/test_expense_routes.py`:
```python
import pytest


@pytest.fixture
def group_with_members(client, auth_headers):
    """Create a group with Alice, Bob, and Charlie."""
    headers_alice = auth_headers("alice@example.com", "Alice")
    auth_headers("bob@example.com", "Bob")
    auth_headers("charlie@example.com", "Charlie")

    resp = client.post("/api/groups", json={"name": "Trip"}, headers=headers_alice)
    group_id = resp.get_json()["id"]

    client.post(f"/api/groups/{group_id}/members", json={"email": "bob@example.com"}, headers=headers_alice)
    client.post(f"/api/groups/{group_id}/members", json={"email": "charlie@example.com"}, headers=headers_alice)

    return {"group_id": group_id, "headers_alice": headers_alice}


class TestCreateExpense:
    def test_create_expense_equal_split(self, client, group_with_members):
        gid = group_with_members["group_id"]
        headers = group_with_members["headers_alice"]
        response = client.post(f"/api/groups/{gid}/expenses", json={
            "amount": 3000,  # $30.00
            "description": "Dinner",
        }, headers=headers)
        assert response.status_code == 201
        data = response.get_json()
        assert data["amount"] == 3000
        assert data["description"] == "Dinner"
        assert len(data["splits"]) == 3
        assert sum(s["amount"] for s in data["splits"]) == 3000

    def test_create_expense_non_member(self, client, auth_headers, group_with_members):
        gid = group_with_members["group_id"]
        headers_dave = auth_headers("dave@example.com", "Dave")
        response = client.post(f"/api/groups/{gid}/expenses", json={
            "amount": 1000,
            "description": "Coffee",
        }, headers=headers_dave)
        assert response.status_code == 403

    def test_create_expense_zero_amount(self, client, group_with_members):
        gid = group_with_members["group_id"]
        headers = group_with_members["headers_alice"]
        response = client.post(f"/api/groups/{gid}/expenses", json={
            "amount": 0,
            "description": "Nothing",
        }, headers=headers)
        assert response.status_code == 400


class TestListExpenses:
    def test_list_expenses(self, client, group_with_members):
        gid = group_with_members["group_id"]
        headers = group_with_members["headers_alice"]
        client.post(f"/api/groups/{gid}/expenses", json={"amount": 1000, "description": "Lunch"}, headers=headers)
        client.post(f"/api/groups/{gid}/expenses", json={"amount": 2000, "description": "Dinner"}, headers=headers)
        response = client.get(f"/api/groups/{gid}/expenses", headers=headers)
        assert response.status_code == 200
        assert len(response.get_json()) == 2


class TestDeleteExpense:
    def test_delete_expense(self, client, group_with_members):
        gid = group_with_members["group_id"]
        headers = group_with_members["headers_alice"]
        create_resp = client.post(f"/api/groups/{gid}/expenses", json={
            "amount": 1000, "description": "Lunch",
        }, headers=headers)
        expense_id = create_resp.get_json()["id"]
        response = client.delete(f"/api/groups/{gid}/expenses/{expense_id}", headers=headers)
        assert response.status_code == 200
        # Verify it's gone
        list_resp = client.get(f"/api/groups/{gid}/expenses", headers=headers)
        assert len(list_resp.get_json()) == 0
```

**Step 2: Run to verify failure**

Run: `cd backend && pytest tests/test_expense_routes.py -v`
Expected: FAIL

**Step 3: Create expense schemas**

Create `backend/app/schemas/expense.py`:
```python
from marshmallow import Schema, fields, validate


class CreateExpenseSchema(Schema):
    amount = fields.Integer(required=True, validate=validate.Range(min=1))
    description = fields.String(required=True, validate=validate.Length(min=1, max=500))


class SplitResponseSchema(Schema):
    user_id = fields.Integer()
    name = fields.String(attribute="user.name")
    amount = fields.Integer()


class ExpenseResponseSchema(Schema):
    id = fields.Integer()
    group_id = fields.Integer()
    paid_by = fields.Integer()
    payer_name = fields.Method("get_payer_name")
    amount = fields.Integer()
    description = fields.String()
    created_at = fields.DateTime()
    splits = fields.Nested(SplitResponseSchema, many=True)

    def get_payer_name(self, obj):
        return obj.payer.name if obj.payer else None
```

**Step 4: Implement expense routes**

Replace `backend/app/routes/expenses.py`:
```python
import logging

from flask import Blueprint, g, jsonify, request

from app.errors import AppError
from app.extensions import db
from app.models.expense import Expense, ExpenseSplit
from app.models.group import Group, GroupMember
from app.routes.middleware import require_auth
from app.schemas.expense import CreateExpenseSchema, ExpenseResponseSchema
from app.services.splits import calculate_equal_split

logger = logging.getLogger(__name__)

expenses_bp = Blueprint("expenses", __name__)

create_expense_schema = CreateExpenseSchema()
expense_response_schema = ExpenseResponseSchema()
expense_list_schema = ExpenseResponseSchema(many=True)


def _require_membership(group_id: int) -> Group:
    group = Group.query.get(group_id)
    if not group:
        raise AppError("NOT_FOUND", "Group not found", 404)
    is_member = any(m.user_id == g.current_user_id for m in group.members)
    if not is_member:
        raise AppError("FORBIDDEN", "You are not a member of this group", 403)
    return group


@expenses_bp.route("/<int:group_id>/expenses", methods=["POST"])
@require_auth
def create_expense(group_id):
    group = _require_membership(group_id)
    data = create_expense_schema.load(request.get_json())

    member_ids = [m.user_id for m in group.members]
    splits = calculate_equal_split(data["amount"], member_ids)

    expense = Expense(
        group_id=group_id,
        paid_by=g.current_user_id,
        amount=data["amount"],
        description=data["description"],
    )
    db.session.add(expense)
    db.session.flush()

    for user_id, amount in splits.items():
        db.session.add(ExpenseSplit(expense_id=expense.id, user_id=user_id, amount=amount))

    db.session.commit()

    logger.info("expense_created", extra={"expense_id": expense.id, "group_id": group_id, "amount": data["amount"]})
    return jsonify(expense_response_schema.dump(expense)), 201


@expenses_bp.route("/<int:group_id>/expenses", methods=["GET"])
@require_auth
def list_expenses(group_id):
    _require_membership(group_id)
    expenses = Expense.query.filter_by(group_id=group_id).order_by(Expense.created_at.desc()).all()
    return jsonify(expense_list_schema.dump(expenses)), 200


@expenses_bp.route("/<int:group_id>/expenses/<int:expense_id>", methods=["DELETE"])
@require_auth
def delete_expense(group_id, expense_id):
    _require_membership(group_id)
    expense = Expense.query.filter_by(id=expense_id, group_id=group_id).first()
    if not expense:
        raise AppError("NOT_FOUND", "Expense not found", 404)
    db.session.delete(expense)
    db.session.commit()
    logger.info("expense_deleted", extra={"expense_id": expense_id, "group_id": group_id})
    return jsonify({"message": "Expense deleted"}), 200
```

**Step 5: Run tests**

Run: `cd backend && pytest tests/test_expense_routes.py -v`
Expected: All PASS

**Step 6: Commit**

```bash
git add backend/
git commit -m "feat: expense routes with equal split creation, listing, and deletion"
```

---

## Task 7: Settlement Algorithm and Balance Calculation

**Files:**
- Create: `backend/app/services/settlement.py`
- Create: `backend/tests/test_settlement_service.py`

This is the most important domain logic. Thorough tests.

**Step 1: Write failing tests**

Create `backend/tests/test_settlement_service.py`:
```python
import pytest

from app.models.expense import Expense, ExpenseSplit
from app.models.group import Group, GroupMember
from app.models.user import User
from app.extensions import db as _db
from app.services.settlement import calculate_balances, calculate_settlements


@pytest.fixture
def three_person_group(app):
    """Alice, Bob, Charlie in a group."""
    with app.app_context():
        alice = User(email="alice@test.com", password_hash="x", name="Alice")
        bob = User(email="bob@test.com", password_hash="x", name="Bob")
        charlie = User(email="charlie@test.com", password_hash="x", name="Charlie")
        _db.session.add_all([alice, bob, charlie])
        _db.session.flush()

        group = Group(name="Trip", created_by=alice.id)
        _db.session.add(group)
        _db.session.flush()

        for user in [alice, bob, charlie]:
            _db.session.add(GroupMember(group_id=group.id, user_id=user.id))
        _db.session.commit()

        yield {
            "group_id": group.id,
            "alice_id": alice.id,
            "bob_id": bob.id,
            "charlie_id": charlie.id,
        }


def _add_expense(group_id, paid_by, amount, splits_map):
    """Helper: add expense with explicit splits."""
    expense = Expense(group_id=group_id, paid_by=paid_by, amount=amount, description="test")
    _db.session.add(expense)
    _db.session.flush()
    for user_id, split_amount in splits_map.items():
        _db.session.add(ExpenseSplit(expense_id=expense.id, user_id=user_id, amount=split_amount))
    _db.session.commit()


class TestBalances:
    def test_no_expenses(self, app, three_person_group):
        with app.app_context():
            balances = calculate_balances(three_person_group["group_id"])
            assert all(b == 0 for b in balances.values())

    def test_single_expense_equal_split(self, app, three_person_group):
        """Alice pays $30, split equally. Alice is owed $20, Bob and Charlie each owe $10."""
        with app.app_context():
            ids = three_person_group
            _add_expense(ids["group_id"], ids["alice_id"], 3000, {
                ids["alice_id"]: 1000,
                ids["bob_id"]: 1000,
                ids["charlie_id"]: 1000,
            })
            balances = calculate_balances(ids["group_id"])
            assert balances[ids["alice_id"]] == 2000   # owed $20
            assert balances[ids["bob_id"]] == -1000     # owes $10
            assert balances[ids["charlie_id"]] == -1000 # owes $10

    def test_balances_sum_to_zero(self, app, three_person_group):
        """Invariant: balances always net to zero."""
        with app.app_context():
            ids = three_person_group
            _add_expense(ids["group_id"], ids["alice_id"], 3000, {
                ids["alice_id"]: 1000, ids["bob_id"]: 1000, ids["charlie_id"]: 1000,
            })
            _add_expense(ids["group_id"], ids["bob_id"], 1500, {
                ids["alice_id"]: 500, ids["bob_id"]: 500, ids["charlie_id"]: 500,
            })
            balances = calculate_balances(ids["group_id"])
            assert sum(balances.values()) == 0

    def test_multiple_expenses(self, app, three_person_group):
        """Alice pays $30 (split 3 ways), Bob pays $15 (split 3 ways)."""
        with app.app_context():
            ids = three_person_group
            _add_expense(ids["group_id"], ids["alice_id"], 3000, {
                ids["alice_id"]: 1000, ids["bob_id"]: 1000, ids["charlie_id"]: 1000,
            })
            _add_expense(ids["group_id"], ids["bob_id"], 1500, {
                ids["alice_id"]: 500, ids["bob_id"]: 500, ids["charlie_id"]: 500,
            })
            balances = calculate_balances(ids["group_id"])
            # Alice: paid 3000, owes 1000+500=1500, net = +1500
            # Bob: paid 1500, owes 1000+500=1500, net = 0
            # Charlie: paid 0, owes 1000+500=1500, net = -1500
            assert balances[ids["alice_id"]] == 1500
            assert balances[ids["bob_id"]] == 0
            assert balances[ids["charlie_id"]] == -1500


class TestSettlements:
    def test_no_balances_no_settlements(self, app, three_person_group):
        with app.app_context():
            settlements = calculate_settlements(three_person_group["group_id"])
            assert settlements == []

    def test_simple_two_person_settlement(self, app, three_person_group):
        """Alice pays $30 split equally. Settlement: Bob->Alice $10, Charlie->Alice $10."""
        with app.app_context():
            ids = three_person_group
            _add_expense(ids["group_id"], ids["alice_id"], 3000, {
                ids["alice_id"]: 1000, ids["bob_id"]: 1000, ids["charlie_id"]: 1000,
            })
            settlements = calculate_settlements(ids["group_id"])
            assert len(settlements) == 2
            total_settled = sum(s["amount"] for s in settlements)
            assert total_settled == 2000
            for s in settlements:
                assert s["to"] == ids["alice_id"]

    def test_settlements_clear_all_debts(self, app, three_person_group):
        """After applying settlements, all balances should be zero."""
        with app.app_context():
            ids = three_person_group
            _add_expense(ids["group_id"], ids["alice_id"], 3000, {
                ids["alice_id"]: 1000, ids["bob_id"]: 1000, ids["charlie_id"]: 1000,
            })
            _add_expense(ids["group_id"], ids["bob_id"], 1500, {
                ids["alice_id"]: 500, ids["bob_id"]: 500, ids["charlie_id"]: 500,
            })
            settlements = calculate_settlements(ids["group_id"])
            # Apply settlements to check they clear debts
            balances = calculate_balances(ids["group_id"])
            for s in settlements:
                balances[s["from"]] += s["amount"]
                balances[s["to"]] -= s["amount"]
            assert all(b == 0 for b in balances.values())

    def test_settlement_minimizes_transactions(self, app, three_person_group):
        """Three people: at most 2 transactions needed (n-1 transactions for n people)."""
        with app.app_context():
            ids = three_person_group
            _add_expense(ids["group_id"], ids["alice_id"], 3000, {
                ids["alice_id"]: 1000, ids["bob_id"]: 1000, ids["charlie_id"]: 1000,
            })
            settlements = calculate_settlements(ids["group_id"])
            assert len(settlements) <= 2
```

**Step 2: Run to verify failure**

Run: `cd backend && pytest tests/test_settlement_service.py -v`
Expected: FAIL

**Step 3: Implement settlement service**

Create `backend/app/services/settlement.py`:
```python
import logging

from sqlalchemy import func

from app.extensions import db
from app.models.expense import Expense, ExpenseSplit
from app.models.group import GroupMember
from app.models.payment import Payment

logger = logging.getLogger(__name__)


def calculate_balances(group_id: int) -> dict[int, int]:
    """Calculate net balance for each member. Positive = owed money, negative = owes money."""
    member_ids = [
        m.user_id for m in GroupMember.query.filter_by(group_id=group_id).all()
    ]
    balances = {uid: 0 for uid in member_ids}

    # What each person paid
    paid = (
        db.session.query(Expense.paid_by, func.sum(Expense.amount))
        .filter(Expense.group_id == group_id)
        .group_by(Expense.paid_by)
        .all()
    )
    for user_id, total in paid:
        balances[user_id] += total

    # What each person owes (their share of splits)
    owed = (
        db.session.query(ExpenseSplit.user_id, func.sum(ExpenseSplit.amount))
        .join(Expense)
        .filter(Expense.group_id == group_id)
        .group_by(ExpenseSplit.user_id)
        .all()
    )
    for user_id, total in owed:
        balances[user_id] -= total

    # Payments sent (reduces what you owe)
    payments_sent = (
        db.session.query(Payment.paid_by, func.sum(Payment.amount))
        .filter(Payment.group_id == group_id)
        .group_by(Payment.paid_by)
        .all()
    )
    for user_id, total in payments_sent:
        balances[user_id] += total

    # Payments received (reduces what you're owed)
    payments_received = (
        db.session.query(Payment.paid_to, func.sum(Payment.amount))
        .filter(Payment.group_id == group_id)
        .group_by(Payment.paid_to)
        .all()
    )
    for user_id, total in payments_received:
        balances[user_id] -= total

    return balances


def calculate_settlements(group_id: int) -> list[dict]:
    """Calculate minimum transactions to settle all debts. Greedy algorithm."""
    balances = calculate_balances(group_id)

    debtors = []  # (user_id, amount_owed) - negative balances
    creditors = []  # (user_id, amount_owed) - positive balances

    for user_id, balance in balances.items():
        if balance < 0:
            debtors.append([user_id, -balance])
        elif balance > 0:
            creditors.append([user_id, balance])

    # Sort both by amount descending for greedy matching
    debtors.sort(key=lambda x: x[1], reverse=True)
    creditors.sort(key=lambda x: x[1], reverse=True)

    settlements = []
    i, j = 0, 0
    while i < len(debtors) and j < len(creditors):
        debtor_id, debt = debtors[i]
        creditor_id, credit = creditors[j]
        amount = min(debt, credit)

        settlements.append({
            "from": debtor_id,
            "to": creditor_id,
            "amount": amount,
        })

        debtors[i][1] -= amount
        creditors[j][1] -= amount

        if debtors[i][1] == 0:
            i += 1
        if creditors[j][1] == 0:
            j += 1

    logger.info("settlement_calculated", extra={"group_id": group_id, "num_transactions": len(settlements)})
    return settlements
```

Note: This references `Payment` model which we haven't created yet. We need it first.

**Step 4: Create Payment model**

Create `backend/app/models/payment.py`:
```python
from datetime import datetime, timezone

from app.extensions import db


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey("groups.id"), nullable=False)
    paid_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    paid_to = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    amount = db.Column(db.Integer, nullable=False)  # cents
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    payer = db.relationship("User", foreign_keys=[paid_by])
    recipient = db.relationship("User", foreign_keys=[paid_to])
    group = db.relationship("Group", backref="payments")

    __table_args__ = (
        db.CheckConstraint("amount > 0", name="payment_amount_positive"),
        db.CheckConstraint("paid_by != paid_to", name="payment_not_self"),
    )
```

Update `backend/app/models/__init__.py`:
```python
from app.models.user import User
from app.models.group import Group, GroupMember
from app.models.expense import Expense, ExpenseSplit
from app.models.payment import Payment

__all__ = ["User", "Group", "GroupMember", "Expense", "ExpenseSplit", "Payment"]
```

**Step 5: Run tests**

Run: `cd backend && pytest tests/test_settlement_service.py -v`
Expected: All 7 PASS

**Step 6: Commit**

```bash
git add backend/
git commit -m "feat: settlement algorithm and balance calculation with Payment model"
```

---

## Task 8: Settlement and Payment Routes

**Files:**
- Create: `backend/app/schemas/settlement.py`
- Modify: `backend/app/routes/settlements.py`
- Create: `backend/tests/test_settlement_routes.py`

**Step 1: Write failing tests**

Create `backend/tests/test_settlement_routes.py`:
```python
import pytest


@pytest.fixture
def group_with_expense(client, auth_headers):
    """Group with 3 members and one expense."""
    headers_alice = auth_headers("alice@example.com", "Alice")
    auth_headers("bob@example.com", "Bob")
    auth_headers("charlie@example.com", "Charlie")

    resp = client.post("/api/groups", json={"name": "Trip"}, headers=headers_alice)
    group_id = resp.get_json()["id"]

    client.post(f"/api/groups/{group_id}/members", json={"email": "bob@example.com"}, headers=headers_alice)
    client.post(f"/api/groups/{group_id}/members", json={"email": "charlie@example.com"}, headers=headers_alice)

    client.post(f"/api/groups/{group_id}/expenses", json={
        "amount": 3000, "description": "Dinner",
    }, headers=headers_alice)

    return {"group_id": group_id, "headers_alice": headers_alice}


class TestBalances:
    def test_get_balances(self, client, group_with_expense):
        gid = group_with_expense["group_id"]
        headers = group_with_expense["headers_alice"]
        response = client.get(f"/api/groups/{gid}/balances", headers=headers)
        assert response.status_code == 200
        data = response.get_json()
        assert len(data) == 3
        total = sum(b["balance"] for b in data)
        assert total == 0


class TestSettlements:
    def test_get_settlements(self, client, group_with_expense):
        gid = group_with_expense["group_id"]
        headers = group_with_expense["headers_alice"]
        response = client.get(f"/api/groups/{gid}/settlements", headers=headers)
        assert response.status_code == 200
        data = response.get_json()
        assert len(data) == 2  # Bob->Alice, Charlie->Alice


class TestPayments:
    def test_record_payment(self, client, group_with_expense, auth_headers):
        gid = group_with_expense["group_id"]
        headers_alice = group_with_expense["headers_alice"]

        # Get Alice's user_id from group detail
        group_resp = client.get(f"/api/groups/{gid}", headers=headers_alice)
        members = group_resp.get_json()["members"]
        alice_id = [m for m in members if m["name"] == "Alice"][0]["user_id"]
        bob_id = [m for m in members if m["name"] == "Bob"][0]["user_id"]

        # Bob logs in and records payment
        login_resp = client.post("/api/auth/login", json={
            "email": "bob@example.com", "password": "password123",
        })
        headers_bob = {"Authorization": f"Bearer {login_resp.get_json()['token']}"}

        response = client.post(f"/api/groups/{gid}/payments", json={
            "paid_to": alice_id,
            "amount": 1000,
        }, headers=headers_bob)
        assert response.status_code == 201

        # Verify balances updated
        balances_resp = client.get(f"/api/groups/{gid}/balances", headers=headers_alice)
        balances = {b["user_id"]: b["balance"] for b in balances_resp.get_json()}
        assert balances[bob_id] == 0  # Bob paid his share

    def test_payment_self_rejected(self, client, group_with_expense):
        gid = group_with_expense["group_id"]
        headers = group_with_expense["headers_alice"]
        group_resp = client.get(f"/api/groups/{gid}", headers=headers)
        alice_id = [m for m in group_resp.get_json()["members"] if m["name"] == "Alice"][0]["user_id"]

        response = client.post(f"/api/groups/{gid}/payments", json={
            "paid_to": alice_id,
            "amount": 1000,
        }, headers=headers)
        assert response.status_code == 400
```

**Step 2: Run to verify failure**

Run: `cd backend && pytest tests/test_settlement_routes.py -v`
Expected: FAIL

**Step 3: Create settlement schemas**

Create `backend/app/schemas/settlement.py`:
```python
from marshmallow import Schema, fields, validate


class RecordPaymentSchema(Schema):
    paid_to = fields.Integer(required=True)
    amount = fields.Integer(required=True, validate=validate.Range(min=1))


class BalanceResponseSchema(Schema):
    user_id = fields.Integer()
    name = fields.String()
    balance = fields.Integer()


class SettlementResponseSchema(Schema):
    from_user_id = fields.Integer(attribute="from")
    from_name = fields.String()
    to_user_id = fields.Integer(attribute="to")
    to_name = fields.String()
    amount = fields.Integer()


class PaymentResponseSchema(Schema):
    id = fields.Integer()
    paid_by = fields.Integer()
    paid_to = fields.Integer()
    amount = fields.Integer()
    created_at = fields.DateTime()
```

**Step 4: Implement settlement routes**

Replace `backend/app/routes/settlements.py`:
```python
import logging

from flask import Blueprint, g, jsonify, request

from app.errors import AppError
from app.extensions import db
from app.models.group import Group, GroupMember
from app.models.payment import Payment
from app.models.user import User
from app.routes.middleware import require_auth
from app.schemas.settlement import RecordPaymentSchema, PaymentResponseSchema
from app.services.settlement import calculate_balances, calculate_settlements

logger = logging.getLogger(__name__)

settlements_bp = Blueprint("settlements", __name__)

record_payment_schema = RecordPaymentSchema()
payment_response_schema = PaymentResponseSchema()


def _require_membership(group_id: int) -> Group:
    group = Group.query.get(group_id)
    if not group:
        raise AppError("NOT_FOUND", "Group not found", 404)
    is_member = any(m.user_id == g.current_user_id for m in group.members)
    if not is_member:
        raise AppError("FORBIDDEN", "You are not a member of this group", 403)
    return group


@settlements_bp.route("/<int:group_id>/balances", methods=["GET"])
@require_auth
def get_balances(group_id):
    group = _require_membership(group_id)
    balances = calculate_balances(group_id)

    result = []
    for member in group.members:
        result.append({
            "user_id": member.user_id,
            "name": member.user.name,
            "balance": balances.get(member.user_id, 0),
        })
    return jsonify(result), 200


@settlements_bp.route("/<int:group_id>/settlements", methods=["GET"])
@require_auth
def get_settlements(group_id):
    _require_membership(group_id)
    settlements = calculate_settlements(group_id)

    # Enrich with names
    user_names = {}
    for s in settlements:
        for key in ["from", "to"]:
            uid = s[key]
            if uid not in user_names:
                user = User.query.get(uid)
                user_names[uid] = user.name if user else "Unknown"

    result = []
    for s in settlements:
        result.append({
            "from_user_id": s["from"],
            "from_name": user_names[s["from"]],
            "to_user_id": s["to"],
            "to_name": user_names[s["to"]],
            "amount": s["amount"],
        })
    return jsonify(result), 200


@settlements_bp.route("/<int:group_id>/payments", methods=["POST"])
@require_auth
def record_payment(group_id):
    group = _require_membership(group_id)
    data = record_payment_schema.load(request.get_json())

    if data["paid_to"] == g.current_user_id:
        raise AppError("INVALID_PAYMENT", "Cannot pay yourself", 400)

    is_recipient_member = any(m.user_id == data["paid_to"] for m in group.members)
    if not is_recipient_member:
        raise AppError("NOT_FOUND", "Recipient is not a group member", 404)

    payment = Payment(
        group_id=group_id,
        paid_by=g.current_user_id,
        paid_to=data["paid_to"],
        amount=data["amount"],
    )
    db.session.add(payment)
    db.session.commit()

    logger.info("payment_recorded", extra={
        "payment_id": payment.id, "group_id": group_id, "amount": data["amount"],
    })
    return jsonify(payment_response_schema.dump(payment)), 201
```

**Step 5: Run tests**

Run: `cd backend && pytest tests/test_settlement_routes.py -v`
Expected: All PASS

**Step 6: Run ALL backend tests**

Run: `cd backend && pytest -v`
Expected: All tests pass

**Step 7: Commit**

```bash
git add backend/
git commit -m "feat: settlement, balance, and payment routes completing the backend API"
```

---

## Task 9: Frontend Scaffolding

**Files:**
- Create: `frontend/` directory via Vite
- Modify: `frontend/package.json` (add dependencies)
- Create: `frontend/src/api/client.ts`

**Step 1: Create React app with Vite**

```bash
cd /home/samuel/personal/expense-splitter
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install
npm install @tanstack/react-query react-router-dom
npm install -D @types/react-router-dom
```

**Step 2: Create API client**

Create `frontend/src/api/client.ts`:
```typescript
const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:5000/api";

class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public details?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem("token");
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...((options.headers as Record<string, string>) || {}),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });

  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const error = body.error || {};
    throw new ApiError(
      response.status,
      error.code || "UNKNOWN",
      error.message || "Request failed",
      error.details,
    );
  }

  return response.json();
}

export const api = {
  // Auth
  register: (data: { email: string; password: string; name: string }) =>
    request<{ id: number; email: string; name: string }>("/auth/register", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  login: (data: { email: string; password: string }) =>
    request<{ token: string }>("/auth/login", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  me: () => request<{ id: number; email: string; name: string }>("/auth/me"),

  // Groups
  createGroup: (data: { name: string }) =>
    request<{ id: number; name: string }>("/groups", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  listGroups: () =>
    request<Array<{ id: number; name: string; member_count: number }>>("/groups"),

  getGroup: (id: number) =>
    request<{
      id: number;
      name: string;
      members: Array<{ user_id: number; name: string; email: string }>;
    }>(`/groups/${id}`),

  addMember: (groupId: number, data: { email: string }) =>
    request(`/groups/${groupId}/members`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  removeMember: (groupId: number, userId: number) =>
    request(`/groups/${groupId}/members/${userId}`, { method: "DELETE" }),

  // Expenses
  createExpense: (groupId: number, data: { amount: number; description: string }) =>
    request(`/groups/${groupId}/expenses`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  listExpenses: (groupId: number) =>
    request<
      Array<{
        id: number;
        amount: number;
        description: string;
        paid_by: number;
        payer_name: string;
        created_at: string;
        splits: Array<{ user_id: number; name: string; amount: number }>;
      }>
    >(`/groups/${groupId}/expenses`),

  deleteExpense: (groupId: number, expenseId: number) =>
    request(`/groups/${groupId}/expenses/${expenseId}`, { method: "DELETE" }),

  // Settlements
  getBalances: (groupId: number) =>
    request<Array<{ user_id: number; name: string; balance: number }>>(
      `/groups/${groupId}/balances`,
    ),

  getSettlements: (groupId: number) =>
    request<
      Array<{
        from_user_id: number;
        from_name: string;
        to_user_id: number;
        to_name: string;
        amount: number;
      }>
    >(`/groups/${groupId}/settlements`),

  recordPayment: (groupId: number, data: { paid_to: number; amount: number }) =>
    request(`/groups/${groupId}/payments`, {
      method: "POST",
      body: JSON.stringify(data),
    }),
};

export { ApiError };
```

**Step 3: Commit**

```bash
git add frontend/
echo "node_modules" >> frontend/.gitignore
git add frontend/.gitignore
git commit -m "feat: frontend scaffolding with Vite, React, and typed API client"
```

---

## Task 10: Frontend Auth Pages

**Files:**
- Create: `frontend/src/hooks/useAuth.ts`
- Create: `frontend/src/pages/LoginPage.tsx`
- Create: `frontend/src/pages/RegisterPage.tsx`
- Modify: `frontend/src/App.tsx`
- Modify: `frontend/src/main.tsx`

**Step 1: Create auth hook**

Create `frontend/src/hooks/useAuth.ts`:
```typescript
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";

export function useAuth() {
  const queryClient = useQueryClient();
  const token = localStorage.getItem("token");

  const { data: user, isLoading } = useQuery({
    queryKey: ["auth", "me"],
    queryFn: api.me,
    enabled: !!token,
    retry: false,
  });

  const login = async (email: string, password: string) => {
    const { token } = await api.login({ email, password });
    localStorage.setItem("token", token);
    await queryClient.invalidateQueries({ queryKey: ["auth"] });
  };

  const register = async (email: string, password: string, name: string) => {
    await api.register({ email, password, name });
    await login(email, password);
  };

  const logout = () => {
    localStorage.removeItem("token");
    queryClient.clear();
  };

  return { user: user || null, isLoading, isAuthenticated: !!user, login, register, logout };
}
```

**Step 2: Create LoginPage**

Create `frontend/src/pages/LoginPage.tsx`:
```tsx
import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";

export function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const { login } = useAuth();
  const navigate = useNavigate();

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    try {
      await login(email, password);
      navigate("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    }
  }

  return (
    <div className="auth-page">
      <h1>Login</h1>
      {error && <p className="error">{error}</p>}
      <form onSubmit={handleSubmit}>
        <label>
          Email
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </label>
        <label>
          Password
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        </label>
        <button type="submit">Login</button>
      </form>
      <p>
        Don't have an account? <Link to="/register">Register</Link>
      </p>
    </div>
  );
}
```

**Step 3: Create RegisterPage**

Create `frontend/src/pages/RegisterPage.tsx`:
```tsx
import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";

export function RegisterPage() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const { register } = useAuth();
  const navigate = useNavigate();

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    try {
      await register(email, password, name);
      navigate("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed");
    }
  }

  return (
    <div className="auth-page">
      <h1>Register</h1>
      {error && <p className="error">{error}</p>}
      <form onSubmit={handleSubmit}>
        <label>
          Name
          <input type="text" value={name} onChange={(e) => setName(e.target.value)} required />
        </label>
        <label>
          Email
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </label>
        <label>
          Password
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} />
        </label>
        <button type="submit">Register</button>
      </form>
      <p>
        Already have an account? <Link to="/login">Login</Link>
      </p>
    </div>
  );
}
```

**Step 4: Set up routing in App.tsx**

Replace `frontend/src/App.tsx`:
```tsx
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useAuth } from "./hooks/useAuth";
import { LoginPage } from "./pages/LoginPage";
import { RegisterPage } from "./pages/RegisterPage";
import { DashboardPage } from "./pages/DashboardPage";
import { GroupPage } from "./pages/GroupPage";

const queryClient = new QueryClient({
  defaultOptions: { queries: { staleTime: 30_000 } },
});

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth();
  if (isLoading) return <p>Loading...</p>;
  if (!isAuthenticated) return <Navigate to="/login" />;
  return <>{children}</>;
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <DashboardPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/groups/:groupId"
        element={
          <ProtectedRoute>
            <GroupPage />
          </ProtectedRoute>
        }
      />
    </Routes>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </QueryClientProvider>
  );
}
```

Note: DashboardPage and GroupPage don't exist yet - create stubs:

Create `frontend/src/pages/DashboardPage.tsx`:
```tsx
export function DashboardPage() {
  return <div>Dashboard - coming soon</div>;
}
```

Create `frontend/src/pages/GroupPage.tsx`:
```tsx
export function GroupPage() {
  return <div>Group - coming soon</div>;
}
```

**Step 5: Update main.tsx**

Replace `frontend/src/main.tsx`:
```tsx
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import "./index.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
```

**Step 6: Verify it builds**

Run: `cd frontend && npm run build`
Expected: Build succeeds

**Step 7: Commit**

```bash
git add frontend/
git commit -m "feat: frontend auth pages with login, register, routing, and protected routes"
```

---

## Task 11: Dashboard Page

**Files:**
- Modify: `frontend/src/pages/DashboardPage.tsx`

**Step 1: Implement DashboardPage**

Replace `frontend/src/pages/DashboardPage.tsx`:
```tsx
import { FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import { useAuth } from "../hooks/useAuth";

export function DashboardPage() {
  const { user, logout } = useAuth();
  const queryClient = useQueryClient();
  const [newGroupName, setNewGroupName] = useState("");
  const [error, setError] = useState("");

  const { data: groups = [], isLoading } = useQuery({
    queryKey: ["groups"],
    queryFn: api.listGroups,
  });

  const createGroup = useMutation({
    mutationFn: api.createGroup,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["groups"] });
      setNewGroupName("");
    },
    onError: (err) => setError(err instanceof Error ? err.message : "Failed to create group"),
  });

  function handleCreateGroup(e: FormEvent) {
    e.preventDefault();
    setError("");
    if (!newGroupName.trim()) return;
    createGroup.mutate({ name: newGroupName.trim() });
  }

  return (
    <div className="dashboard">
      <header>
        <h1>Expense Splitter</h1>
        <div>
          <span>{user?.name}</span>
          <button onClick={logout}>Logout</button>
        </div>
      </header>

      <section>
        <h2>Your Groups</h2>
        {isLoading && <p>Loading...</p>}
        {groups.length === 0 && !isLoading && <p>No groups yet. Create one below.</p>}
        <ul>
          {groups.map((group) => (
            <li key={group.id}>
              <Link to={`/groups/${group.id}`}>
                {group.name} ({group.member_count} members)
              </Link>
            </li>
          ))}
        </ul>
      </section>

      <section>
        <h2>Create Group</h2>
        {error && <p className="error">{error}</p>}
        <form onSubmit={handleCreateGroup}>
          <input
            type="text"
            value={newGroupName}
            onChange={(e) => setNewGroupName(e.target.value)}
            placeholder="Group name"
            required
          />
          <button type="submit" disabled={createGroup.isPending}>Create</button>
        </form>
      </section>
    </div>
  );
}
```

**Step 2: Verify build**

Run: `cd frontend && npm run build`
Expected: Succeeds

**Step 3: Commit**

```bash
git add frontend/src/pages/DashboardPage.tsx
git commit -m "feat: dashboard page with group listing and creation"
```

---

## Task 12: Group Detail Page

**Files:**
- Modify: `frontend/src/pages/GroupPage.tsx`
- Create: `frontend/src/components/MemberList.tsx`
- Create: `frontend/src/components/ExpenseList.tsx`
- Create: `frontend/src/components/AddExpenseForm.tsx`
- Create: `frontend/src/components/BalancePanel.tsx`
- Create: `frontend/src/components/SettlementPanel.tsx`

**Step 1: Create helper to format cents as dollars**

Create `frontend/src/utils/money.ts`:
```typescript
export function formatCents(cents: number): string {
  const dollars = Math.abs(cents) / 100;
  const formatted = `$${dollars.toFixed(2)}`;
  return cents < 0 ? `-${formatted}` : formatted;
}

export function dollarsToCents(dollars: string): number | null {
  const parsed = parseFloat(dollars);
  if (isNaN(parsed) || parsed <= 0) return null;
  return Math.round(parsed * 100);
}
```

**Step 2: Create MemberList component**

Create `frontend/src/components/MemberList.tsx`:
```tsx
import { FormEvent, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";

interface Member {
  user_id: number;
  name: string;
  email: string;
}

export function MemberList({ groupId, members }: { groupId: number; members: Member[] }) {
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");
  const queryClient = useQueryClient();

  const addMember = useMutation({
    mutationFn: (data: { email: string }) => api.addMember(groupId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["group", groupId] });
      setEmail("");
      setError("");
    },
    onError: (err) => setError(err instanceof Error ? err.message : "Failed to add member"),
  });

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!email.trim()) return;
    addMember.mutate({ email: email.trim() });
  }

  return (
    <section>
      <h3>Members</h3>
      <ul>
        {members.map((m) => (
          <li key={m.user_id}>{m.name} ({m.email})</li>
        ))}
      </ul>
      <form onSubmit={handleSubmit}>
        <input
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="Add member by email"
        />
        <button type="submit" disabled={addMember.isPending}>Add</button>
      </form>
      {error && <p className="error">{error}</p>}
    </section>
  );
}
```

**Step 3: Create AddExpenseForm component**

Create `frontend/src/components/AddExpenseForm.tsx`:
```tsx
import { FormEvent, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import { dollarsToCents } from "../utils/money";

export function AddExpenseForm({ groupId }: { groupId: number }) {
  const [amount, setAmount] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");
  const queryClient = useQueryClient();

  const createExpense = useMutation({
    mutationFn: (data: { amount: number; description: string }) =>
      api.createExpense(groupId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["expenses", groupId] });
      queryClient.invalidateQueries({ queryKey: ["balances", groupId] });
      queryClient.invalidateQueries({ queryKey: ["settlements", groupId] });
      setAmount("");
      setDescription("");
      setError("");
    },
    onError: (err) => setError(err instanceof Error ? err.message : "Failed to create expense"),
  });

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const cents = dollarsToCents(amount);
    if (!cents) {
      setError("Enter a valid amount greater than zero");
      return;
    }
    if (!description.trim()) {
      setError("Enter a description");
      return;
    }
    createExpense.mutate({ amount: cents, description: description.trim() });
  }

  return (
    <section>
      <h3>Add Expense</h3>
      {error && <p className="error">{error}</p>}
      <form onSubmit={handleSubmit}>
        <input
          type="number"
          step="0.01"
          min="0.01"
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
          placeholder="Amount ($)"
          required
        />
        <input
          type="text"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="Description"
          required
        />
        <button type="submit" disabled={createExpense.isPending}>Add Expense</button>
      </form>
    </section>
  );
}
```

**Step 4: Create ExpenseList component**

Create `frontend/src/components/ExpenseList.tsx`:
```tsx
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import { formatCents } from "../utils/money";

export function ExpenseList({ groupId }: { groupId: number }) {
  const queryClient = useQueryClient();

  const { data: expenses = [], isLoading } = useQuery({
    queryKey: ["expenses", groupId],
    queryFn: () => api.listExpenses(groupId),
  });

  const deleteExpense = useMutation({
    mutationFn: (expenseId: number) => api.deleteExpense(groupId, expenseId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["expenses", groupId] });
      queryClient.invalidateQueries({ queryKey: ["balances", groupId] });
      queryClient.invalidateQueries({ queryKey: ["settlements", groupId] });
    },
  });

  if (isLoading) return <p>Loading expenses...</p>;

  return (
    <section>
      <h3>Expenses</h3>
      {expenses.length === 0 && <p>No expenses yet.</p>}
      <ul>
        {expenses.map((exp) => (
          <li key={exp.id}>
            <strong>{exp.description}</strong> - {formatCents(exp.amount)} paid by {exp.payer_name}
            <button onClick={() => deleteExpense.mutate(exp.id)} disabled={deleteExpense.isPending}>
              Delete
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
```

**Step 5: Create BalancePanel component**

Create `frontend/src/components/BalancePanel.tsx`:
```tsx
import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { formatCents } from "../utils/money";
import { useAuth } from "../hooks/useAuth";

export function BalancePanel({ groupId }: { groupId: number }) {
  const { user } = useAuth();

  const { data: balances = [], isLoading } = useQuery({
    queryKey: ["balances", groupId],
    queryFn: () => api.getBalances(groupId),
  });

  if (isLoading) return <p>Loading balances...</p>;

  return (
    <section>
      <h3>Balances</h3>
      <ul>
        {balances.map((b) => {
          const isYou = b.user_id === user?.id;
          const label = isYou ? "You" : b.name;
          let status: string;
          if (b.balance === 0) {
            status = "settled up";
          } else if (b.balance > 0) {
            status = `is owed ${formatCents(b.balance)}`;
          } else {
            status = `owes ${formatCents(-b.balance)}`;
          }
          return (
            <li key={b.user_id}>
              <strong>{label}</strong> {status}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
```

**Step 6: Create SettlementPanel component**

Create `frontend/src/components/SettlementPanel.tsx`:
```tsx
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import { formatCents } from "../utils/money";
import { useAuth } from "../hooks/useAuth";

export function SettlementPanel({ groupId }: { groupId: number }) {
  const { user } = useAuth();
  const queryClient = useQueryClient();

  const { data: settlements = [], isLoading } = useQuery({
    queryKey: ["settlements", groupId],
    queryFn: () => api.getSettlements(groupId),
  });

  const recordPayment = useMutation({
    mutationFn: (data: { paid_to: number; amount: number }) =>
      api.recordPayment(groupId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["balances", groupId] });
      queryClient.invalidateQueries({ queryKey: ["settlements", groupId] });
    },
  });

  if (isLoading) return <p>Loading settlements...</p>;
  if (settlements.length === 0) return <p>All settled up!</p>;

  return (
    <section>
      <h3>Suggested Settlements</h3>
      <ul>
        {settlements.map((s, i) => {
          const isFromYou = s.from_user_id === user?.id;
          return (
            <li key={i}>
              {s.from_name} pays {s.to_name} {formatCents(s.amount)}
              {isFromYou && (
                <button
                  onClick={() => recordPayment.mutate({ paid_to: s.to_user_id, amount: s.amount })}
                  disabled={recordPayment.isPending}
                >
                  Record Payment
                </button>
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
```

**Step 7: Implement GroupPage**

Replace `frontend/src/pages/GroupPage.tsx`:
```tsx
import { useParams, Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { MemberList } from "../components/MemberList";
import { AddExpenseForm } from "../components/AddExpenseForm";
import { ExpenseList } from "../components/ExpenseList";
import { BalancePanel } from "../components/BalancePanel";
import { SettlementPanel } from "../components/SettlementPanel";

export function GroupPage() {
  const { groupId } = useParams<{ groupId: string }>();
  const id = Number(groupId);

  const { data: group, isLoading, error } = useQuery({
    queryKey: ["group", id],
    queryFn: () => api.getGroup(id),
    enabled: !isNaN(id),
  });

  if (isLoading) return <p>Loading...</p>;
  if (error) return <p>Error loading group.</p>;
  if (!group) return <p>Group not found.</p>;

  return (
    <div className="group-page">
      <Link to="/">Back to Dashboard</Link>
      <h1>{group.name}</h1>

      <MemberList groupId={id} members={group.members} />
      <AddExpenseForm groupId={id} />
      <ExpenseList groupId={id} />
      <BalancePanel groupId={id} />
      <SettlementPanel groupId={id} />
    </div>
  );
}
```

**Step 8: Verify build**

Run: `cd frontend && npm run build`
Expected: Succeeds

**Step 9: Commit**

```bash
git add frontend/
git commit -m "feat: group detail page with expenses, balances, settlements, and payment recording"
```

---

## Task 13: Basic CSS Styling

**Files:**
- Modify: `frontend/src/index.css`

**Step 1: Add minimal clean CSS**

Replace `frontend/src/index.css` with clean, functional styles. Nothing fancy - readable, usable layout. Focus on:
- Max-width container (800px)
- Form styling (labels, inputs, buttons)
- Error message styling (red)
- List styling
- Basic spacing and typography
- `.auth-page`, `.dashboard`, `.group-page` layout classes

Keep it under 150 lines. No CSS framework needed.

**Step 2: Verify build**

Run: `cd frontend && npm run build`

**Step 3: Commit**

```bash
git add frontend/src/index.css
git commit -m "feat: minimal clean CSS for functional UI"
```

---

## Task 14: CLAUDE.md Files

**Files:**
- Create: `CLAUDE.md` (root)
- Create: `backend/CLAUDE.md`
- Create: `frontend/CLAUDE.md`

**Step 1: Create root CLAUDE.md**

```markdown
# Expense Splitter

## Project Overview
Group expense splitting app. Flask API + React frontend + SQLite.

## Architecture
- Strict client-server separation
- Backend: Python/Flask REST API at /api/*
- Frontend: React SPA (Vite)
- Communication: JSON over HTTP, JWT auth

## Key Constraints
- Money is ALWAYS integer cents (never floats)
- Splits must sum exactly to expense total
- All group-scoped routes require membership check
- Balances across a group must always net to zero (invariant)

## Commands
- Backend tests: `cd backend && pytest -v`
- Frontend build: `cd frontend && npm run build`
- Frontend dev: `cd frontend && npm run dev`
- Backend dev: `cd backend && flask run --debug`

## AI Rules
- Do not use floating point for money calculations
- Do not skip membership authorization checks on group routes
- Do not add features beyond what's in the design doc
- Write tests before implementation
- Keep the services layer free of Flask/HTTP concerns
```

**Step 2: Create backend/CLAUDE.md**

```markdown
# Backend - Flask API

## Structure
- `app/__init__.py` - App factory (create_app)
- `app/models/` - SQLAlchemy models
- `app/schemas/` - Marshmallow validation schemas
- `app/routes/` - Flask blueprints
- `app/services/` - Pure domain logic (no Flask imports except current_app for config)
- `app/errors.py` - Error handling

## Key Rules
- Money as integer cents everywhere
- Validate at the boundary (schemas), not in models
- Services are testable without HTTP - no request/response objects
- All group routes check membership via _require_membership()
- Use AppError for business errors (returns structured JSON)

## Testing
- `pytest -v` from backend/
- conftest.py provides: app, client, db, auth_headers fixtures
- Test services independently from routes

## Dependencies
- Flask, Flask-SQLAlchemy, Flask-CORS
- Marshmallow for validation
- PyJWT + bcrypt for auth
- SQLite (file-based, no setup needed)
```

**Step 3: Create frontend/CLAUDE.md**

```markdown
# Frontend - React SPA

## Structure
- `src/api/client.ts` - Typed API client (single source of truth for all API calls)
- `src/hooks/` - Custom React hooks
- `src/pages/` - Page-level route components
- `src/components/` - Reusable UI components
- `src/utils/money.ts` - Money formatting (cents to display)

## Key Rules
- Use React Query for all server state (no local state for server data)
- API client handles auth token from localStorage
- Format money using utils/money.ts (never format cents inline)
- Invalidate related queries after mutations (balances, settlements, expenses)

## Commands
- `npm run dev` - Dev server
- `npm run build` - Production build
- `npm run lint` - Lint check
```

**Step 4: Commit**

```bash
git add CLAUDE.md backend/CLAUDE.md frontend/CLAUDE.md
git commit -m "feat: CLAUDE.md AI guidance files for root, backend, and frontend"
```

---

## Task 15: Setup Scripts and README

**Files:**
- Create: `scripts/setup.sh`
- Create: `scripts/seed.sh`
- Create: `README.md`

**Step 1: Create setup script**

Create `scripts/setup.sh`:
```bash
#!/usr/bin/env bash
set -euo pipefail

echo "=== Setting up Expense Splitter ==="

echo "--- Backend ---"
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

echo "--- Initializing database ---"
python -c "
from app import create_app
from app.extensions import db
app = create_app()
with app.app_context():
    db.create_all()
    print('Database created.')
"

echo "--- Frontend ---"
cd ../frontend
npm install

echo "=== Setup complete ==="
echo "Start backend:  cd backend && source .venv/bin/activate && flask run --debug"
echo "Start frontend: cd frontend && npm run dev"
```

**Step 2: Create seed script**

Create `scripts/seed.sh`:
```bash
#!/usr/bin/env bash
set -euo pipefail

echo "=== Seeding sample data ==="
cd backend
source .venv/bin/activate

python -c "
from app import create_app
from app.extensions import db
from app.services.auth import AuthService

app = create_app()
with app.app_context():
    db.create_all()

    alice = AuthService.register('alice@example.com', 'password123', 'Alice')
    bob = AuthService.register('bob@example.com', 'password123', 'Bob')
    charlie = AuthService.register('charlie@example.com', 'password123', 'Charlie')

    from app.models.group import Group, GroupMember
    group = Group(name='Weekend Trip', created_by=alice.id)
    db.session.add(group)
    db.session.flush()

    for user in [alice, bob, charlie]:
        db.session.add(GroupMember(group_id=group.id, user_id=user.id))

    from app.models.expense import Expense, ExpenseSplit
    from app.services.splits import calculate_equal_split

    expenses = [
        (alice.id, 6000, 'Hotel'),
        (bob.id, 4500, 'Dinner'),
        (charlie.id, 1500, 'Gas'),
    ]
    member_ids = [alice.id, bob.id, charlie.id]
    for paid_by, amount, desc in expenses:
        expense = Expense(group_id=group.id, paid_by=paid_by, amount=amount, description=desc)
        db.session.add(expense)
        db.session.flush()
        splits = calculate_equal_split(amount, member_ids)
        for uid, split_amount in splits.items():
            db.session.add(ExpenseSplit(expense_id=expense.id, user_id=uid, amount=split_amount))

    db.session.commit()
    print('Seeded: 3 users, 1 group, 3 expenses')
    print('Login: alice@example.com / password123')
"
```

**Step 3: Make scripts executable**

```bash
chmod +x scripts/setup.sh scripts/seed.sh
```

**Step 4: Create README.md**

Write a README covering:
- What it is (1 paragraph)
- How to run (setup.sh, start backend, start frontend)
- Key technical decisions (link to design doc, summarize top 5)
- AI usage notes (how CLAUDE.md files guide AI, what was AI-generated and reviewed)
- Known limitations (from design doc)
- Testing (`pytest -v`)
- Project structure (brief)

Keep it under 120 lines.

**Step 5: Commit**

```bash
git add scripts/ README.md
git commit -m "feat: setup scripts, seed data, and README with technical decisions"
```

---

## Task 16: Run Full Backend Test Suite

**Step 1: Run all backend tests**

```bash
cd backend && pytest -v --tb=short
```

Expected: All tests pass. If any fail, fix before proceeding.

**Step 2: Run with coverage**

```bash
cd backend && pytest --cov=app --cov-report=term-missing
```

Review coverage. Services should be well-covered. Routes should have integration tests.

**Step 3: Commit any fixes**

```bash
git add backend/
git commit -m "fix: resolve any test failures from integration"
```

---

## Task 17: Frontend Build Verification

**Step 1: Verify frontend builds cleanly**

```bash
cd frontend && npm run build
```

Expected: No errors. If TypeScript errors, fix them.

**Step 2: Verify lint passes**

```bash
cd frontend && npm run lint
```

Fix any issues.

**Step 3: Commit fixes**

```bash
git add frontend/
git commit -m "fix: resolve build and lint issues"
```

---

## Summary

17 tasks covering:
- Backend: app factory, auth, groups, expenses, splits, settlements, payments (Tasks 1-8)
- Frontend: scaffolding, API client, auth, dashboard, group detail, styling (Tasks 9-13)
- AI guidance: CLAUDE.md files at three levels (Task 14)
- DevEx: setup scripts, seed data, README (Task 15)
- Verification: full test suite + build check (Tasks 16-17)

Core domain logic is thoroughly tested: split calculation, balance invariant (sums to zero), settlement algorithm, membership enforcement, payment recording.
