import json

from sqlalchemy import text

from backend.extensions import db
from backend.models.audit import AuditLog
from backend.models.chat import Conversation, Message
from backend.models.order import Order
from backend.models.product import Product
from backend.models.report import Report
from backend.models.user import BalanceTransaction, User
from backend.services.audit_service import AuditService
from backend.services.credit_service import CreditService
from backend.services.notify_service import NotifyService
from backend.services.wallet_service import WalletService
from backend.utils.api_response import BizError, ErrorCode
from backend.utils.helpers import cents_to_yuan, utcnow


class AdminService:
    @staticmethod
    def stats():
        today_start = utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        total_users = User.query.count()
        today_new = User.query.filter(User.created_at >= today_start).count()
        on_sale = Product.query.filter_by(status=Product.STATUS_ON_SALE).count()
        active_orders = Order.query.filter(
            Order.status.in_(["pending_payment", "escrowed", "shipped", "awaiting_confirm", "refunding", "disputed"])
        ).count()
        escrow_total = (
            db.session.query(db.func.coalesce(db.func.sum(Order.amount_cents), 0))
            .filter(Order.status.in_(["escrowed", "refunding", "disputed"]))
            .scalar()
        )
        pending_reports = Report.query.filter_by(status=Report.STATUS_PENDING).count()
        pending_disputes = Order.query.filter_by(status=Order.STATUS_DISPUTED).count()
        return {
            "total_users": total_users,
            "today_new_users": today_new,
            "on_sale_products": on_sale,
            "active_orders": active_orders,
            "escrow_total": cents_to_yuan(escrow_total),
            "pending_reports": pending_reports,
            "pending_disputes": pending_disputes,
        }

    @staticmethod
    def list_users(args):
        page = max(1, int(args.get("page", 1) or 1))
        page_size = min(50, max(1, int(args.get("page_size", 10) or 10)))
        query = User.query
        kw = (args.get("keyword") or "").strip()
        if kw:
            query = query.filter(db.or_(User.student_id.contains(kw), User.nickname.contains(kw)))
        status = args.get("status")
        if status in ("active", "banned"):
            query = query.filter(User.status == status)
        total = query.count()
        items = query.order_by(User.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
        return {
            "list": [
                {
                    "id": u.id,
                    "student_id": u.student_id,
                    "email": u.email,
                    "nickname": u.nickname,
                    "avatar": u.avatar,
                    "role": u.role,
                    "status": u.status,
                    "ban_reason": u.ban_reason,
                    "credit_score": u.credit_score,
                    "balance": cents_to_yuan(u.balance),
                    "created_at": u.created_at.isoformat() + "Z" if u.created_at else None,
                }
                for u in items
            ],
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    @staticmethod
    def ban(admin, user_id, reason, confirm):
        if not confirm:
            raise BizError(ErrorCode.PARAM_INVALID, "请先确认封禁操作")
        target = db.session.get(User, user_id)
        if target is None:
            raise BizError(ErrorCode.PARAM_INVALID, "用户不存在")
        if target.role == "admin" or target.id == admin.id:
            raise BizError(ErrorCode.ADMIN_OPERATION_INVALID, "禁止对管理员执行该操作")
        reason = (reason or "").strip()
        if not reason:
            raise BizError(ErrorCode.PARAM_INVALID, "封禁原因必填")
        before = {"status": target.status}
        target.status = "banned"
        target.ban_reason = reason
        NotifyService.send_admin(target.id, "账号已被封禁", f"您的账号已被封禁，原因：{reason}。如有疑问请联系管理员")
        AuditService.log(admin.id, "USER_BAN", "user", target.id, before, {"status": "banned", "reason": reason})
        db.session.commit()
        return target

    @staticmethod
    def unban(admin, user_id):
        target = db.session.get(User, user_id)
        if target is None:
            raise BizError(ErrorCode.PARAM_INVALID, "用户不存在")
        before = {"status": target.status}
        target.status = "active"
        target.ban_reason = None
        NotifyService.send_admin(target.id, "账号已解封", "您的账号已解除封禁，欢迎回归")
        AuditService.log(admin.id, "USER_UNBAN", "user", target.id, before, {"status": "active"})
        db.session.commit()
        return target

    @staticmethod
    def reset_password(admin, user_id):
        import secrets

        target = db.session.get(User, user_id)
        if target is None:
            raise BizError(ErrorCode.PARAM_INVALID, "用户不存在")
        new_password = "sg@" + secrets.token_hex(4)
        target.set_password(new_password)
        target.failed_attempts = 0
        target.locked_until = None
        NotifyService.send_admin(target.id, "密码已重置", "管理员已为您重置密码，请登录后尽快修改")
        AuditService.log(admin.id, "USER_RESET_PASSWORD", "user", target.id, None, {"reset": True})
        db.session.commit()
        return new_password

    @staticmethod
    def credit_adjust(admin, user_id, delta, reason, confirm):
        if not confirm:
            raise BizError(ErrorCode.PARAM_INVALID, "请先确认调分操作")
        target = db.session.get(User, user_id)
        if target is None:
            raise BizError(ErrorCode.PARAM_INVALID, "用户不存在")
        try:
            delta = int(delta)
        except (TypeError, ValueError):
            raise BizError(ErrorCode.PARAM_INVALID, "分值须为整数")
        if delta == 0:
            raise BizError(ErrorCode.PARAM_INVALID, "分值不能为 0")
        if not (-100 <= delta <= 100):
            raise BizError(ErrorCode.PARAM_INVALID, "单次调整范围 -100~100")
        reason = (reason or "").strip()
        if not reason:
            raise BizError(ErrorCode.PARAM_INVALID, "调分事由必填")
        before = {"credit_score": target.credit_score}
        CreditService.apply(user_id, delta, "MANUAL_ADJUST", ref_type="admin", ref_id=admin.id)
        NotifyService.send_credit(
            user_id, "信用分调整", f"管理员调整了您的信用分（{'+' if delta > 0 else ''}{delta}），事由：{reason}"
        )
        AuditService.log(admin.id, "USER_CREDIT_ADJUST", "user", target.id, before, {"delta": delta, "reason": reason})
        db.session.commit()
        return target

    @staticmethod
    def list_products(args):
        page = max(1, int(args.get("page", 1) or 1))
        page_size = min(50, max(1, int(args.get("page_size", 10) or 10)))
        query = Product.query
        status = args.get("status")
        if status:
            query = query.filter(Product.status == status)
        kw = (args.get("keyword") or "").strip()
        if kw:
            query = query.filter(Product.title.contains(kw))
        total = query.count()
        items = query.order_by(Product.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
        return {
            "list": [
                {
                    **p.to_card(),
                    "raw_status": p.status,
                    "description": p.description,
                }
                for p in items
            ],
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    @staticmethod
    def takedown(admin, product_id, reason, confirm):
        if not confirm:
            raise BizError(ErrorCode.PARAM_INVALID, "请先确认下架操作")
        product = db.session.get(Product, product_id)
        if product is None:
            raise BizError(ErrorCode.PRODUCT_NOT_FOUND, "商品不存在")
        if product.status in (Product.STATUS_OFF_SHELF, Product.STATUS_SOLD):
            raise BizError(ErrorCode.INVALID_STATE_TRANSITION, "商品已下架或已售出")
        reason = (reason or "").strip()
        if not reason:
            raise BizError(ErrorCode.PARAM_INVALID, "下架原因必填")
        before = {"status": product.status}
        product.status = Product.STATUS_OFF_SHELF
        NotifyService.send_admin(
            product.seller_id,
            "商品被强制下架",
            f"您的商品「{product.title}」被管理员下架，原因：{reason}",
        )
        AuditService.log(admin.id, "PRODUCT_TAKEDOWN", "product", product.id, before, {"status": "off_shelf", "reason": reason})
        db.session.commit()
        return product

    @staticmethod
    def list_reports(args):
        page = max(1, int(args.get("page", 1) or 1))
        page_size = min(50, max(1, int(args.get("page_size", 10) or 10)))
        query = Report.query
        status = args.get("status")
        if status in ("pending", "confirmed", "rejected"):
            query = query.filter(Report.status == status)
        total = query.count()
        items = query.order_by(Report.created_at.asc()).offset((page - 1) * page_size).limit(page_size).all()
        reporter_ids = {r.reporter_id for r in items}
        reporters = {u.id: u.nickname for u in User.query.filter(User.id.in_(reporter_ids)).all()} if reporter_ids else {}
        return {
            "list": [{**r.to_dict(), "reporter_nickname": reporters.get(r.reporter_id, "?")} for r in items],
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    @staticmethod
    def resolve_report(admin, report_id, result, resolution, takedown_product, confirm):
        if not confirm:
            raise BizError(ErrorCode.PARAM_INVALID, "请先确认处理操作")
        report = db.session.get(Report, report_id)
        if report is None:
            raise BizError(ErrorCode.PARAM_INVALID, "举报不存在")
        if report.status != Report.STATUS_PENDING:
            raise BizError(ErrorCode.ALREADY_RESOLVED, "该举报已处理，不可修改")
        if result not in (Report.STATUS_CONFIRMED, Report.STATUS_REJECTED):
            raise BizError(ErrorCode.PARAM_INVALID, "处理结论取值非法")
        resolution = (resolution or "").strip()
        if not resolution:
            raise BizError(ErrorCode.PARAM_INVALID, "处理说明必填")
        before = {"status": report.status}
        report.status = result
        report.resolution = resolution
        report.resolved_by = admin.id
        report.resolved_at = utcnow()

        if result == Report.STATUS_CONFIRMED and takedown_product and report.target_type == "product":
            product = db.session.get(Product, report.target_id)
            if product and product.status in (Product.STATUS_ON_SALE, Product.STATUS_RESERVED):
                product.status = Product.STATUS_OFF_SHELF
                NotifyService.send_admin(
                    product.seller_id, "商品被下架", f"您的商品「{product.title}」因举报核实被下架"
                )

        result_label = "属实" if result == Report.STATUS_CONFIRMED else "不属实"
        NotifyService.send_admin(report.reporter_id, "举报处理结果", f"您的举报已处理：经核实{result_label}。{resolution}")
        AuditService.log(
            admin.id, "REPORT_RESOLVE", "report", report.id, before, {"status": result, "resolution": resolution}
        )
        db.session.commit()
        return report

    @staticmethod
    def list_disputes():
        orders = Order.query.filter_by(status=Order.STATUS_DISPUTED).order_by(Order.created_at.asc()).all()
        result = []
        for o in orders:
            buyer = db.session.get(User, o.buyer_id)
            seller = db.session.get(User, o.seller_id)
            product = db.session.get(Product, o.product_id)
            chat_summary = []
            if product is not None:
                convo = Conversation.query.filter_by(source_product_id=o.product_id).first()
                if convo:
                    msgs = (
                        Message.query.filter_by(conversation_id=convo.id)
                        .order_by(Message.id.desc())
                        .limit(10)
                        .all()
                    )
                    chat_summary = [m.to_dict() for m in reversed(msgs)]
            result.append(
                {
                    "order": o.to_summary(o.buyer_id),
                    "order_detail": {
                        "amount": cents_to_yuan(o.amount_cents),
                        "product_title": product.title if product else None,
                        "product_id": o.product_id,
                    },
                    "buyer": {"id": buyer.id, "nickname": buyer.nickname, "credit_score": buyer.credit_score} if buyer else None,
                    "seller": {"id": seller.id, "nickname": seller.nickname, "credit_score": seller.credit_score} if seller else None,
                    "statement_buyer": o.dispute_statement_buyer,
                    "statement_seller": o.dispute_statement_seller,
                    "refund_reason": o.refund_reason,
                    "chat_summary": chat_summary,
                    "created_at": o.created_at.isoformat() + "Z" if o.created_at else None,
                }
            )
        return result

    @staticmethod
    def arbitrate(admin, order_id, result, responsibility, reason, confirm):
        if not confirm:
            raise BizError(ErrorCode.PARAM_INVALID, "请先确认仲裁操作")
        order = db.session.get(Order, order_id)
        if order is None:
            raise BizError(ErrorCode.ORDER_NOT_FOUND, "订单不存在")
        if order.status != Order.STATUS_DISPUTED:
            raise BizError(ErrorCode.INVALID_STATE_TRANSITION, "订单非纠纷中，无法仲裁")
        if result not in ("release", "refund"):
            raise BizError(ErrorCode.PARAM_INVALID, "仲裁结论取值非法")
        if responsibility not in ("buyer", "seller"):
            raise BizError(ErrorCode.PARAM_INVALID, "责任方取值非法")
        reason = (reason or "").strip()
        if not reason:
            raise BizError(ErrorCode.PARAM_INVALID, "仲裁理由必填")

        buyer = db.session.get(User, order.buyer_id)
        seller = db.session.get(User, order.seller_id)
        buyer_balance = buyer.balance
        seller_balance = seller.balance
        escrowed = -sum(
            tx.amount_cents
            for tx in BalanceTransaction.query.filter_by(
                order_no=order.order_no, type="escrow_out"
            ).all()
        )

        if escrowed != order.amount_cents:
            AuditService.log(
                admin.id, "ARBITRATION_ABNORMAL", "order", order.id,
                {"escrowed": escrowed, "amount": order.amount_cents},
                {"alert": "托管金额与订单金额不一致，仲裁中止"},
            )
            db.session.commit()
            raise BizError(ErrorCode.ARBITRATION_ABNORMAL, "托管金额与订单金额不一致，仲裁已中止并生成告警工单")

        before = {"status": order.status, "buyer_balance": buyer_balance, "seller_balance": seller_balance}
        responsible_id = order.buyer_id if responsibility == "buyer" else order.seller_id
        amount_str = cents_to_yuan(order.amount_cents)

        if result == "release":
            WalletService.release_in(order.seller_id, order.amount_cents, order.order_no, source="admin", remark="纠纷仲裁放款")
            order.status = Order.STATUS_COMPLETED
            order.completed_at = utcnow()
            order.dispute_frozen = 0
            db.session.execute(
                text("UPDATE products SET status = 'sold' WHERE id = :pid"),
                {"pid": order.product_id},
            )
            NotifyService.send_arbitration(
                order.seller_id, "仲裁结果：放款", f"纠纷仲裁结束，货款 {amount_str} 元已放款给您。理由：{reason}", order.id
            )
            NotifyService.send_arbitration(
                order.buyer_id, "仲裁结果：放款", f"纠纷仲裁结束，货款已放款给卖家。理由：{reason}", order.id
            )
        else:
            WalletService.escrow_refund(order.buyer_id, order.amount_cents, order.order_no, tx_type="arbitration_refund", remark="纠纷仲裁退款")
            order.status = Order.STATUS_REFUNDED
            order.completed_at = utcnow()
            order.dispute_frozen = 0
            db.session.execute(
                text("UPDATE products SET status = 'on_sale' WHERE id = :pid AND status = 'reserved'"),
                {"pid": order.product_id},
            )
            NotifyService.send_arbitration(
                order.buyer_id, "仲裁结果：退款", f"纠纷仲裁结束，货款 {amount_str} 元已退回您的余额。理由：{reason}", order.id
            )
            NotifyService.send_arbitration(
                order.seller_id, "仲裁结果：退款", f"纠纷仲裁结束，货款已退回买家。理由：{reason}", order.id
            )

        CreditService.apply(responsible_id, -5, "DISPUTE_RESPONSIBLE", ref_type="order", ref_id=order.id)
        resp_user = db.session.get(User, responsible_id)
        after = {
            "status": order.status,
            "result": result,
            "responsibility": responsibility,
            "responsible_credit": resp_user.credit_score,
        }
        AuditService.log(admin.id, "ORDER_ARBITRATE", "order", order.id, before, after)
        db.session.commit()
        return order

    @staticmethod
    def list_audit_logs(args):
        page = max(1, int(args.get("page", 1) or 1))
        page_size = min(50, max(1, int(args.get("page_size", 10) or 10)))
        query = AuditLog.query
        action = (args.get("action") or "").strip()
        if action:
            query = query.filter(AuditLog.action.contains(action))
        target_type = (args.get("target_type") or "").strip()
        if target_type:
            query = query.filter(AuditLog.target_type == target_type)
        operator_id = args.get("operator_id")
        if operator_id:
            try:
                query = query.filter(AuditLog.operator_id == int(operator_id))
            except (TypeError, ValueError):
                pass
        total = query.count()
        items = query.order_by(AuditLog.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
        operator_ids = {i.operator_id for i in items}
        operators = {u.id: u.nickname for u in User.query.filter(User.id.in_(operator_ids)).all()} if operator_ids else {}
        return {
            "list": [{**i.to_dict(), "operator_nickname": operators.get(i.operator_id, "?")} for i in items],
            "total": total,
            "page": page,
            "page_size": page_size,
        }