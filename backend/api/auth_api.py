from flask import Blueprint, current_app, request

from backend.extensions import db
from backend.middleware.auth_guard import issue_token, jwt_required
from backend.models.user import User
from backend.utils.api_response import BizError, ErrorCode, ok
from backend.utils.helpers import utcnow
from backend.utils.validator import (
    EMAIL_FORMAT_MESSAGE,
    ValidationError,
    is_allowed_email_domain,
    normalize_and_check_email,
    require_regex,
    require_str,
    validate_password,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

EMAIL_DOMAIN_MESSAGE = "请使用学校校园邮箱（如 xxx@bit.edu.cn、xxx@buaa.edu.cn 等 edu.cn 邮箱）"


def _domain_hint(raw):
    text = str(raw or "")
    if "@" not in text:
        return ""
    return text.rsplit("@", 1)[-1].strip().lower()[:120]


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    student_id = require_regex(data, "student_id", r"\d{8,12}", "学号须为 8-12 位数字")
    email_input = require_str(data, "email", 3, 120, "邮箱")
    try:
        email, domain = normalize_and_check_email(email_input)
    except ValidationError:
        current_app.logger.warning(
            "register rejected reason=EMAIL_FORMAT_INVALID domain=%s", _domain_hint(email_input)
        )
        raise
    if not is_allowed_email_domain(domain, current_app.config["ALLOWED_EMAIL_DOMAINS"]):
        current_app.logger.warning("register rejected reason=DOMAIN_NOT_ALLOWED domain=%s", domain)
        raise BizError(ErrorCode.PARAM_INVALID, EMAIL_DOMAIN_MESSAGE)
    password = data.get("password") or ""
    pwd_error = validate_password(password)
    if pwd_error:
        raise BizError(ErrorCode.PASSWORD_WEAK, pwd_error)
    nickname = require_str(data, "nickname", 1, 20, "昵称")

    if User.query.filter_by(student_id=student_id).first():
        raise BizError(ErrorCode.STUDENT_ID_TAKEN, "该学号已被注册")
    if User.query.filter_by(email=email).first():
        raise BizError(ErrorCode.EMAIL_TAKEN, "该邮箱已被注册")

    user = User(
        student_id=student_id,
        email=email,
        nickname=nickname,
        role="user",
        status="active",
        credit_score=current_app.config["INIT_CREDIT_SCORE"],
        balance=0,
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return ok({"token": issue_token(user), "user": user.to_me()})


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    account = require_str(data, "account", 1, 120, "账号")
    password = data.get("password") or ""
    user = User.query.filter(
        db.or_(User.student_id == account, User.email == account.lower())
    ).first()
    if user is None:
        raise BizError(ErrorCode.PASSWORD_WRONG, "账号或密码错误")
    if user.is_locked():
        remain = int((user.locked_until - utcnow()).total_seconds() // 60) + 1
        raise BizError(ErrorCode.ACCOUNT_LOCKED, f"密码错误次数过多，账号已锁定，请 {remain} 分钟后重试")
    if user.status == "banned":
        raise BizError(ErrorCode.ACCOUNT_BANNED, "账号已被封禁，如有疑问请联系管理员")
    if user.status == "deactivated":
        raise BizError(ErrorCode.ACCOUNT_DEACTIVATED, "该账号已注销，无法登录")
    if not user.check_password(password):
        user.failed_attempts = (user.failed_attempts or 0) + 1
        left = 5 - user.failed_attempts
        if user.failed_attempts >= 5:
            from datetime import timedelta

            user.locked_until = utcnow() + timedelta(minutes=15)
            user.failed_attempts = 0
            db.session.commit()
            raise BizError(ErrorCode.ACCOUNT_LOCKED, "密码错误次数过多，账号已锁定，请 15 分钟后重试")
        db.session.commit()
        raise BizError(ErrorCode.PASSWORD_WRONG, f"账号或密码错误，还可尝试 {left} 次")
    user.failed_attempts = 0
    user.locked_until = None
    db.session.commit()
    return ok({"token": issue_token(user), "user": user.to_me()})


@auth_bp.get("/me")
@jwt_required
def me():
    from flask import g

    return ok(g.current_user.to_me())


@auth_bp.put("/profile")
@jwt_required
def update_profile():
    from flask import g

    data = request.get_json(silent=True) or {}
    user = g.current_user
    if "nickname" in data:
        nickname = require_str(data, "nickname", 1, 20, "昵称")
        user.nickname = nickname
    if "signature" in data:
        sig = data.get("signature")
        if sig is not None and len(str(sig)) > 100:
            raise BizError(ErrorCode.NICKNAME_INVALID, "签名不能超过 100 字")
        user.signature = str(sig).strip() or None if sig is not None else None
    if "trade_location" in data:
        loc = data.get("trade_location")
        if loc is not None and len(str(loc)) > 50:
            raise BizError(ErrorCode.NICKNAME_INVALID, "常用交易地点不能超过 50 字")
        user.trade_location = str(loc).strip() or None if loc is not None else None
    db.session.commit()
    return ok(user.to_me())


@auth_bp.put("/password")
@jwt_required
def change_password():
    from flask import g

    data = request.get_json(silent=True) or {}
    old_password = data.get("old_password") or ""
    new_password = data.get("new_password") or ""
    if not g.current_user.check_password(old_password):
        raise BizError(ErrorCode.PASSWORD_WRONG, "旧密码错误")
    pwd_error = validate_password(new_password)
    if pwd_error:
        raise BizError(ErrorCode.PASSWORD_WEAK, pwd_error)
    g.current_user.set_password(new_password)
    db.session.commit()
    return ok(None, message="密码修改成功")

@auth_bp.delete("/account")
@jwt_required
def deactivate_account():
    import secrets
    from pathlib import Path

    from flask import current_app, g

    from backend.models.order import Order
    from backend.models.product import Favorite, Product, ProductImage
    from backend.models.wtb import WantToBuy, WtbResponse

    data = request.get_json(silent=True) or {}
    password = data.get("password") or ""
    if data.get("confirm") is not True:
        raise BizError(ErrorCode.PARAM_INVALID, "请先确认注销操作")
    user = g.current_user
    if user.role == "admin":
        raise BizError(ErrorCode.ADMIN_OPERATION_INVALID, "管理员账号不可注销")
    if not user.check_password(password):
        raise BizError(ErrorCode.PASSWORD_WRONG, "密码错误，无法注销")

    active_statuses = (
        "pending_payment", "escrowed", "shipped", "awaiting_confirm", "refunding", "disputed",
    )
    active_orders = Order.query.filter(
        Order.status.in_(active_statuses),
        db.or_(Order.buyer_id == user.id, Order.seller_id == user.id),
    ).count()
    if active_orders > 0:
        raise BizError(
            ErrorCode.ACCOUNT_HAS_ACTIVE_ORDERS,
            f"您有 {active_orders} 笔进行中的交易，请先完成或取消后再注销",
        )

    products = Product.query.filter_by(seller_id=user.id).filter(
        Product.status.in_((Product.STATUS_ON_SALE, Product.STATUS_OFF_SHELF))
    ).all()
    upload_dir = Path(current_app.config["UPLOAD_DIR"])
    for product in products:
        Favorite.query.filter_by(product_id=product.id).delete(synchronize_session=False)
        WtbResponse.query.filter_by(product_id=product.id).update(
            {WtbResponse.product_id: None}, synchronize_session=False
        )
        for img in ProductImage.query.filter_by(product_id=product.id).all():
            if img.url and img.url.startswith("/uploads/"):
                target = upload_dir / img.url.split("/")[-1]
                if target.exists():
                    try:
                        target.unlink()
                    except OSError:
                        pass
            db.session.delete(img)
        db.session.delete(product)

    Favorite.query.filter_by(user_id=user.id).delete(synchronize_session=False)

    WtbResponse.query.filter(WtbResponse.user_id == user.id).update(
        {WtbResponse.product_id: None}, synchronize_session=False
    )
    my_responses = WtbResponse.query.filter_by(user_id=user.id).all()
    for resp in my_responses:
        WantToBuy.query.filter(WantToBuy.accepted_response_id == resp.id).update(
            {WantToBuy.accepted_response_id: None}, synchronize_session=False
        )
        db.session.delete(resp)

    my_wtbs = WantToBuy.query.filter_by(user_id=user.id).all()
    for wtb in my_wtbs:
        WtbResponse.query.filter_by(wtb_id=wtb.id).delete(synchronize_session=False)
        db.session.delete(wtb)

    user.student_id = f"deleted_{user.id}"
    user.email = f"deleted_{user.id}@deleted.local"
    user.nickname = "已注销用户"
    user.avatar = None
    user.signature = None
    user.trade_location = None
    user.status = "deactivated"
    user.ban_reason = None
    user.locked_until = None
    user.failed_attempts = 0
    user.password_hash = "deactivated:" + secrets.token_hex(32)

    db.session.commit()
    return ok(None, message="账号已注销")