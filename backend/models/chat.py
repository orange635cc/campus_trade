from backend.extensions import db
from backend.utils.helpers import utcnow


class Conversation(db.Model):
    __tablename__ = "conversations"

    id = db.Column(db.Integer, primary_key=True)
    user1_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    user2_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    source_product_id = db.Column(db.Integer, db.ForeignKey("products.id"))
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    user1_cleared_id = db.Column(db.Integer, nullable=False, default=0)
    user2_cleared_id = db.Column(db.Integer, nullable=False, default=0)

    __table_args__ = (
        db.UniqueConstraint("user1_id", "user2_id", name="uq_conversation_pair"),
    )

    def involves(self, user_id):
        return user_id in (self.user1_id, self.user2_id)

    def peer_id(self, user_id):
        return self.user2_id if user_id == self.user1_id else self.user1_id

    def cleared_id(self, user_id):
        return self.user1_cleared_id if user_id == self.user1_id else self.user2_cleared_id

    def set_cleared_id(self, user_id, message_id):
        if user_id == self.user1_id:
            self.user1_cleared_id = message_id
        else:
            self.user2_cleared_id = message_id


class Message(db.Model):
    __tablename__ = "messages"

    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey("conversations.id"), nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    content = db.Column(db.String(500), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    __table_args__ = (
        db.Index("ix_messages_conversation_id", "conversation_id", "id"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "conversation_id": self.conversation_id,
            "sender_id": self.sender_id,
            "content": self.content,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
        }


class ConversationRead(db.Model):
    __tablename__ = "conversation_reads"

    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey("conversations.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    last_read_message_id = db.Column(db.Integer, nullable=False, default=0)

    __table_args__ = (
        db.UniqueConstraint("conversation_id", "user_id", name="uq_read_conversation_user"),
    )


class Notification(db.Model):
    __tablename__ = "notifications"

    TYPES = ("order", "credit", "system", "arbitration", "wtb", "admin")

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    type = db.Column(db.String(20), nullable=False)
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.String(500), nullable=False)
    ref_type = db.Column(db.String(20))
    ref_id = db.Column(db.Integer)
    is_read = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    __table_args__ = (
        db.Index("ix_notifications_user_read", "user_id", "is_read"),

    )

    def to_dict(self):
        return {
            "id": self.id,
            "type": self.type,
            "title": self.title,
            "content": self.content,
            "ref_type": self.ref_type,
            "ref_id": self.ref_id,
            "is_read": bool(self.is_read),
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
        }