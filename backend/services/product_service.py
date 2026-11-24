from datetime import timedelta

from flask import current_app, request
from sqlalchemy import or_

from backend.extensions import db
from backend.models.product import Favorite, Product, ProductImage
from backend.models.user import User
from backend.services.credit_service import CreditService
from backend.utils.api_response import BizError, ErrorCode
from backend.utils.helpers import (
    CATEGORY_LABELS,
    CONDITION_LABELS,
    PRODUCT_CATEGORIES,
    PRODUCT_CONDITIONS,
    cents_to_yuan,
    utcnow,
)
from backend.utils.sensitive_words import contains_blocked
from backend.utils.uploader import save_images
from backend.utils.view_dedup import mark_viewed


class ProductService:
    @staticmethod
    def publish(user, form):
        CreditService.check_publish_allowed(user)

        title = (form.get("title") or "").strip()
        if not 1 <= len(title) <= 50:
            raise BizError(ErrorCode.PARAM_INVALID, "标题长度须为 1-50 个字符")

        try:
            price = round(float(form.get("price") or 0), 2)
        except (TypeError, ValueError):
            raise BizError(ErrorCode.PARAM_INVALID, "价格格式非法")
        if not (0 < price <= 99999):
            raise BizError(ErrorCode.PARAM_INVALID, "价格须大于 0 且不超过 99999 元")

        category = form.get("category")
        if category not in PRODUCT_CATEGORIES:
            raise BizError(ErrorCode.PARAM_INVALID, "商品分类取值非法")

        condition = form.get("condition")
        if condition not in PRODUCT_CONDITIONS:
            raise BizError(ErrorCode.PARAM_INVALID, "商品成色取值非法")

        description = (form.get("description") or "").strip()
        if len(description) > 2000:
            raise BizError(ErrorCode.PARAM_INVALID, "描述长度不能超过 2000 个字符")

        blocked = contains_blocked(f"{title} {description}")
        if blocked:
            raise BizError(ErrorCode.CONTENT_BLOCKED, "该类物品禁止在平台交易")

        images = request.files.getlist("images")
        urls = save_images(images)

        product = Product(
            seller_id=user.id,
            title=title,
            price_cents=int(round(price * 100)),
            category=category,
            condition=condition,
            description=description,
            status=Product.STATUS_ON_SALE,
        )
        db.session.add(product)
        db.session.flush()
        for i, url in enumerate(urls):
            db.session.add(ProductImage(product_id=product.id, url=url, sort=i))
        db.session.commit()
        return product

    @staticmethod
    def update(user, product_id, payload):
        product = db.session.get(Product, product_id)
        if product is None:
            raise BizError(ErrorCode.PRODUCT_NOT_FOUND, "商品不存在")
        if product.seller_id != user.id:
            raise BizError(ErrorCode.FORBIDDEN, "只能编辑自己发布的商品")

        active_trade_statuses = (Product.STATUS_RESERVED, Product.STATUS_SOLD)
        new_price = payload.get("price")
        if new_price is not None and product.status in active_trade_statuses:
            raise BizError(ErrorCode.INVALID_STATE_TRANSITION, "交易进行中不可改价")

        if payload.get("title") is not None:
            title = str(payload.get("title")).strip()
            if not 1 <= len(title) <= 50:
                raise BizError(ErrorCode.PARAM_INVALID, "标题长度须为 1-50 个字符")
            product.title = title
        if new_price is not None:
            try:
                price = round(float(new_price), 2)
            except (TypeError, ValueError):
                raise BizError(ErrorCode.PARAM_INVALID, "价格格式非法")
            if not (0 < price <= 99999):
                raise BizError(ErrorCode.PARAM_INVALID, "价格须大于 0 且不超过 99999 元")
            product.price_cents = int(round(price * 100))
        if payload.get("category") is not None:
            if payload.get("category") not in PRODUCT_CATEGORIES:
                raise BizError(ErrorCode.PARAM_INVALID, "商品分类取值非法")
            product.category = payload.get("category")
        if payload.get("condition") is not None:
            if payload.get("condition") not in PRODUCT_CONDITIONS:
                raise BizError(ErrorCode.PARAM_INVALID, "商品成色取值非法")
            product.condition = payload.get("condition")
        if payload.get("description") is not None:
            description = str(payload.get("description")).strip()
            if len(description) > 2000:
                raise BizError(ErrorCode.PARAM_INVALID, "描述长度不能超过 2000 个字符")
            product.description = description

        text_all = f"{product.title} {product.description or ''}"
        if contains_blocked(text_all):
            raise BizError(ErrorCode.CONTENT_BLOCKED, "该类物品禁止在平台交易")

        db.session.commit()
        return product

    @staticmethod
    def off_shelf(user, product_id):
        product = db.session.get(Product, product_id)
        if product is None:
            raise BizError(ErrorCode.PRODUCT_NOT_FOUND, "商品不存在")
        if product.seller_id != user.id:
            raise BizError(ErrorCode.FORBIDDEN, "只能操作自己发布的商品")
        if product.status != Product.STATUS_ON_SALE:
            raise BizError(ErrorCode.INVALID_STATE_TRANSITION, "当前状态不可下架")
        product.status = Product.STATUS_OFF_SHELF
        db.session.commit()
        return product

    @staticmethod
    def delete(user, product_id):
        from pathlib import Path

        from flask import current_app

        from backend.models.product import Favorite, ProductImage
        from backend.models.wtb import WtbResponse

        product = db.session.get(Product, product_id)
        if product is None:
            raise BizError(ErrorCode.PRODUCT_NOT_FOUND, "商品不存在")
        if product.seller_id != user.id:
            raise BizError(ErrorCode.FORBIDDEN, "只能删除自己发布的商品")
        if product.status in (Product.STATUS_RESERVED, Product.STATUS_SOLD):
            raise BizError(ErrorCode.INVALID_STATE_TRANSITION, "商品交易中或已售出，无法删除")

        Favorite.query.filter_by(product_id=product_id).delete(synchronize_session=False)
        WtbResponse.query.filter_by(product_id=product_id).update(
            {WtbResponse.product_id: None}, synchronize_session=False
        )
        images = ProductImage.query.filter_by(product_id=product_id).all()
        upload_dir = Path(current_app.config["UPLOAD_DIR"])
        for img in images:
            if img.url and img.url.startswith("/uploads/"):
                target = upload_dir / img.url.split("/")[-1]
                if target.exists():
                    try:
                        target.unlink()
                    except OSError:
                        pass
            db.session.delete(img)
        db.session.delete(product)
        db.session.commit()
        return True

    @staticmethod
    def list_products(args):
        page = max(1, int(args.get("page", 1) or 1))
        page_size = min(50, max(1, int(args.get("page_size", 12) or 12)))
        query = Product.query.filter(Product.status == Product.STATUS_ON_SALE)

        keyword = (args.get("keyword") or "").strip()
        if keyword:
            query = query.filter(or_(Product.title.contains(keyword), Product.description.contains(keyword)))
        category = args.get("category")
        if category in PRODUCT_CATEGORIES:
            query = query.filter(Product.category == category)
        condition = args.get("condition")
        if condition in PRODUCT_CONDITIONS:
            query = query.filter(Product.condition == condition)

        price_min = args.get("price_min")
        price_max = args.get("price_max")

        def _cents(v):
            try:
                return int(round(float(v) * 100))
            except (TypeError, ValueError):
                return None

        c_min, c_max = _cents(price_min), _cents(price_max)
        if c_min is not None and c_min >= 0:
            query = query.filter(Product.price_cents >= c_min)
        if c_max is not None and c_max > 0:
            query = query.filter(Product.price_cents <= c_max)

        sort = args.get("sort", "publish_time_desc")
        if sort == "price_asc":
            query = query.order_by(Product.price_cents.asc(), Product.id.desc())
        elif sort == "price_desc":
            query = query.order_by(Product.price_cents.desc(), Product.id.desc())
        else:
            query = query.order_by(Product.created_at.desc(), Product.id.desc())

        total = query.count()
        items = query.offset((page - 1) * page_size).limit(page_size).all()
        seller_ids = {p.seller_id for p in items}
        sellers = {u.id: u for u in User.query.filter(User.id.in_(seller_ids)).all()} if seller_ids else {}
        return {
            "list": [p.to_card(sellers.get(p.seller_id)) for p in items],
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    @staticmethod
    def get_detail(product_id):
        product = db.session.get(Product, product_id)
        if product is None:
            raise BizError(ErrorCode.PRODUCT_NOT_FOUND, "商品不存在")
        seller = db.session.get(User, product.seller_id)
        data = product.to_card(seller)
        data["description"] = product.description
        data["images"] = [img.url for img in product.images]
        data["seller"].update(
            {
                "credit_score": seller.credit_score,
                "signature": seller.signature,
                "created_at": seller.created_at.isoformat() + "Z" if seller.created_at else None,
            }
        )
        return product, data

    @staticmethod
    def report_view(product_id, user_key):
        product = db.session.get(Product, product_id)
        if product is None:
            raise BizError(ErrorCode.PRODUCT_NOT_FOUND, "商品不存在")
        if mark_viewed(product_id, user_key):
            product.views = (product.views or 0) + 1
            db.session.commit()
        return {"views": product.views}