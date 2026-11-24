from flask import current_app
from sqlalchemy.exc import IntegrityError

from backend.extensions import db
from backend.models.product import Favorite, Product
from backend.models.user import User
from backend.utils.api_response import BizError, ErrorCode


class FavoriteService:
    @staticmethod
    def add(user, product_id):
        product = db.session.get(Product, product_id)
        if product is None:
            raise BizError(ErrorCode.PRODUCT_NOT_FOUND, "商品不存在")
        if product.status != Product.STATUS_ON_SALE:
            raise BizError(ErrorCode.PRODUCT_NOT_ON_SALE, "只能收藏在售商品")
        exists = Favorite.query.filter_by(user_id=user.id, product_id=product_id).first()
        if exists:
            return exists
        count = Favorite.query.filter_by(user_id=user.id).count()
        if count >= current_app.config["MAX_FAVORITES"]:
            raise BizError(ErrorCode.PARAM_INVALID, "收藏已满，请先清理")
        fav = Favorite(user_id=user.id, product_id=product_id)
        db.session.add(fav)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            existing = Favorite.query.filter_by(user_id=user.id, product_id=product_id).first()
            if existing:
                return existing
            raise
        return fav

    @staticmethod
    def remove(user, product_id):
        fav = Favorite.query.filter_by(user_id=user.id, product_id=product_id).first()
        if fav is None:
            raise BizError(ErrorCode.PARAM_INVALID, "未收藏该商品")
        db.session.delete(fav)
        db.session.commit()
        return True

    @staticmethod
    def list_favorites(user, page, page_size):
        query = Favorite.query.filter_by(user_id=user.id).order_by(Favorite.created_at.desc())
        total = query.count()
        favs = query.offset((page - 1) * page_size).limit(page_size).all()
        result = []
        for fav in favs:
            product = db.session.get(Product, fav.product_id)
            card = product.to_card() if product else None
            if card:
                card["favorited_at"] = fav.created_at.isoformat() + "Z" if fav.created_at else None
            result.append({"favorite_id": fav.id, "product": card})
        return {"list": result, "total": total, "page": page, "page_size": page_size}