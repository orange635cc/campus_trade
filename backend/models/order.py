from backend.extensions import db
from backend.utils.helpers import gen_order_no, utcnow


class Order(db.Model):
    __tablename__ = "orders"

    STATUS_PENDING_PAYMENT = "pending_payment"
    STATUS_ESCROWED = "escrowed"
    STATUS_SHIPPED = "shipped"
    STATUS_AWAITING_CONFIRM = "awaiting_confirm"
    STATUS_COMPLETED = "completed"
    STATUS_CANCELLED = "cancelled"
    STATUS_REFUNDING = "refunding"
    STATUS_DISPUTED = "disputed"
    STATUS_REFUNDED = "refunded"

    ALL_STATUSES = (
        "pending_payment", "escrowed", "shipped", "awaiting_confirm",
        "completed", "cancelled", "refunding", "disputed", "refunded",
    )

    DELETABLE_STATUSES = ("completed", "cancelled", "refunded")

    id = db.Column(db.Integer, primary_key=True)
    order_no = db.Column(db.String(40), unique=True, nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False, index=True)
    buyer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    seller_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    amount_cents = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="pending_payment")
    payment_deadline = db.Column(db.DateTime)
    paid_at = db.Column(db.DateTime)
    shipped_at = db.Column(db.DateTime)
    confirm_deadline = db.Column(db.DateTime)
    confirmed_at = db.Column(db.DateTime)
    dispute_frozen = db.Column(db.Integer, nullable=False, default=0)
    refund_reason = db.Column(db.String(300))
    dispute_statement_buyer = db.Column(db.Text)
    dispute_statement_seller = db.Column(db.Text)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    completed_at = db.Column(db.DateTime)
    buyer_deleted = db.Column(db.Integer, nullable=False, default=0)
    seller_deleted = db.Column(db.Integer, nullable=False, default=0)

    __table_args__ = (
        db.Index("ix_orders_status_payment_deadline", "status", "payment_deadline"),
        db.Index("ix_orders_status_confirm_deadline", "status", "confirm_deadline"),
    )

    def __init__(self, *args, **kwargs):
        if "order_no" not in kwargs:
            kwargs["order_no"] = gen_order_no()
        super().__init__(*args, **kwargs)

    def to_summary(self, viewer_id):
        from backend.utils.helpers import cents_to_yuan

        return {
            "id": self.id,
            "order_no": self.order_no,
            "product_id": self.product_id,
            "amount": cents_to_yuan(self.amount_cents),
            "status": self.status,
            "role": "buyer" if viewer_id == self.buyer_id else "seller",
            "payment_deadline": self.payment_deadline.isoformat() + "Z" if self.payment_deadline else None,
            "confirm_deadline": self.confirm_deadline.isoformat() + "Z" if self.confirm_deadline else None,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
            "can_delete": self.status in Order.DELETABLE_STATUSES,
        }

    def to_detail(self, viewer_id):
        from backend.extensions import db as _db
        from backend.models.product import Product
        from backend.models.user import User
        from backend.utils.helpers import cents_to_yuan

        product = _db.session.get(Product, self.product_id)
        buyer = _db.session.get(User, self.buyer_id)
        seller = _db.session.get(User, self.seller_id)
        reviews = OrderReview.query.filter_by(order_id=self.id).all()
        my_review = next((r for r in reviews if r.reviewer_id == viewer_id), None)
        peer_review = next((r for r in reviews if r.reviewer_id != viewer_id), None)
        return {
            "id": self.id,
            "order_no": self.order_no,
            "product": product.to_card(seller) if product else None,
            "buyer": buyer.to_public() if buyer else None,
            "seller": seller.to_public() if seller else None,
            "role": "buyer" if viewer_id == self.buyer_id else "seller",
            "amount": cents_to_yuan(self.amount_cents),
            "status": self.status,
            "payment_deadline": self.payment_deadline.isoformat() + "Z" if self.payment_deadline else None,
            "confirm_deadline": self.confirm_deadline.isoformat() + "Z" if self.confirm_deadline else None,
            "paid_at": self.paid_at.isoformat() + "Z" if self.paid_at else None,
            "shipped_at": self.shipped_at.isoformat() + "Z" if self.shipped_at else None,
            "confirmed_at": self.confirmed_at.isoformat() + "Z" if self.confirmed_at else None,
            "completed_at": self.completed_at.isoformat() + "Z" if self.completed_at else None,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
            "dispute_frozen": bool(self.dispute_frozen),
            "refund_reason": self.refund_reason,
            "my_review": my_review.to_dict() if my_review else None,
            "peer_review": peer_review.to_dict() if peer_review else None,
            "can_delete": self.status in Order.DELETABLE_STATUSES,
        }


class OrderReview(db.Model):
    __tablename__ = "order_reviews"

    RATINGS = ("good", "neutral", "bad")

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False, index=True)
    reviewer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    reviewee_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    rating = db.Column(db.String(10), nullable=False)
    comment = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    __table_args__ = (
        db.UniqueConstraint("order_id", "reviewer_id", name="uq_review_order_reviewer"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "reviewer_id": self.reviewer_id,
            "reviewee_id": self.reviewee_id,
            "rating": self.rating,
            "comment": self.comment,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
        }