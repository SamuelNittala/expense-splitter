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

_create_schema = CreateGroupSchema()
_add_member_schema = AddMemberSchema()
_group_response_schema = GroupResponseSchema()
_group_list_schema = GroupListSchema(many=True)


def _require_membership(group_id):
    """Load group and verify current user is a member.

    Returns the group if the user is a member.
    Raises 404 if group not found, 403 if not a member.
    """
    group = db.session.get(Group, group_id)
    if group is None:
        raise AppError(code="NOT_FOUND", message="Group not found", status=404)

    is_member = any(m.user_id == g.current_user_id for m in group.members)
    if not is_member:
        raise AppError(
            code="FORBIDDEN", message="You are not a member of this group", status=403
        )
    return group


@groups_bp.route("", methods=["POST"])
@require_auth
def create_group():
    data = _create_schema.load(request.get_json())

    group = Group(name=data["name"], created_by=g.current_user_id)
    db.session.add(group)
    db.session.flush()

    member = GroupMember(group_id=group.id, user_id=g.current_user_id)
    db.session.add(member)
    db.session.commit()

    return jsonify(_group_response_schema.dump(group)), 201


@groups_bp.route("", methods=["GET"])
@require_auth
def list_groups():
    groups = (
        Group.query.join(GroupMember)
        .filter(GroupMember.user_id == g.current_user_id)
        .all()
    )
    return jsonify(_group_list_schema.dump(groups)), 200


@groups_bp.route("/<int:group_id>", methods=["GET"])
@require_auth
def get_group(group_id):
    group = _require_membership(group_id)
    return jsonify(_group_response_schema.dump(group)), 200


@groups_bp.route("/<int:group_id>/members", methods=["POST"])
@require_auth
def add_member(group_id):
    group = _require_membership(group_id)
    data = _add_member_schema.load(request.get_json())

    user = User.query.filter_by(email=data["email"]).first()
    if user is None:
        raise AppError(
            code="USER_NOT_FOUND",
            message="No user found with that email",
            status=404,
        )

    existing = GroupMember.query.filter_by(
        group_id=group.id, user_id=user.id
    ).first()
    if existing is not None:
        raise AppError(
            code="ALREADY_MEMBER",
            message="User is already a member of this group",
            status=409,
        )

    member = GroupMember(group_id=group.id, user_id=user.id)
    db.session.add(member)
    db.session.commit()

    # Refresh to pick up the new member in the relationship
    db.session.refresh(group)
    return jsonify(_group_response_schema.dump(group)), 201


@groups_bp.route("/<int:group_id>/members/<int:user_id>", methods=["DELETE"])
@require_auth
def remove_member(group_id, user_id):
    group = _require_membership(group_id)

    member = GroupMember.query.filter_by(
        group_id=group.id, user_id=user_id
    ).first()
    if member is None:
        raise AppError(
            code="NOT_FOUND",
            message="Member not found in this group",
            status=404,
        )

    db.session.delete(member)
    db.session.commit()

    db.session.refresh(group)
    return jsonify(_group_response_schema.dump(group)), 200
