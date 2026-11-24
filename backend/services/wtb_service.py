from datetime import timedelta

from flask import current_app
from sqlalchemy import text

from backend.extensions import db
from backend.models.product import Product
from backend.models.user import User
from backend.models.wtb import WantToBuy, WtbResponse
from backend.services.credit_service import CreditService
from backend.services.notify_service import NotifyService
from backend.utils.api_response import BizError, ErrorCode
from backend.utils.helpers import PRODUCT_CATEGORIES, utcnow
from backend.utils.sensitive_words import contains_blocked


class WtbService:
    @staticmethod
    def publish(user, payload):
        CreditService.check_publish_allowed(user)
        title = (payload.get("title") or "").strip()
        if not 1 <= len(title) <= 30:
            raise BizError(ErrorCode.PARAM_INVALID, "求购标题长度须为 1-30 个字符")
        description = (payload.get("description") or "").strip()
        if len(description) > 500:
            raise BizError(ErrorCode.PARAM_INVALID, "求购描述不能超过 500 字")
        category = payload.get("category")
        if category not in PRODUCT_CATEGORIES:
            raise BizError(ErrorCode.PARAM_INVALID, "期望分类取值非法")

        def _cents(v):
            try:
                return int(round(float(v) * 100))
            except (TypeError, ValueError):
                return None

        b_min, b_max = None, None
        raw_min, raw_max = payload.get("budget_min"), payload.get("budget_max")
        if raw_min not in (None, "", 0, "0"):
            b_min = _cents(raw_min)
            if b_min is None or b_min <= 0:
                raise BizError(ErrorCode.BUDGET_RANGE_INVALID, "预算下限格式非法")
        if raw_max not in (None, "", 0, "0"):
            b_max = _cents(raw_max)
            if b_max is None or b_max <= 0:
                raise BizError(ErrorCode.BUDGET_RANGE_INVALID, "预算上限格式非法")
        if b_min is not None and b_max is not None and b_min > b_max:
            raise BizError(ErrorCode.BUDGET_RANGE_INVALID, "最低预算不能高于最高预算")

        blocked = contains_blocked(f"{title} {description}")
        if blocked:
            raise BizError(ErrorCode.CONTENT_BLOCKED, "内容包含违规信息，无法发布")

        wtb = WantToBuy(
            user_id=user.id,
            title=title,
            description=description or None,
            category=category,
            budget_min_cents=b_min,
            budget_max_cents=b_max,
            status=WantToBuy.STATUS_OPEN,
            expires_at=utcnow() + timedelta(days=current_app.config["WTB_EXPIRE_DAYS"]),
        )
        db.session.add(wtb)
        db.session.commit()
        return wtb

    @staticmethod
    def list_wtb(args):
        page = max(1, int(args.get("page", 1) or 1))
        page_size = min(50, max(1, int(args.get("page_size", 12) or 12)))
        query = WantToBuy.query
        status = args.get("status")
        if status in ("open", "satisfied", "closed"):
            query = query.filter(WantToBuy.status == status)
        else:
            query = query.filter(WantToBuy.status != WantToBuy.STATUS_CLOSED)
        keyword = (args.get("keyword") or "").strip()
        if keyword:
            query = query.filter(
                db.or_(WantToBuy.title.contains(keyword), WantToBuy.description.contains(keyword))
            )
        category = args.get("category")
        if category in PRODUCT_CATEGORIES:
            query = query.filter(WantToBuy.category == category)
        query = query.order_by(WantToBuy.created_at.desc(), WantToBuy.id.desc())
        total = query.count()
        items = query.offset((page - 1) * page_size).limit(page_size).all()
        user_ids = {w.user_id for w in items}
        users = {u.id: u for u in User.query.filter(User.id.in_(user_ids)).all()} if user_ids else {}
        cards = []
        for w in items:
            cnt = WtbResponse.query.filter_by(wtb_id=w.id).count()
            cards.append(w.to_card(users.get(w.user_id), cnt))
        return {"list": cards, "total": total, "page": page, "page_size": page_size}

    @staticmethod
    def get_detail(wtb_id):
        wtb = db.session.get(WantToBuy, wtb_id)
        if wtb is None:
            raise BizError(ErrorCode.WTB_NOT_FOUND, "求购信息不存在")
        publisher = db.session.get(User, wtb.user_id)
        responses = (
            WtbResponse.query.filter_by(wtb_id=wtb.id)
            .order_by(WtbResponse.is_accepted.desc(), WtbResponse.created_at.asc())
            .all()
        )
        resp_ids = {r.user_id for r in responses}
        responders = {u.id: u for u in User.query.filter(User.id.in_(resp_ids)).all()} if resp_ids else {}
        return {
            "wtb": wtb.to_card(publisher, len(responses)),
            "responses": [r.to_dict(responders.get(r.user_id)) for r in responses],
        }

    @staticmethod
    def add_response(user, wtb_id, payload):
        wtb = db.session.get(WantToBuy, wtb_id)
        if wtb is None:
            raise BizError(ErrorCode.WTB_NOT_FOUND, "求购信息不存在")
        if wtb.status != WantToBuy.STATUS_OPEN:
            raise BizError(ErrorCode.WTB_ENDED, "该求购已结束")
        if wtb.user_id == user.id:
            raise BizError(ErrorCode.SELF_OPERATION, "不能响应自己发布的求购")
        CreditService.check_publish_allowed(user)
        content = (payload.get("content") or "").strip()
        if not 1 <= len(content) <= 300:
            raise BizError(ErrorCode.PARAM_INVALID, "响应内容长度须为 1-300 个字符")
        if contains_blocked(content):
            raise BizError(ErrorCode.CONTENT_BLOCKED, "内容包含违规信息")

        product_id = payload.get("product_id")
        if product_id is not None:
            product = db.session.get(Product, product_id)
            if product is None or product.seller_id != user.id or product.status != Product.STATUS_ON_SALE:
                raise BizError(ErrorCode.PARAM_INVALID, "附带商品须为自己发布的在售商品")

        exists = WtbResponse.query.filter_by(wtb_id=wtb_id, user_id=user.id).first()
        if exists:
            raise BizError(ErrorCode.DUPLICATE_RESPONSE, "您已响应过该求购，可直接编辑原响应")

        resp = WtbResponse(wtb_id=wtb.id, user_id=user.id, content=content, product_id=product_id)
        db.session.add(resp)
        NotifyService.send_wtb(
            wtb.user_id,
            "收到新的求购响应",
            f"您的求购「{wtb.title}」收到一条新响应，快去看看吧",
            wtb.id,
        )
        db.session.commit()
        return resp

    @staticmethod
    def edit_response(user, response_id, payload):
        resp = db.session.get(WtbResponse, response_id)
        if resp is None:
            raise BizError(ErrorCode.WTB_NOT_FOUND, "响应不存在")
        if resp.user_id != user.id:
            raise BizError(ErrorCode.FORBIDDEN, "只能编辑自己提交的响应")
        wtb = db.session.get(WantToBuy, resp.wtb_id)
        if wtb is None or wtb.status != WantToBuy.STATUS_OPEN:
            raise BizError(ErrorCode.WTB_ENDED, "该求购已结束")
        content = (payload.get("content") or "").strip()
        if not 1 <= len(content) <= 300:
            raise BizError(ErrorCode.PARAM_INVALID, "响应内容长度须为 1-300 个字符")
        if contains_blocked(content):
            raise BizError(ErrorCode.CONTENT_BLOCKED, "内容包含违规信息")
        resp.content = content
        product_id = payload.get("product_id")
        if product_id is not None:
            product = db.session.get(Product, product_id)
            if product is None or product.seller_id != user.id or product.status != Product.STATUS_ON_SALE:
                raise BizError(ErrorCode.PARAM_INVALID, "附带商品须为自己发布的在售商品")
            resp.product_id = product_id
        db.session.commit()
        return resp

    @staticmethod
    def accept_response(user, response_id, confirm):
        if not confirm:
            raise BizError(ErrorCode.PARAM_INVALID, "请先确认采纳操作")
        resp = db.session.get(WtbResponse, response_id)
        if resp is None:
            raise BizError(ErrorCode.WTB_NOT_FOUND, "响应不存在")
        wtb = db.session.get(WantToBuy, resp.wtb_id)
        if wtb is None:
            raise BizError(ErrorCode.WTB_NOT_FOUND, "求购信息不存在")
        if wtb.user_id != user.id:
            raise BizError(ErrorCode.FORBIDDEN, "只有求购发布者可以采纳响应")
        if wtb.status != WantToBuy.STATUS_OPEN:
            raise BizError(ErrorCode.WTB_ENDED, "该求购已结束")
        rows = db.session.execute(
            text("UPDATE want_to_buys SET status = 'satisfied', accepted_response_id = :rid WHERE id = :wid AND status = 'open'"),
            {"rid": response_id, "wid": wtb.id},
        ).rowcount
        if rows == 0:
            raise BizError(ErrorCode.WTB_ENDED, "该求购已结束")
        db.session.execute(
            text("UPDATE wtb_responses SET is_accepted = 1 WHERE id = :rid"),
            {"rid": response_id},
        )
        NotifyService.send_wtb(
            resp.user_id,
            "您的响应被采纳",
            f"您对求购「{wtb.title}」的响应已被采纳，恭喜！",
            wtb.id,
        )
        NotifyService.send_wtb(
            wtb.user_id,
            "已采纳响应",
            f"您已采纳求购「{wtb.title}」的一条响应，可与对方进一步沟通交易",
            wtb.id,
        )
        db.session.commit()
        return wtb

    @staticmethod
    def close(user, wtb_id):
        wtb = db.session.get(WantToBuy, wtb_id)
        if wtb is None:
            raise BizError(ErrorCode.WTB_NOT_FOUND, "求购信息不存在")
        if wtb.user_id != user.id:
            raise BizError(ErrorCode.FORBIDDEN, "只有求购发布者可以关闭求购")
        if wtb.status != WantToBuy.STATUS_OPEN:
            raise BizError(ErrorCode.WTB_ENDED, "该求购已结束")
        wtb.status = WantToBuy.STATUS_CLOSED
        db.session.commit()
        return wtb