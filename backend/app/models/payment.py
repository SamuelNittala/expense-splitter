from datetime import datetime, timezone

from app.extensions import db


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey("groups.id"), nullable=False)
    paid_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    paid_to = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    amount = db.Column(db.Integer, nullable=False)  # cents
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    payer = db.relationship("User", foreign_keys=[paid_by])
    recipient = db.relationship("User", foreign_keys=[paid_to])
    group = db.relationship("Group", backref="payments")

    __table_args__ = (
        db.CheckConstraint("amount > 0", name="payment_amount_positive"),
        db.CheckConstraint("paid_by != paid_to", name="payment_not_self"),
    )
