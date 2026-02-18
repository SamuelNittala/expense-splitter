import logging

from flask import Blueprint, g, jsonify, request

from app.errors import AppError
from app.extensions import db
from app.models.group import Group
from app.models.payment import Payment
from app.models.user import User
from app.routes.middleware import require_auth
from app.schemas.settlement import RecordPaymentSchema, PaymentResponseSchema
from app.services.settlement import calculate_balances, calculate_settlements

logger = logging.getLogger(__name__)

settlements_bp = Blueprint("settlements", __name__)

_payment_schema = RecordPaymentSchema()
_payment_response_schema = PaymentResponseSchema()


def _require_membership(group_id):
    """Load group and verify current user is a member."""
    group = db.session.get(Group, group_id)
    if group is None:
        raise AppError(code="NOT_FOUND", message="Group not found", status=404)

    is_member = any(m.user_id == g.current_user_id for m in group.members)
    if not is_member:
        raise AppError(
            code="FORBIDDEN", message="You are not a member of this group", status=403
        )
    return group


@settlements_bp.route("/<int:group_id>/balances", methods=["GET"])
@require_auth
def get_balances(group_id):
    group = _require_membership(group_id)
    balances = calculate_balances(group_id)

    # Build response with user names
    result = []
    for member in group.members:
        user = member.user
        result.append({
            "user_id": user.id,
            "name": user.name,
            "balance": balances.get(user.id, 0),
        })

    return jsonify(result), 200


@settlements_bp.route("/<int:group_id>/settlements", methods=["GET"])
@require_auth
def get_settlements(group_id):
    group = _require_membership(group_id)
    settlements = calculate_settlements(group_id)

    # Build user name lookup
    user_names = {m.user_id: m.user.name for m in group.members}

    result = []
    for s in settlements:
        result.append({
            "from_id": s["from"],
            "from_name": user_names.get(s["from"], "Unknown"),
            "to_id": s["to"],
            "to_name": user_names.get(s["to"], "Unknown"),
            "amount": s["amount"],
        })

    return jsonify(result), 200


@settlements_bp.route("/<int:group_id>/payments", methods=["POST"])
@require_auth
def record_payment(group_id):
    group = _require_membership(group_id)
    data = _payment_schema.load(request.get_json())

    paid_to = data["paid_to"]

    # Can't pay yourself
    if paid_to == g.current_user_id:
        raise AppError(
            code="INVALID_PAYMENT", message="Cannot pay yourself", status=400
        )

    # Recipient must be a group member
    member_ids = {m.user_id for m in group.members}
    if paid_to not in member_ids:
        raise AppError(
            code="NOT_FOUND", message="Recipient is not a member of this group", status=404
        )

    payment = Payment(
        group_id=group_id,
        paid_by=g.current_user_id,
        paid_to=paid_to,
        amount=data["amount"],
    )
    db.session.add(payment)
    db.session.commit()

    logger.info(
        "payment_recorded",
        extra={
            "payment_id": payment.id,
            "group_id": group_id,
            "paid_by": payment.paid_by,
            "paid_to": payment.paid_to,
            "amount": payment.amount,
        },
    )

    return jsonify(_payment_response_schema.dump(payment)), 201
