from flask import Blueprint, g, request

from backend.middleware.auth_guard import jwt_required
from backend.services.chat_service import ChatService
from backend.utils.api_response import BizError, ErrorCode, ok

chat_bp = Blueprint("chat", __name__, url_prefix="/api/chat")


@chat_bp.get("/summary")
@jwt_required
def summary():
    return ok(ChatService.summary(g.current_user))


@chat_bp.get("/conversations")
@jwt_required
def list_conversations():
    page = max(1, int(request.args.get("page", 1) or 1))
    page_size = min(50, max(1, int(request.args.get("page_size", 30) or 30)))
    return ok(ChatService.list_conversations(g.current_user, page, page_size))


@chat_bp.post("/conversations")
@jwt_required
def create_conversation():
    data = request.get_json(silent=True) or {}
    peer_id = data.get("peer_id")
    if not peer_id:
        raise BizError(ErrorCode.PARAM_MISSING, "缺少对方用户参数")
    source_product_id = data.get("source_product_id")
    convo, created = ChatService.get_or_create(g.current_user, int(peer_id), source_product_id)
    return ok({"conversation_id": convo.id, "created": created})


@chat_bp.delete("/conversations/<int:conversation_id>")
@jwt_required
def delete_conversation(conversation_id):
    from backend.extensions import db
    from backend.models.chat import Conversation

    convo = db.session.get(Conversation, conversation_id)
    if convo is None:
        raise BizError(ErrorCode.CONVERSATION_NOT_FOUND, "会话不存在")
    ChatService.hide(convo, g.current_user)
    return ok(None, message="聊天记录已删除")


@chat_bp.get("/conversations/<int:conversation_id>/messages")
@jwt_required
def pull_messages(conversation_id):
    after_id = request.args.get("after_id", 0) or 0
    limit = request.args.get("limit", 50) or 50
    from backend.extensions import db
    from backend.models.chat import Conversation

    convo = db.session.get(Conversation, conversation_id)
    if convo is None:
        raise BizError(ErrorCode.CONVERSATION_NOT_FOUND, "会话不存在")
    return ok(ChatService.pull_messages(convo, g.current_user, after_id, int(limit)))


@chat_bp.post("/conversations/<int:conversation_id>/messages")
@jwt_required
def send_message(conversation_id):
    data = request.get_json(silent=True) or {}
    from backend.extensions import db
    from backend.models.chat import Conversation

    convo = db.session.get(Conversation, conversation_id)
    if convo is None:
        raise BizError(ErrorCode.CONVERSATION_NOT_FOUND, "会话不存在")
    msg = ChatService.send_message(convo, g.current_user, data.get("content"))
    return ok(msg.to_dict())