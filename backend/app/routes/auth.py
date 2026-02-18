from flask import Blueprint, g, jsonify, request
from marshmallow import ValidationError

from app.models.user import User
from app.routes.middleware import require_auth
from app.schemas.auth import LoginSchema, RegisterSchema, UserResponseSchema
from app.services.auth import AuthService

auth_bp = Blueprint("auth", __name__)

_register_schema = RegisterSchema()
_login_schema = LoginSchema()
_user_response_schema = UserResponseSchema()


@auth_bp.route("/register", methods=["POST"])
def register():
    data = _register_schema.load(request.get_json())
    user = AuthService.register(data["email"], data["password"], data["name"])
    return jsonify(_user_response_schema.dump(user)), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = _login_schema.load(request.get_json())
    token = AuthService.login(data["email"], data["password"])
    return jsonify({"token": token}), 200


@auth_bp.route("/me", methods=["GET"])
@require_auth
def me():
    user = User.query.get_or_404(g.current_user_id)
    return jsonify(_user_response_schema.dump(user)), 200
