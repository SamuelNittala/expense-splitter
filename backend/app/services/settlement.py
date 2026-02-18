from collections import defaultdict

from sqlalchemy import func

from app.extensions import db
from app.models.expense import Expense, ExpenseSplit
from app.models.group import GroupMember
from app.models.payment import Payment


def calculate_balances(group_id: int) -> dict[int, int]:
    """Calculate net balance for each member in a group.

    Positive = owed money (others owe you), negative = owes money (you owe others).

    Logic:
        balance = (what you paid) - (what you owe) + (payments sent) - (payments received)
    """
    # Get all member IDs
    member_rows = (
        db.session.query(GroupMember.user_id)
        .filter(GroupMember.group_id == group_id)
        .all()
    )
    balances: dict[int, int] = {row.user_id: 0 for row in member_rows}

    # Add what each person paid (from expenses)
    paid_totals = (
        db.session.query(Expense.paid_by, func.sum(Expense.amount))
        .filter(Expense.group_id == group_id)
        .group_by(Expense.paid_by)
        .all()
    )
    for user_id, total in paid_totals:
        if user_id in balances:
            balances[user_id] += total

    # Subtract what each person owes (from splits)
    owed_totals = (
        db.session.query(ExpenseSplit.user_id, func.sum(ExpenseSplit.amount))
        .join(Expense, ExpenseSplit.expense_id == Expense.id)
        .filter(Expense.group_id == group_id)
        .group_by(ExpenseSplit.user_id)
        .all()
    )
    for user_id, total in owed_totals:
        if user_id in balances:
            balances[user_id] -= total

    # Add payments sent (payer reduces their debt)
    sent_totals = (
        db.session.query(Payment.paid_by, func.sum(Payment.amount))
        .filter(Payment.group_id == group_id)
        .group_by(Payment.paid_by)
        .all()
    )
    for user_id, total in sent_totals:
        if user_id in balances:
            balances[user_id] += total

    # Subtract payments received (recipient reduces what they're owed)
    received_totals = (
        db.session.query(Payment.paid_to, func.sum(Payment.amount))
        .filter(Payment.group_id == group_id)
        .group_by(Payment.paid_to)
        .all()
    )
    for user_id, total in received_totals:
        if user_id in balances:
            balances[user_id] -= total

    return balances


def calculate_settlements(group_id: int) -> list[dict]:
    """Greedy algorithm to minimize settlement transactions.

    Returns list of {"from": debtor_id, "to": creditor_id, "amount": cents}.
    """
    balances = calculate_balances(group_id)

    # Split into debtors (negative) and creditors (positive)
    debtors = []  # (abs_amount, user_id)
    creditors = []  # (amount, user_id)

    for user_id, balance in balances.items():
        if balance < 0:
            debtors.append([abs(balance), user_id])
        elif balance > 0:
            creditors.append([balance, user_id])

    # Sort descending by amount
    debtors.sort(reverse=True, key=lambda x: x[0])
    creditors.sort(reverse=True, key=lambda x: x[0])

    settlements = []
    i, j = 0, 0

    while i < len(debtors) and j < len(creditors):
        debt = debtors[i][0]
        credit = creditors[j][0]
        transfer = min(debt, credit)

        settlements.append({
            "from": debtors[i][1],
            "to": creditors[j][1],
            "amount": transfer,
        })

        debtors[i][0] -= transfer
        creditors[j][0] -= transfer

        if debtors[i][0] == 0:
            i += 1
        if creditors[j][0] == 0:
            j += 1

    return settlements
