from backend.extensions import db
from backend.utils.helpers import utcnow


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    operator_id = db.Column(db.Integer, nullable=False, index=True)
    action = db.Column(db.String(50), nullable=False)
    target_type = db.Column(db.String(20), nullable=False)
    target_id = db.Column(db.Integer, nullable=False)
    detail_before = db.Column(db.Text)
    detail_after = db.Column(db.Text)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    __table_args__ = (
        db.Index("ix_audit_target", "target_type", "target_id"),
        db.Index("ix_audit_created", "created_at"),
    )

    def to_dict(self):
        import json

        return {
            "id": self.id,
            "operator_id": self.operator_id,
            "action": self.action,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "detail_before": json.loads(self.detail_before) if self.detail_before else None,
            "detail_after": json.loads(self.detail_after) if self.detail_after else None,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
        }