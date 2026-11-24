from datetime import datetime

from werkzeug.security import check_password_hash, generate_password_hash

from backend.extensions import db
from backend.utils.helpers import utcnow


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(16), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    nickname = db.Column(db.String(20), nullable=False)
    avatar = db.Column(db.String(255))
    signature = db.Column(db.String(100))
    trade_location = db.Column(db.String(50))
    role = db.Column(db.String(10), nullable=False, default="user")
    status = db.Column(db.String(10), nullable=False, default="active", index=True)
    ban_reason = db.Column(db.String(200))
    credit_score = db.Column(db.Integer, nullable=False, default=80)
    balance = db.Column(db.Integer, nullable=False, default=0)
    failed_attempts = db.Column(db.Integer, nullable=False, default=0)
    locked_until = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def set_password(self, raw):
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw):
        return check_password_hash(self.password_hash, raw)

    def is_locked(self):
        return self.locked_until is not None and self.locked_until > utcnow()

    def to_public(self):
        from backend.utils.helpers import CREDIT_LEVEL_LABELS, credit_level

        return {
            "id": self.id,
            "nickname": self.nickname,
            "avatar": self.avatar,
            "signature": self.signature,
            "role": self.role,
            "credit_score": self.credit_score,
            "credit_level": credit_level(self.credit_score),
            "credit_level_label": CREDIT_LEVEL_LABELS[credit_level(self.credit_score)],
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
        }

    def to_me(self):
        from backend.utils.helpers import cents_to_yuan

        data = self.to_public()
        data.update(
            {
                "student_id": self.student_id,
                "email": self.email,
                "status": self.status,
                "balance": cents_to_yuan(self.balance),
                "trade_location": self.trade_location,
            }
        )
        return data


class BalanceTransaction(db.Model):
    __tablename__ = "balance_transactions"

    TX_TYPES = ("recharge", "escrow_out", "escrow_refund", "release_in", "arbitration_refund", "withdraw", "manual_adjust")

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    type = db.Column(db.String(24), nullable=False)
    amount_cents = db.Column(db.Integer, nullable=False)
    balance_after_cents = db.Column(db.Integer, nullable=False)
    order_no = db.Column(db.String(40), index=True)
    source = db.Column(db.String(10), nullable=False, default="user")
    remark = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    __table_args__ = (
        db.Index("ix_balance_user_created", "user_id", "created_at"),
    )

    def to_dict(self):
        from backend.utils.helpers import cents_to_yuan

        return {
            "id": self.id,
            "type": self.type,
            "amount": cents_to_yuan(self.amount_cents),
            "direction": "in" if self.amount_cents > 0 else "out",
            "balance_after": cents_to_yuan(self.balance_after_cents),
            "order_no": self.order_no,
            "source": self.source,
            "remark": self.remark,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
        }