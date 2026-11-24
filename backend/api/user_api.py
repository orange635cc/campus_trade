from flask import Blueprint, g, request

from backend.extensions import db
from backend.middleware.auth_guard import jwt_required
from backend.models.chat import Conversation
from backend.models.user import User
from backend.utils.api_response import BizError, ErrorCode, ok
from backend.utils.uploader import save_image

user_bp = Blueprint("user", __name__, url_prefix="/api/users")


@user_bp.get("/<int:user_id>")
@jwt_required
def public_profile(user_id):
    me = g.current_user
    target = db.session.get(User, user_id)
    if target is None:
        raise BizError(ErrorCode.PARAM_INVALID, "用户不存在")
    data = target.to_public()
    is_peer = False
    if me.id != target.id:
        convo = Conversation.query.filter(
            db.or_(
                db.and_(Conversation.user1_id == me.id, Conversation.user2_id == target.id),
                db.and_(Conversation.user1_id == target.id, Conversation.user2_id == me.id),
            )
        ).first()
        is_peer = convo is not None
    data["trade_location"] = target.trade_location if (me.id == target.id or is_peer or me.role == "admin") else None
    return ok(data)


@user_bp.post("/avatar")
@jwt_required
def upload_avatar():
    file = request.files.get("file")
    url = save_image(file)
    g.current_user.avatar = url
    db.session.commit()
    return ok({"avatar": url})