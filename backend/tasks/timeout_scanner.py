from datetime import timedelta

from flask import current_app
from sqlalchemy import text

from backend.extensions import db
from backend.models.order import Order
from backend.services.notify_service import NotifyService
from backend.services.order_service import OrderService
from backend.services.credit_service import CreditService
from backend.utils.helpers import utcnow


def payment_timeout_scan(app):
    with app.app_context():
        deadline = utcnow() - timedelta(hours=app.config["PAYMENT_TIMEOUT_HOURS"])
        orders = Order.query.filter(
            Order.status == Order.STATUS_PENDING_PAYMENT, Order.created_at < deadline
        ).all()
        for order in orders:
            try:
                rows = db.session.execute(
                    text("UPDATE orders SET status = 'cancelled' WHERE id = :oid AND status = 'pending_payment'"),
                    {"oid": order.id},
                ).rowcount
                if rows == 0:
                    db.session.rollback()
                    continue
                db.session.execute(
                    text("UPDATE products SET status = 'on_sale' WHERE id = :pid AND status = 'reserved'"),
                    {"pid": order.product_id},
                )
                CreditService.apply(order.buyer_id, -1, "PAYMENT_TIMEOUT", ref_type="order", ref_id=order.id)
                NotifyService.send_order(
                    order.buyer_id,
                    "订单已超时取消",
                    f"订单超过 {app.config['PAYMENT_TIMEOUT_HOURS']} 小时未付款已自动取消，信用分 -1",
                    order.id,
                )
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                app.logger.error("payment_timeout_scan order=%s error=%s", order.id, e)


def auto_confirm_scan(app):
    with app.app_context():
        now = utcnow()
        orders = Order.query.filter(
            Order.status == Order.STATUS_AWAITING_CONFIRM,
            Order.confirm_deadline < now,
            Order.dispute_frozen == 0,
        ).all()
        for order in orders:
            try:
                OrderService.confirm(None, order.id, True, auto=True)
            except Exception as e:
                db.session.rollback()
                app.logger.error("auto_confirm_scan order=%s error=%s", order.id, e)


def wtb_expire_scan(app):
    with app.app_context():
        now = utcnow()
        rows = db.session.execute(
            text("UPDATE want_to_buys SET status = 'closed' WHERE status = 'open' AND expires_at < :now"),
            {"now": now},
        ).rowcount
        if rows:
            db.session.commit()



_scheduler = None


def start_scheduler(app):
    global _scheduler
    if _scheduler is not None:
        return _scheduler
    from apscheduler.schedulers.background import BackgroundScheduler

    _scheduler = BackgroundScheduler(daemon=True)
    _scheduler.add_job(
        lambda: payment_timeout_scan(app), "interval", minutes=1, id="payment_timeout_scan", max_instances=1
    )
    _scheduler.add_job(
        lambda: auto_confirm_scan(app), "interval", minutes=1, id="auto_confirm_scan", max_instances=1
    )
    _scheduler.add_job(
        lambda: wtb_expire_scan(app), "interval", minutes=1, id="wtb_expire_scan", max_instances=1
    )
    _scheduler.start()
    app.logger.info("timeout scheduler started")
    return _scheduler