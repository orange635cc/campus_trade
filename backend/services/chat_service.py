from backend.extensions import db
from backend.models.chat import Conversation, ConversationRead, Message
from backend.models.user import User
from backend.services.credit_service import CreditService
from backend.utils.api_response import BizError, ErrorCode
from backend.utils.helpers import cents_to_yuan, utcnow
from backend.utils.sensitive_words import contains_blocked


class ChatService:
    @staticmethod
    def get_or_create(user, peer_id, source_product_id=None):
        if peer_id == user.id:
            raise BizError(ErrorCode.SELF_OPERATION, "不能与自己发起会话")
        peer = db.session.get(User, peer_id)
        if peer is None:
            raise BizError(ErrorCode.PARAM_INVALID, "对方用户不存在")
        if peer.status in ("banned", "deactivated"):
            raise BizError(ErrorCode.PEER_UNAVAILABLE, "对方账号不可用")
        CreditService.check_chat_allowed(user)

        u1, u2 = (user.id, peer_id) if user.id < peer_id else (peer_id, user.id)
        convo = Conversation.query.filter_by(user1_id=u1, user2_id=u2).first()
        created = False
        if convo is None:
            convo = Conversation(user1_id=u1, user2_id=u2, source_product_id=source_product_id)
            db.session.add(convo)
            db.session.flush()
            created = True
        if created:
            db.session.commit()
        return convo, created

    @staticmethod
    def _get_conversation(conversation_id):
        convo = db.session.get(Conversation, conversation_id)
        if convo is None:
            raise BizError(ErrorCode.CONVERSATION_NOT_FOUND, "会话不存在")
        return convo

    @staticmethod
    def _assert_member(convo, user):
        if not convo.involves(user.id):
            raise BizError(ErrorCode.NOT_CONVERSATION_MEMBER, "非会话参与方")

    @staticmethod
    def send_message(convo, user, content):
        ChatService._assert_member(convo, user)
        content = (content or "").strip()
        if not 1 <= len(content) <= 500:
            raise BizError(ErrorCode.MESSAGE_LENGTH_INVALID, "消息长度须为 1-500 个字符")
        peer = db.session.get(User, convo.peer_id(user.id))
        if peer is None or peer.status in ("banned", "deactivated"):
            raise BizError(ErrorCode.PEER_UNAVAILABLE, "对方账号不可用")
        blocked = contains_blocked(content)
        if blocked:
            raise BizError(ErrorCode.CONTENT_BLOCKED, "消息包含违规内容")
        msg = Message(conversation_id=convo.id, sender_id=user.id, content=content)
        db.session.add(msg)
        ChatService._advance_read(convo, user)
        db.session.commit()
        return msg

    @staticmethod
    def _advance_read(convo, user):
        read = ConversationRead.query.filter_by(conversation_id=convo.id, user_id=user.id).first()
        latest = db.session.query(db.func.max(Message.id)).filter(
            Message.conversation_id == convo.id
        ).scalar() or 0
        if read is None:
            read = ConversationRead(conversation_id=convo.id, user_id=user.id, last_read_message_id=latest)
            db.session.add(read)
        else:
            read.last_read_message_id = max(read.last_read_message_id, latest)
        return read

    @staticmethod
    def hide(convo, user):
        ChatService._assert_member(convo, user)
        latest = db.session.query(db.func.max(Message.id)).filter(
            Message.conversation_id == convo.id
        ).scalar() or 0
        convo.set_cleared_id(user.id, latest)
        read = ConversationRead.query.filter_by(conversation_id=convo.id, user_id=user.id).first()
        if read is not None:
            read.last_read_message_id = latest
        db.session.commit()
        return convo

    @staticmethod
    def _visible(convo, user_id):
        latest = db.session.query(db.func.max(Message.id)).filter(
            Message.conversation_id == convo.id
        ).scalar() or 0
        cleared = convo.cleared_id(user_id)
        return latest > cleared or (latest == 0 and cleared == 0)

    @staticmethod
    def pull_messages(convo, user, after_id, limit):
        ChatService._assert_member(convo, user)
        limit = min(100, max(1, limit))
        after_id = max(0, int(after_id or 0))
        cleared = convo.cleared_id(user.id)
        if after_id <= cleared:
            msgs = (
                Message.query.filter(Message.conversation_id == convo.id, Message.id > cleared)
                .order_by(Message.id.desc())
                .limit(limit)
                .all()
            )
            msgs.reverse()
            if not msgs:
                after_id = cleared
        else:
            msgs = (
                Message.query.filter(Message.conversation_id == convo.id, Message.id > after_id)
                .order_by(Message.id.asc())
                .limit(limit)
                .all()
            )
        ChatService._advance_read(convo, user)
        db.session.commit()
        last_id = msgs[-1].id if msgs else after_id
        return {
            "messages": [m.to_dict() for m in msgs],
            "last_id": last_id,
            "peer": ChatService._peer_summary(convo, user.id),
        }

    @staticmethod
    def _peer_summary(convo, user_id):
        peer = db.session.get(User, convo.peer_id(user_id))
        if peer is None:
            return None
        from backend.utils.helpers import CREDIT_LEVEL_LABELS, credit_level

        return {
            "id": peer.id,
            "nickname": peer.nickname,
            "avatar": peer.avatar,
            "status": peer.status,
            "credit_level": credit_level(peer.credit_score),
            "credit_level_label": CREDIT_LEVEL_LABELS[credit_level(peer.credit_score)],
        }

    @staticmethod
    def list_conversations(user, page, page_size):
        query = Conversation.query.filter(
            db.or_(Conversation.user1_id == user.id, Conversation.user2_id == user.id)
        ).order_by(Conversation.id.desc())
        visible = [c for c in query.all() if ChatService._visible(c, user.id)]
        total = len(visible)
        convos = visible[(page - 1) * page_size : page * page_size]
        result = []
        for convo in convos:
            last_msg = (
                Message.query.filter_by(conversation_id=convo.id)
                .order_by(Message.id.desc())
                .first()
            )
            read = ConversationRead.query.filter_by(conversation_id=convo.id, user_id=user.id).first()
            cursor = read.last_read_message_id if read else 0
            unread = Message.query.filter(
                Message.conversation_id == convo.id,
                Message.id > cursor,
                Message.sender_id != user.id,
            ).count()
            peer = ChatService._peer_summary(convo, user.id)
            source_product = None
            if convo.source_product_id:
                from backend.models.product import Product

                p = db.session.get(Product, convo.source_product_id)
                if p:
                    source_product = {"id": p.id, "title": p.title, "price": cents_to_yuan(p.price_cents)}
            result.append(
                {
                    "id": convo.id,
                    "peer": peer,
                    "last_message": {
                        "content": last_msg.content,
                        "sender_id": last_msg.sender_id,
                        "created_at": last_msg.created_at.isoformat() + "Z",
                    } if last_msg else None,
                    "unread": unread,
                    "source_product": source_product,
                    "created_at": convo.created_at.isoformat() + "Z" if convo.created_at else None,
                }
            )
        return {"list": result, "total": total, "page": page, "page_size": page_size}

    @staticmethod
    def summary(user):
        convos = Conversation.query.filter(
            db.or_(Conversation.user1_id == user.id, Conversation.user2_id == user.id)
        ).all()
        chat_unread = 0
        for convo in convos:
            if not ChatService._visible(convo, user.id):
                continue
            read = ConversationRead.query.filter_by(conversation_id=convo.id, user_id=user.id).first()
            cursor = read.last_read_message_id if read else 0
            cnt = Message.query.filter(
                Message.conversation_id == convo.id,
                Message.id > cursor,
                Message.sender_id != user.id,
            ).count()
            chat_unread += cnt
        from backend.models.chat import Notification

        notif_unread = Notification.query.filter_by(user_id=user.id, is_read=0).count()
        return {"chat_unread": chat_unread, "notification_unread": notif_unread, "total": chat_unread + notif_unread}