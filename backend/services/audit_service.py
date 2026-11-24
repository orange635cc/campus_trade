import json

from backend.extensions import db
from backend.models.audit import AuditLog


class AuditService:
    @staticmethod
    def log(operator_id, action, target_type, target_id, before=None, after=None):
        entry = AuditLog(
            operator_id=operator_id,
            action=action,
            target_type=target_type,
            target_id=target_id or 0,
            detail_before=json.dumps(before, ensure_ascii=False) if before is not None else None,
            detail_after=json.dumps(after, ensure_ascii=False) if after is not None else None,
        )
        db.session.add(entry)
        return entry