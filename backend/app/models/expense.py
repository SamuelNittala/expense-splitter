from datetime import datetime, timezone

from app.extensions import db


class Expense(db.Model):
    __tablename__ = "expenses"

    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey("groups.id"), nullable=False)
    paid_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    amount = db.Column(db.Integer, nullable=False)  # cents
    description = db.Column(db.String(500), nullable=False)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    splits = db.relationship(
        "ExpenseSplit", backref="expense", lazy="joined", cascade="all, delete-orphan"
    )
    payer = db.relationship("User", foreign_keys=[paid_by])
    group = db.relationship("Group", backref="expenses")

    __table_args__ = (
        db.CheckConstraint("amount > 0", name="expense_amount_positive"),
    )


class ExpenseSplit(db.Model):
    __tablename__ = "expense_splits"

    id = db.Column(db.Integer, primary_key=True)
    expense_id = db.Column(db.Integer, db.ForeignKey("expenses.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    amount = db.Column(db.Integer, nullable=False)  # cents

    user = db.relationship("User", foreign_keys=[user_id])
