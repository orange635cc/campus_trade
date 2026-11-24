from datetime import timedelta

from flask import current_app
from sqlalchemy import text

from backend.extensions import db

from backend.models.order import Order, OrderReview
from backend.models.product import Product
from backend.models.wtb import WtbResponse
from backend.services.credit_service import CreditService
from backend.services.notify_service import NotifyService
from backend.services.wallet_service import WalletService
from backend.utils.api_response import BizError, ErrorCode
from backend.utils.helpers import cents_to_yuan, utcnow


TRANSITIONS = {
    ("pending_payment", "buyer_pay"): "escrowed",
    ("pending_payment", "buyer_cancel"): "cancelled",
    ("escrowed", "seller_ship"): "awaiting_confirm",
    ("escrowed", "buyer_request_refund"): "refunding",
    ("refunding", "seller_agree_refund"): "refunded",
    ("refunding", "seller_reject_refund"): "escrowed",
    ("refunding", "open_dispute"): "disputed",
    ("escrowed", "open_dispute"): "disputed",
    ("awaiting_confirm", "open_dispute"): "disputed",
    ("awaiting_confirm", "buyer_confirm"): "completed",
    ("disputed", "admin_arbitrate_release"): "completed",
    ("disputed", "admin_arbitrate_refund"): "refunded",
}


class OrderService:
    @staticmethod
    def _transition(order, event):
        key = (order.status, event)
        target = TRANSITIONS.get(key)
        if target is None:
            current_app.logger.warning(
                "invalid state transition order=%s status=%s event=%s", order.id, order.status, event
            )
            raise BizError(ErrorCode.INVALID_STATE_TRANSITION, "当前订单状态不支持该操作")
        return target

    @staticmethod
    def _get_order(order_id):
        order = db.session.get(Order, order_id)
        if order is None:
            raise BizError(ErrorCode.ORDER_NOT_FOUND, "订单不存在")
        return order

    @staticmethod
    def create(user, product_id):

        product = db.session.get(Product, product_id)
        if product is None:
            raise BizError(ErrorCode.PRODUCT_NOT_FOUND, "商品不存在")
        if product.seller_id == user.id:
            raise BizError(ErrorCode.SELF_OPERATION, "不能购买自己发布的商品")
        if product.status == Product.STATUS_OFF_SHELF:
            raise BizError(ErrorCode.PRODUCT_NOT_ON_SALE, "商品已下架")
        if product.status == Product.STATUS_SOLD:
            raise BizError(ErrorCode.PRODUCT_NOT_ON_SALE, "手慢了，商品已被买走")
        if product.status == Product.STATUS_RESERVED:
            raise BizError(ErrorCode.PRODUCT_IN_TRADE, "商品交易中")

        rows = db.session.execute(
            text("UPDATE products SET status = 'reserved' WHERE id = :pid AND status = 'on_sale'"),
            {"pid": product_id},
        ).rowcount
        if rows == 0:
            raise BizError(ErrorCode.PRODUCT_IN_TRADE, "商品交易中")

        now = utcnow()
        order = Order(
            product_id=product.id,
            buyer_id=user.id,
            seller_id=product.seller_id,
            amount_cents=product.price_cents,
            status=Order.STATUS_PENDING_PAYMENT,
            payment_deadline=now + timedelta(hours=current_app.config["PAYMENT_TIMEOUT_HOURS"]),
        )
        db.session.add(order)
        db.session.commit()
        return order

    @staticmethod
    def pay(user, order_id, confirm):
        if not confirm:
            raise BizError(ErrorCode.PARAM_INVALID, "请先确认付款操作")
        order = OrderService._get_order(order_id)
        if order.buyer_id != user.id:
            raise BizError(ErrorCode.ORDER_ACCESS_DENIED, "非本订单买家，无法操作")
        target = OrderService._transition(order, "buyer_pay")

        now = utcnow()
        if order.payment_deadline and now > order.payment_deadline:
            raise BizError(ErrorCode.INVALID_STATE_TRANSITION, "订单已超时，无法付款")

        rows = db.session.execute(
            text(
                "UPDATE orders SET status = :target, paid_at = :paid_at "
                "WHERE id = :oid AND status = :current"
            ),
            {
                "target": target,
                "paid_at": now,
                "oid": order.id,
                "current": Order.STATUS_PENDING_PAYMENT,
            },
        ).rowcount
        if rows == 0:
            db.session.rollback()
            raise BizError(ErrorCode.INVALID_STATE_TRANSITION, "订单已支付或状态已变更，请刷新后重试")

        try:
            WalletService.escrow_out(order.buyer_id, order.amount_cents, order.order_no)
        except BizError:
            db.session.rollback()
            raise

        order.status = target
        order.paid_at = now
        NotifyService.send_order(
            order.seller_id,
            "买家已付款",
            f"买家已付款，资金 {cents_to_yuan(order.amount_cents)} 元已托管，请发货",
            order.id,
        )
        db.session.commit()

        from backend.models.user import User

        buyer_u = db.session.get(User, order.buyer_id)
        return order, buyer_u

    @staticmethod
    def cancel(user, order_id):
        order = OrderService._get_order(order_id)
        if order.buyer_id != user.id:
            raise BizError(ErrorCode.ORDER_ACCESS_DENIED, "非本订单买家，无法操作")
        target = OrderService._transition(order, "buyer_cancel")
        order.status = target
        db.session.execute(
            text("UPDATE products SET status = 'on_sale' WHERE id = :pid AND status = 'reserved'"),
            {"pid": order.product_id},
        )
        db.session.commit()
        return order

    @staticmethod
    def ship(user, order_id):
        order = OrderService._get_order(order_id)
        if order.seller_id != user.id:
            raise BizError(ErrorCode.ORDER_ACCESS_DENIED, "非本订单卖家，无法操作")
        target = OrderService._transition(order, "seller_ship")
        now = utcnow()
        order.status = target
        order.shipped_at = now
        order.confirm_deadline = now + timedelta(days=current_app.config["AUTO_CONFIRM_DAYS"])
        NotifyService.send_order(
            order.buyer_id,
            "卖家已发货",
            f"卖家已发货，请在 {current_app.config['AUTO_CONFIRM_DAYS']} 天内确认收货，超时将自动确认放款",
            order.id,
        )
        db.session.commit()
        return order

    @staticmethod
    def confirm(user, order_id, confirm, auto=False):
        if not auto and not confirm:
            raise BizError(ErrorCode.PARAM_INVALID, "请先确认收货操作")
        order = OrderService._get_order(order_id)
        if not auto:
            if order.buyer_id != user.id:
                raise BizError(ErrorCode.ORDER_ACCESS_DENIED, "非本订单买家，无法操作")
        if order.dispute_frozen:
            raise BizError(ErrorCode.INVALID_STATE_TRANSITION, "订单纠纷处理中，暂时无法确认收货")
        target = OrderService._transition(order, "buyer_confirm")

        now = utcnow()
        rows = db.session.execute(
            text(
                "UPDATE orders SET status = :target, confirmed_at = :now, completed_at = :now "
                "WHERE id = :oid AND status = :current"
            ),
            {
                "target": target,
                "now": now,
                "oid": order.id,
                "current": Order.STATUS_AWAITING_CONFIRM,
            },
        ).rowcount
        if rows == 0:
            db.session.rollback()
            raise BizError(ErrorCode.INVALID_STATE_TRANSITION, "订单状态已变更，请刷新后重试")

        order.status = target
        order.confirmed_at = now
        order.completed_at = now
        try:
            OrderService._complete(order, manual_confirm=not auto)
        except BizError:
            db.session.rollback()
            raise
        db.session.commit()
        return order

    @staticmethod
    def _complete(order, manual_confirm):
        now = utcnow()
        order.status = Order.STATUS_COMPLETED
        order.confirmed_at = now
        order.completed_at = now
        WalletService.release_in(order.seller_id, order.amount_cents, order.order_no)
        db.session.execute(
            text("UPDATE products SET status = 'sold' WHERE id = :pid"),
            {"pid": order.product_id},
        )

        if order.paid_at and order.shipped_at and (order.shipped_at - order.paid_at) <= timedelta(hours=24):
            CreditService.apply(order.seller_id, 2, "ON_TIME_SHIP", ref_type="order", ref_id=order.id)
        if manual_confirm and order.shipped_at and (now - order.shipped_at) <= timedelta(hours=48):
            CreditService.apply(order.buyer_id, 1, "TIMELY_CONFIRM", ref_type="order", ref_id=order.id)
        if not order.dispute_frozen:
            CreditService.apply(order.seller_id, 1, "CLEAN_COMPLETE", ref_type="order", ref_id=order.id)
            CreditService.apply(order.buyer_id, 1, "CLEAN_COMPLETE", ref_type="order", ref_id=order.id)

        accepted = WtbResponse.query.filter_by(product_id=order.product_id, is_accepted=1).first()
        if accepted:
            CreditService.apply(accepted.user_id, 2, "WTB_DEAL", ref_type="wtb", ref_id=accepted.wtb_id)

        NotifyService.send_order(
            order.seller_id,
            "交易完成，货款已到账",
            f"买家已确认收货，货款 {cents_to_yuan(order.amount_cents)} 元已放款到账，记得互评哦",
            order.id,
        )
        NotifyService.send_order(
            order.buyer_id,
            "订单已完成",
            f"交易已完成，欢迎在 15 天内对本次交易进行互评",
            order.id,
        )

    @staticmethod
    def request_refund(user, order_id, reason):
        order = OrderService._get_order(order_id)
        if order.buyer_id != user.id:
            raise BizError(ErrorCode.ORDER_ACCESS_DENIED, "非本订单买家，无法操作")
        reason = (reason or "").strip()
        if not reason:
            raise BizError(ErrorCode.PARAM_INVALID, "请填写退款原因")
        if len(reason) > 300:
            raise BizError(ErrorCode.PARAM_INVALID, "退款原因不能超过 300 字")
        target = OrderService._transition(order, "buyer_request_refund")
        if order.shipped_at is not None:
            raise BizError(ErrorCode.INVALID_STATE_TRANSITION, "商品已发货，无法申请退款，可发起纠纷")
        order.status = target
        order.refund_reason = reason
        NotifyService.send_order(
            order.seller_id,
            "买家申请退款",
            f"买家申请退款：{reason}。请尽快处理（同意退款或拒绝）",
            order.id,
        )
        db.session.commit()
        return order

    @staticmethod
    def respond_refund(user, order_id, agree):
        order = OrderService._get_order(order_id)
        if order.seller_id != user.id:
            raise BizError(ErrorCode.ORDER_ACCESS_DENIED, "非本订单卖家，无法操作")
        if agree:
            target = OrderService._transition(order, "seller_agree_refund")
            WalletService.escrow_refund(order.buyer_id, order.amount_cents, order.order_no)
            order.status = target
            order.completed_at = utcnow()
            db.session.execute(
                text("UPDATE products SET status = 'on_sale' WHERE id = :pid AND status = 'reserved'"),
                {"pid": order.product_id},
            )
            NotifyService.send_order(
                order.buyer_id,
                "退款成功",
                f"卖家已同意退款，{cents_to_yuan(order.amount_cents)} 元已退回您的余额",
                order.id,
            )
            NotifyService.send_order(
                order.seller_id,
                "退款完成",
                f"您已同意退款，托管资金已退回买家余额",
                order.id,
            )
        else:
            target = OrderService._transition(order, "seller_reject_refund")
            order.status = target
            NotifyService.send_order(
                order.buyer_id,
                "卖家拒绝退款",
                "卖家拒绝了您的退款申请，如仍有异议可发起纠纷由平台仲裁",
                order.id,
            )
        db.session.commit()
        return order

    @staticmethod
    def open_dispute(user, order_id, statement):
        order = OrderService._get_order(order_id)
        if user.id not in (order.buyer_id, order.seller_id):
            raise BizError(ErrorCode.ORDER_ACCESS_DENIED, "非订单参与方，无法操作")
        statement = (statement or "").strip()
        if not statement:
            raise BizError(ErrorCode.PARAM_INVALID, "请填写纠纷陈述")
        if len(statement) > 500:
            raise BizError(ErrorCode.PARAM_INVALID, "陈述内容不能超过 500 字")
        target = OrderService._transition(order, "open_dispute")
        order.status = target
        order.dispute_frozen = 1
        if user.id == order.buyer_id:
            order.dispute_statement_buyer = statement
        else:
            order.dispute_statement_seller = statement
        NotifyService.send_order(
            order.buyer_id,
            "纠纷已受理",
            f"订单纠纷已提交，托管资金 {cents_to_yuan(order.amount_cents)} 元已冻结，等待平台仲裁",
            order.id,
        )
        NotifyService.send_order(
            order.seller_id,
            "纠纷已受理",
            f"订单纠纷已提交，托管资金 {cents_to_yuan(order.amount_cents)} 元已冻结，等待平台仲裁",
            order.id,
        )
        db.session.commit()
        return order

    @staticmethod
    def review(user, order_id, rating, comment):
        order = OrderService._get_order(order_id)
        if user.id not in (order.buyer_id, order.seller_id):
            raise BizError(ErrorCode.ORDER_ACCESS_DENIED, "非订单参与方，无法评价")
        if order.status != Order.STATUS_COMPLETED:
            raise BizError(ErrorCode.INVALID_STATE_TRANSITION, "订单完成后才能评价")
        if not order.completed_at or (utcnow() - order.completed_at).days > current_app.config["REVIEW_WINDOW_DAYS"]:
            raise BizError(ErrorCode.REVIEW_WINDOW_CLOSED, "已超出 15 天评价窗口")
        if rating not in OrderReview.RATINGS:
            raise BizError(ErrorCode.PARAM_INVALID, "评价等级取值非法")
        comment = (comment or "").strip()
        if len(comment) > 200:
            raise BizError(ErrorCode.PARAM_INVALID, "评语不能超过 200 字")

        exists = OrderReview.query.filter_by(order_id=order_id, reviewer_id=user.id).first()
        if exists:
            raise BizError(ErrorCode.DUPLICATE_REVIEW, "您已评价过该订单，评价不可修改")

        reviewee_id = order.seller_id if user.id == order.buyer_id else order.buyer_id
        review = OrderReview(
            order_id=order.id,
            reviewer_id=user.id,
            reviewee_id=reviewee_id,
            rating=rating,
            comment=comment or None,
        )
        db.session.add(review)
        if rating == "good":
            CreditService.apply(reviewee_id, 1, "GOOD_REVIEW", ref_type="order", ref_id=order.id)
        elif rating == "bad":
            CreditService.apply(reviewee_id, -2, "BAD_REVIEW", ref_type="order", ref_id=order.id)
        db.session.commit()
        return review

    @staticmethod
    def hide(user, order_id):
        order = OrderService._get_order(order_id)
        if user.id not in (order.buyer_id, order.seller_id):
            raise BizError(ErrorCode.ORDER_ACCESS_DENIED, "非订单参与方，无法操作")
        if order.status not in Order.DELETABLE_STATUSES:
            raise BizError(ErrorCode.INVALID_STATE_TRANSITION, "进行中的订单不能删除")
        if user.id == order.buyer_id:
            order.buyer_deleted = 1
        else:
            order.seller_deleted = 1
        db.session.commit()
        return order

    @staticmethod
    def list_orders(user, role, status, page, page_size):
        base = Order.query
        if role == "seller":
            base = base.filter(Order.seller_id == user.id, Order.seller_deleted == 0)
        else:
            base = base.filter(Order.buyer_id == user.id, Order.buyer_deleted == 0)
        if status:
            base = base.filter(Order.status == status)
        total = base.count()
        items = base.order_by(Order.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
        from backend.models.product import Product

        result = []
        for o in items:
            summary = o.to_summary(user.id)
            product = db.session.get(Product, o.product_id)
            summary["product"] = product.to_card() if product else None
            result.append(summary)
        return {"list": result, "total": total, "page": page, "page_size": page_size}

    @staticmethod
    def get_order_for(user, order_id):
        order = OrderService._get_order(order_id)
        if user.role == "admin":
            return order
        if user.id not in (order.buyer_id, order.seller_id):
            raise BizError(ErrorCode.ORDER_ACCESS_DENIED, "无权查看该订单")
        deleted = order.buyer_deleted if user.id == order.buyer_id else order.seller_deleted
        if deleted:
            raise BizError(ErrorCode.ORDER_NOT_FOUND, "订单不存在或已删除")
        return order