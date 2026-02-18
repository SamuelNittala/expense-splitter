import logging

from flask import Blueprint, g, jsonify, request

from app.errors import AppError
from app.extensions import db
from app.models.expense import Expense, ExpenseSplit
from app.models.group import Group
from app.routes.middleware import require_auth
from app.schemas.expense import CreateExpenseSchema, ExpenseResponseSchema
from app.services.splits import calculate_equal_split

logger = logging.getLogger(__name__)

expenses_bp = Blueprint("expenses", __name__)

_create_schema = CreateExpenseSchema()
_expense_response_schema = ExpenseResponseSchema()
_expense_list_schema = ExpenseResponseSchema(many=True)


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


@expenses_bp.route("/<int:group_id>/expenses", methods=["POST"])
@require_auth
def create_expense(group_id):
    group = _require_membership(group_id)
    data = _create_schema.load(request.get_json())

    member_ids = [m.user_id for m in group.members]
    split_amounts = calculate_equal_split(data["amount"], member_ids)

    expense = Expense(
        group_id=group.id,
        paid_by=g.current_user_id,
        amount=data["amount"],
        description=data["description"],
    )
    db.session.add(expense)
    db.session.flush()

    for user_id, share in split_amounts.items():
        split = ExpenseSplit(
            expense_id=expense.id,
            user_id=user_id,
            amount=share,
        )
        db.session.add(split)

    db.session.commit()

    logger.info(
        "expense_created",
        extra={
            "expense_id": expense.id,
            "group_id": group.id,
            "amount": expense.amount,
            "paid_by": expense.paid_by,
        },
    )

    return jsonify(_expense_response_schema.dump(expense)), 201


@expenses_bp.route("/<int:group_id>/expenses", methods=["GET"])
@require_auth
def list_expenses(group_id):
    _require_membership(group_id)

    expenses = (
        Expense.query
        .filter_by(group_id=group_id)
        .order_by(Expense.created_at.desc())
        .all()
    )

    return jsonify(_expense_list_schema.dump(expenses)), 200


@expenses_bp.route("/<int:group_id>/expenses/<int:expense_id>", methods=["DELETE"])
@require_auth
def delete_expense(group_id, expense_id):
    _require_membership(group_id)

    expense = Expense.query.filter_by(id=expense_id, group_id=group_id).first()
    if expense is None:
        raise AppError(code="NOT_FOUND", message="Expense not found", status=404)

    db.session.delete(expense)
    db.session.commit()

    logger.info(
        "expense_deleted",
        extra={"expense_id": expense_id, "group_id": group_id},
    )

    return jsonify({"message": "Expense deleted"}), 200
