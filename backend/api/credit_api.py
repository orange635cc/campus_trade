from flask import Blueprint, g, request

from backend.extensions import db
from backend.middleware.auth_guard import jwt_required
from backend.models.credit import CreditRecord
from backend.utils.api_response import ok
from backend.utils.helpers import CREDIT_LEVEL_LABELS, credit_level

credit_bp = Blueprint("credit", __name__, url_prefix="/api/credit")


@credit_bp.get("/me")
@jwt_required
def my_credit():
    user = g.current_user
    total = CreditRecord.query.filter_by(user_id=user.id).count()
    positive = CreditRecord.query.filter(CreditRecord.user_id == user.id, CreditRecord.delta > 0).count()
    negative = CreditRecord.query.filter(CreditRecord.user_id == user.id, CreditRecord.delta < 0).count()
    return ok(
        {
            "score": user.credit_score,
            "level": credit_level(user.credit_score),
            "level_label": CREDIT_LEVEL_LABELS[credit_level(user.credit_score)],
            "stats": {"total_records": total, "positive": positive, "negative": negative},
        }
    )


@credit_bp.get("/records")
@jwt_required
def my_records():
    page = max(1, int(request.args.get("page", 1) or 1))
    page_size = min(50, max(1, int(request.args.get("page_size", 15) or 15)))
    query = CreditRecord.query.filter_by(user_id=g.current_user.id).order_by(CreditRecord.id.desc())
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    return ok({"list": [r.to_dict() for r in items], "total": total, "page": page, "page_size": page_size})