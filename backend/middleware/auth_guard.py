from datetime import datetime, timedelta
from functools import wraps

import jwt
from flask import g, request

from backend.extensions import db
from backend.models.user import User
from backend.utils.api_response import BizError, ErrorCode


def issue_token(user):
    from flask import current_app

    payload = {
        "user_id": user.id,
        "role": user.role,
        "exp": datetime.utcnow() + timedelta(hours=current_app.config["JWT_EXPIRES_HOURS"]),
    }
    return jwt.encode(payload, current_app.config["SECRET_KEY"], algorithm="HS256")


def _load_user_from_token():
    from flask import current_app

    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        raise BizError(ErrorCode.UNAUTHORIZED, "未登录，请先登录")
    token = auth[7:].strip()
    try:
        payload = jwt.decode(token, current_app.config["SECRET_KEY"], algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise BizError(ErrorCode.UNAUTHORIZED, "登录已过期，请重新登录")
    except jwt.InvalidTokenError:
        raise BizError(ErrorCode.UNAUTHORIZED, "登录凭证无效，请重新登录")
    user = db.session.get(User, payload.get("user_id"))
    if user is None:
        raise BizError(ErrorCode.UNAUTHORIZED, "账号不存在")
    return user


def _ensure_active(user):
    if user.status == "banned":
        raise BizError(
            ErrorCode.ACCOUNT_BANNED,
            f"账号已被封禁，如有疑问请联系管理员"
            + (f"（原因：{user.ban_reason}）" if user.ban_reason else ""),
        )
    if user.status == "deactivated":
        raise BizError(ErrorCode.ACCOUNT_DEACTIVATED, "该账号已注销")


def jwt_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        user = _load_user_from_token()
        _ensure_active(user)
        g.current_user = user
        return f(*args, **kwargs)

    return wrapper


def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        user = _load_user_from_token()
        _ensure_active(user)
        if user.role != "admin":
            try:
                from backend.services.audit_service import AuditService

                AuditService.log(
                    operator_id=user.id,
                    action="UNAUTHORIZED_ADMIN_ACCESS",
                    target_type="admin_api",
                    target_id=0,
                    before=None,
                    after={"path": request.path},
                )
                db.session.commit()
            except Exception:
                db.session.rollback()
            raise BizError(ErrorCode.FORBIDDEN, "无权限执行该操作")
        g.current_user = user
        return f(*args, **kwargs)

    return wrapper