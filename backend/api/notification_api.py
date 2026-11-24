from flask import Blueprint, g, request

from backend.extensions import db
from backend.middleware.auth_guard import jwt_required
from backend.models.chat import Notification
from backend.utils.api_response import BizError, ErrorCode, ok

notification_bp = Blueprint("notification", __name__, url_prefix="/api/notifications")


@notification_bp.get("")
@jwt_required
def list_notifications():
    page = max(1, int(request.args.get("page", 1) or 1))
    page_size = min(50, max(1, int(request.args.get("page_size", 10) or 10)))
    query = Notification.query.filter_by(user_id=g.current_user.id).order_by(Notification.id.desc())
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    unread = Notification.query.filter_by(user_id=g.current_user.id, is_read=0).count()
    return ok(
        {
            "list": [n.to_dict() for n in items],
            "total": total,
            "unread": unread,
            "page": page,
            "page_size": page_size,
        }
    )


@notification_bp.delete("/<int:notification_id>")
@jwt_required
def delete_notification(notification_id):
    n = db.session.get(Notification, notification_id)
    if n is None or n.user_id != g.current_user.id:
        raise BizError(ErrorCode.PARAM_INVALID, "通知不存在")
    db.session.delete(n)
    db.session.commit()
    return ok(None, message="通知已删除")


@notification_bp.delete("")
@jwt_required
def clear_notifications():
    removed = Notification.query.filter_by(user_id=g.current_user.id).delete()
    db.session.commit()
    return ok({"deleted": removed}, message="通知已清空")


@notification_bp.post("/read")
@jwt_required
def mark_read():
    data = request.get_json(silent=True) or {}
    notification_id = data.get("id")
    if notification_id:
        n = db.session.get(Notification, notification_id)
        if n is None or n.user_id != g.current_user.id:
            raise BizError(ErrorCode.PARAM_INVALID, "通知不存在")
        n.is_read = 1
    else:
        Notification.query.filter_by(user_id=g.current_user.id, is_read=0).update({"is_read": 1})
    db.session.commit()
    return ok(None, message="已标记为已读")