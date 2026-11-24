from backend.extensions import db
from backend.utils.helpers import utcnow


class CreditRecord(db.Model):
    __tablename__ = "credit_records"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    delta = db.Column(db.Integer, nullable=False)
    reason = db.Column(db.String(40), nullable=False)
    ref_type = db.Column(db.String(20))
    ref_id = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    __table_args__ = (
        db.Index("ix_credit_user_created", "user_id", "created_at"),

    )

    def to_dict(self):
        return {
            "id": self.id,
            "delta": self.delta,
            "reason": self.reason,
            "ref_type": self.ref_type,
            "ref_id": self.ref_id,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
        }