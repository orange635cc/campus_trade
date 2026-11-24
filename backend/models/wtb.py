from backend.extensions import db
from backend.utils.helpers import utcnow


class WantToBuy(db.Model):
    __tablename__ = "want_to_buys"

    STATUS_OPEN = "open"
    STATUS_SATISFIED = "satisfied"
    STATUS_CLOSED = "closed"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(30), nullable=False)
    description = db.Column(db.String(500))
    category = db.Column(db.String(20), nullable=False)
    budget_min_cents = db.Column(db.Integer)
    budget_max_cents = db.Column(db.Integer)
    status = db.Column(db.String(12), nullable=False, default="open")
    accepted_response_id = db.Column(db.Integer)
    expires_at = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    __table_args__ = (
        db.Index("ix_wtb_status_category_created", "status", "category", "created_at"),
        db.Index("ix_wtb_status_expires", "status", "expires_at"),
    )

    def to_card(self, publisher=None, response_count=0):
        from backend.models.user import User
        from backend.utils.helpers import CATEGORY_LABELS, cents_to_yuan, credit_level

        if publisher is None:
            publisher = db.session.get(User, self.user_id)
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "category_label": CATEGORY_LABELS.get(self.category, self.category),
            "budget_min": cents_to_yuan(self.budget_min_cents) if self.budget_min_cents is not None else None,
            "budget_max": cents_to_yuan(self.budget_max_cents) if self.budget_max_cents is not None else None,
            "status": self.status,
            "response_count": response_count,
            "publisher": {
                "id": publisher.id,
                "nickname": publisher.nickname,
                "avatar": publisher.avatar,
                "credit_level": credit_level(publisher.credit_score),
            } if publisher else None,
            "expires_at": self.expires_at.isoformat() + "Z" if self.expires_at else None,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
        }


class WtbResponse(db.Model):
    __tablename__ = "wtb_responses"

    id = db.Column(db.Integer, primary_key=True)
    wtb_id = db.Column(db.Integer, db.ForeignKey("want_to_buys.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    content = db.Column(db.String(300), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"))
    is_accepted = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    __table_args__ = (
        db.UniqueConstraint("wtb_id", "user_id", name="uq_response_wtb_user"),
    )

    def to_dict(self, responder=None):
        from backend.models.product import Product
        from backend.models.user import User
        from backend.utils.helpers import credit_level

        if responder is None:
            responder = db.session.get(User, self.user_id)
        product = db.session.get(Product, self.product_id) if self.product_id else None
        return {
            "id": self.id,
            "wtb_id": self.wtb_id,
            "content": self.content,
            "is_accepted": bool(self.is_accepted),
            "product": product.to_card() if product else None,
            "responder": {
                "id": responder.id,
                "nickname": responder.nickname,
                "avatar": responder.avatar,
                "credit_level": credit_level(responder.credit_score),
            } if responder else None,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
        }