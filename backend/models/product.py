from backend.extensions import db
from backend.utils.helpers import utcnow


class Product(db.Model):
    __tablename__ = "products"

    STATUS_ON_SALE = "on_sale"
    STATUS_OFF_SHELF = "off_shelf"
    STATUS_SOLD = "sold"
    STATUS_RESERVED = "reserved"

    id = db.Column(db.Integer, primary_key=True)
    seller_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(50), nullable=False)
    price_cents = db.Column(db.Integer, nullable=False)
    category = db.Column(db.String(20), nullable=False)
    condition = db.Column(db.String(20), nullable=False)
    description = db.Column(db.String(2000))
    status = db.Column(db.String(12), nullable=False, default="on_sale")
    views = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    images = db.relationship(
        "ProductImage", backref="product", cascade="all, delete-orphan",
        order_by="ProductImage.sort", lazy="joined",
    )

    __table_args__ = (
        db.Index("ix_products_status_category_created", "status", "category", "created_at"),
    )

    def to_card(self, seller=None):
        from backend.models.user import User
        from backend.utils.helpers import CATEGORY_LABELS, CONDITION_LABELS, cents_to_yuan, credit_level

        if seller is None:
            seller = db.session.get(User, self.seller_id)
        return {
            "id": self.id,
            "title": self.title,
            "price": cents_to_yuan(self.price_cents),
            "category": self.category,
            "category_label": CATEGORY_LABELS.get(self.category, self.category),
            "condition": self.condition,
            "condition_label": CONDITION_LABELS.get(self.condition, self.condition),
            "cover_url": self.images[0].url if self.images else None,
            "status": "on_sale" if self.status == "reserved" else self.status,
            "status_label": {"on_sale": "在售", "off_shelf": "已下架", "sold": "已售出"}.get(
                "on_sale" if self.status == "reserved" else self.status, self.status
            ),
            "views": self.views,
            "seller": {
                "id": seller.id,
                "nickname": seller.nickname,
                "avatar": seller.avatar,
                "credit_level": credit_level(seller.credit_score),
            } if seller else None,
            "created_at": self.created_at.isoformat() + "Z" if self.created_at else None,
        }


class ProductImage(db.Model):
    __tablename__ = "product_images"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False, index=True)
    url = db.Column(db.String(255), nullable=False)
    sort = db.Column(db.Integer, nullable=False, default=0)


class Favorite(db.Model):
    __tablename__ = "favorites"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    __table_args__ = (
        db.UniqueConstraint("user_id", "product_id", name="uq_favorite_user_product"),
    )