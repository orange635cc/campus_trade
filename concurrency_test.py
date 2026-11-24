"""并发与竞态验证脚本

覆盖 spec 5.2.3-3 / 5.4.3-2 / 5.5.3-3 / 5.7.3-2 四项并发约束：
  1. 两买家并发下单同一商品，仅一单成立
  2. 双端并发付款，仅一笔扣款
  3. 双端并发收藏，唯一记录
  4. 采纳响应与求购自动关闭竞态，最终状态唯一
  5. 双端并发确认收货（含手动确认与自动确认扫描竞态），仅一次放款

运行：uv run python concurrency_test.py

脚本在导入 backend 之前将 SQLITE_PATH / UPLOAD_DIR 指向临时目录，
不会读写项目根目录的 shiguang.db 与 uploads/。
"""

import os
import sys
import tempfile
import threading
import traceback
from datetime import timedelta
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="sg_concurrency_"))
os.environ.setdefault("SQLITE_PATH", str(_TMP / "concurrency.db"))
os.environ.setdefault("UPLOAD_DIR", str(_TMP / "uploads"))

from sqlalchemy import text  # noqa: E402


from backend import create_app  # noqa: E402
from backend.extensions import db  # noqa: E402
from backend.models.order import Order  # noqa: E402
from backend.models.product import Favorite, Product  # noqa: E402
from backend.models.user import BalanceTransaction, User  # noqa: E402
from backend.models.wtb import WantToBuy, WtbResponse  # noqa: E402
from backend.services.favorite_service import FavoriteService  # noqa: E402
from backend.services.order_service import OrderService  # noqa: E402
from backend.services.wtb_service import WtbService  # noqa: E402
from backend.tasks.timeout_scanner import (  # noqa: E402
    auto_confirm_scan,
    payment_timeout_scan,
    wtb_expire_scan,
)
from backend.utils.api_response import BizError  # noqa: E402
from backend.utils.helpers import utcnow  # noqa: E402

app = create_app()

PASS = 0
FAILED = []


def check(name, cond, extra=""):
    global PASS
    if cond:
        PASS += 1
        print(f"PASS {name}")
    else:
        FAILED.append(f"{name} {extra}".strip())
        print(f"FAIL {name} {extra}".rstrip())


def q(fn):
    with app.app_context():
        try:
            return fn()
        finally:
            db.session.remove()


_seq = {"n": 0}


def make_user(nickname="并发用户", balance=0, credit=80):
    _seq["n"] += 1
    n = _seq["n"]
    user = User(
        student_id=f"3{n:011d}",
        email=f"c{n}@campus.edu.cn",
        password_hash="x",
        nickname=f"{nickname}{n}",
        role="user",
        credit_score=credit,
        balance=balance,
    )
    db.session.add(user)
    db.session.commit()
    return user.id


def make_product(seller_id, price_cents=10000, status=Product.STATUS_ON_SALE):
    _seq["n"] += 1
    n = _seq["n"]
    product = Product(
        seller_id=seller_id,
        title=f"并发商品{n}",
        price_cents=price_cents,
        category="digital",
        condition="good",
        status=status,
    )
    db.session.add(product)
    db.session.commit()
    return product.id


def run_pair(fn_a, fn_b, timeout=30):
    """barrier 对齐后同时执行两个线程，返回 {name: (status, error)}。"""
    barrier = threading.Barrier(2)
    results = {}

    def wrap(name, fn):
        try:
            fn(barrier)
            results[name] = ("ok", None)
        except Exception as exc:  # noqa: BLE001
            results[name] = ("err", exc)

    threads = [
        threading.Thread(target=wrap, args=("a", fn_a), name="worker-a"),
        threading.Thread(target=wrap, args=("b", fn_b), name="worker-b"),
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout)
    if any(t.is_alive() for t in threads):
        raise RuntimeError("并发线程未在超时内结束")
    return results


def ok_count(results):
    return sum(1 for status, _ in results.values() if status == "ok")


def err_types(results):
    return [type(exc).__name__ for status, exc in results.values() if status == "err" and exc]


def seed_two_buyers_one_product():
    def _seed():
        seller = make_user("卖家")
        buyer_a = make_user("买家甲", balance=50000)
        buyer_b = make_user("买家乙", balance=50000)
        product = make_product(seller, price_cents=10000)
        return seller, buyer_a, buyer_b, product

    return q(_seed)


def scenario_concurrent_create():
    print("\n[1] 两买家并发下单同一商品")
    seller, buyer_a, buyer_b, product = seed_two_buyers_one_product()

    def buy_a(barrier):
        with app.app_context():
            try:
                barrier.wait(timeout=10)
                OrderService.create(db.session.get(User, buyer_a), product)
            finally:
                db.session.remove()

    def buy_b(barrier):
        with app.app_context():
            try:
                barrier.wait(timeout=10)
                OrderService.create(db.session.get(User, buyer_b), product)
            finally:
                db.session.remove()

    results = run_pair(buy_a, buy_b)

    def _snap():
        return (
            Order.query.filter_by(product_id=product).count(),
            db.session.get(Product, product).status,
        )

    order_count, product_status = q(_snap)
    check("并发下单仅一单成立", ok_count(results) == 1, f"成功数={ok_count(results)} 错误={err_types(results)}")
    check("并发下单失败方为业务异常", all(isinstance(e, BizError) for s, e in results.values() if s == "err"))
    check("并发下单订单数为 1", order_count == 1, f"实际={order_count}")
    check("并发下单商品置为 reserved", product_status == "reserved", f"实际={product_status}")


def seed_order_for_pay(balance=10000):
    def _seed():
        seller = make_user("卖家")
        buyer = make_user("买家", balance=balance)
        product = make_product(seller, price_cents=10000)
        order = OrderService.create(db.session.get(User, buyer), product)
        order_id, order_no = order.id, order.order_no
        db.session.remove()
        return buyer, order_id, order_no

    return q(_seed)


def scenario_concurrent_pay(balance, label):
    print(f"\n[2{label}] 双端并发付款（买家余额 {balance} 分）")
    buyer, order_id, order_no = seed_order_for_pay(balance=balance)

    def pay(barrier):
        with app.app_context():
            try:
                barrier.wait(timeout=10)
                OrderService.pay(db.session.get(User, buyer), order_id, True)
            finally:
                db.session.remove()

    results = run_pair(pay, pay)

    def _snap():
        return (
            db.session.get(User, buyer).balance,
            db.session.get(Order, order_id).status,
            BalanceTransaction.query.filter_by(type="escrow_out", order_no=order_no).count(),
        )

    left_balance, order_status, ledger_count = q(_snap)
    check(
        f"并发付款仅一笔成功{label}",
        ok_count(results) == 1,
        f"成功数={ok_count(results)} 错误={err_types(results)}",
    )
    check(f"并发付款只扣一次款{label}", left_balance == balance - 10000, f"余额={left_balance}")
    check(f"并发付款仅一条托管流水{label}", ledger_count == 1, f"流水={ledger_count}")
    check(f"并发付款订单状态为 escrowed{label}", order_status == "escrowed", f"实际={order_status}")


def scenario_concurrent_favorite():
    print("\n[3] 双端并发收藏同一商品")

    def _seed():
        user = make_user("收藏用户")
        seller = make_user("卖家")
        product = make_product(seller)
        return user, product

    user, product = q(_seed)

    def fav(barrier):
        with app.app_context():
            try:
                barrier.wait(timeout=10)
                FavoriteService.add(db.session.get(User, user), product)
            finally:
                db.session.remove()

    results = run_pair(fav, fav)
    count = q(lambda: Favorite.query.filter_by(user_id=user, product_id=product).count())

    check("并发收藏至少一次成功", ok_count(results) >= 1, f"成功数={ok_count(results)} 错误={err_types(results)}")
    errors = [e for s, e in results.values() if s == "err" and e]
    check("并发收藏无未处理异常", not errors, f"错误={err_types(results)}")
    check("并发收藏仅一条记录", count == 1, f"实际={count}")


def scenario_accept_vs_expire():
    print("\n[4] 采纳响应与求购自动关闭竞态")

    def _seed():
        publisher = make_user("求购者")
        responder = make_user("响应者")
        wtb = WantToBuy(
            user_id=publisher,
            title="并发求购",
            description="竞态验证",
            category="digital",
            status=WantToBuy.STATUS_OPEN,
            expires_at=utcnow() - timedelta(hours=1),
        )
        db.session.add(wtb)
        db.session.commit()
        resp = WtbResponse(wtb_id=wtb.id, user_id=responder, content="我可以出")
        db.session.add(resp)
        db.session.commit()
        return publisher, wtb.id, resp.id

    publisher, wtb_id, resp_id = q(_seed)

    def accept(barrier):
        with app.app_context():
            try:
                barrier.wait(timeout=10)
                WtbService.accept_response(db.session.get(User, publisher), resp_id, True)
            finally:
                db.session.remove()

    def expire(barrier):
        barrier.wait(timeout=10)
        wtb_expire_scan(app)

    results = run_pair(accept, expire)

    def _snap():
        wtb = db.session.get(WantToBuy, wtb_id)
        resp = db.session.get(WtbResponse, resp_id)
        return wtb.status, wtb.accepted_response_id, resp.is_accepted

    status, accepted_id, is_accepted = q(_snap)
    check("采纳/自动关闭后状态唯一", status in ("satisfied", "closed"), f"实际={status}")
    if status == "satisfied":
        check("采纳胜出时记录采纳响应", accepted_id == resp_id and is_accepted == 1, f"{accepted_id}/{is_accepted}")
    else:
        check("关闭胜出时未误标采纳", accepted_id is None and is_accepted == 0, f"{accepted_id}/{is_accepted}")
    check(
        "采纳/关闭双方均为成功或业务拒绝",
        all(isinstance(e, BizError) for s, e in results.values() if s == "err"),
        f"错误={err_types(results)}",
    )


def seed_awaiting_confirm_order(deadline_passed=False):
    def _seed():
        seller = make_user("卖家")
        buyer = make_user("买家", balance=10000)
        product = make_product(seller, price_cents=10000)
        order = OrderService.create(db.session.get(User, buyer), product)
        OrderService.pay(db.session.get(User, buyer), order.id, True)
        OrderService.ship(db.session.get(User, seller), order.id)
        if deadline_passed:
            db.session.execute(
                text("UPDATE orders SET confirm_deadline = :d WHERE id = :oid"),
                {"d": utcnow() - timedelta(days=1), "oid": order.id},
            )
            db.session.commit()
        return buyer, seller, order.id, order.order_no

    return q(_seed)


def scenario_concurrent_confirm(use_auto_scan, label):
    print(f"\n[5{label}] 双端并发确认收货（{'手动确认 vs 自动扫描' if use_auto_scan else '双端手动确认'}）")
    buyer, seller, order_id, order_no = seed_awaiting_confirm_order(deadline_passed=use_auto_scan)

    def manual(barrier):
        with app.app_context():
            try:
                barrier.wait(timeout=10)
                OrderService.confirm(db.session.get(User, buyer), order_id, True)
            finally:
                db.session.remove()

    def auto(barrier):
        barrier.wait(timeout=10)
        auto_confirm_scan(app)

    results = run_pair(manual, auto if use_auto_scan else manual)

    def _snap():
        return (
            db.session.get(User, seller).balance,
            db.session.get(Order, order_id).status,
            BalanceTransaction.query.filter_by(type="release_in", order_no=order_no).count(),
        )

    seller_balance, order_status, ledger_count = q(_snap)
    check(f"并发确认仅一次成功{label}", ok_count(results) == 1, f"成功数={ok_count(results)} 错误={err_types(results)}")
    check(f"并发确认仅放款一次{label}", seller_balance == 10000, f"卖家余额={seller_balance}")
    check(f"并发确认仅一条放款流水{label}", ledger_count == 1, f"流水={ledger_count}")
    check(f"并发确认订单状态为 completed{label}", order_status == "completed", f"实际={order_status}")


def scenario_pay_vs_timeout():
    print("\n[6] 付款与超时取消竞态")
    buyer, order_id, order_no = seed_order_for_pay(balance=10000)

    original_hours = app.config["PAYMENT_TIMEOUT_HOURS"]
    app.config["PAYMENT_TIMEOUT_HOURS"] = 0

    def pay(barrier):
        with app.app_context():
            try:
                barrier.wait(timeout=10)
                OrderService.pay(db.session.get(User, buyer), order_id, True)
            finally:
                db.session.remove()

    def scan(barrier):
        barrier.wait(timeout=10)
        payment_timeout_scan(app)

    try:
        results = run_pair(pay, scan)
    finally:
        app.config["PAYMENT_TIMEOUT_HOURS"] = original_hours

    def _snap():
        order = db.session.get(Order, order_id)
        return (
            order.status,
            db.session.get(User, buyer).balance,
            BalanceTransaction.query.filter_by(type="escrow_out", order_no=order_no).count(),
            db.session.get(User, buyer).credit_score,
            db.session.get(Product, order.product_id).status,
        )

    status, balance, ledger_count, credit, product_status = q(_snap)
    if status == "escrowed":
        check("竞态付款胜出时全额托管", balance == 0 and ledger_count == 1, f"余额={balance} 流水={ledger_count}")
        check("竞态付款胜出时商品保持 reserved", product_status == "reserved", f"实际={product_status}")
        check("竞态付款胜出时不扣信用", credit == 80, f"信用={credit}")
    elif status == "cancelled":
        check("竞态取消胜出时未扣款", balance == 10000 and ledger_count == 0, f"余额={balance} 流水={ledger_count}")
        check("竞态取消胜出时商品回到 on_sale", product_status == "on_sale", f"实际={product_status}")
        check("竞态取消胜出时信用 -1", credit == 79, f"信用={credit}")
    else:
        check("竞态最终状态唯一", False, f"实际={status}")
    check("竞态无资金悬挂", not (status == "cancelled" and ledger_count > 0), f"{status}/{ledger_count}")

    buyer2, order_id2, order_no2 = seed_order_for_pay(balance=10000)
    q(lambda: OrderService.pay(db.session.get(User, buyer2), order_id2, True))
    app.config["PAYMENT_TIMEOUT_HOURS"] = 0
    try:
        payment_timeout_scan(app)
    finally:
        app.config["PAYMENT_TIMEOUT_HOURS"] = original_hours

    def _snap2():
        order = db.session.get(Order, order_id2)
        return (
            order.status,
            db.session.get(User, buyer2).balance,
            BalanceTransaction.query.filter_by(type="escrow_out", order_no=order_no2).count(),
        )

    status2, balance2, ledger2 = q(_snap2)
    check(
        "已付款订单不被超时扫描取消",
        status2 == "escrowed" and balance2 == 0 and ledger2 == 1,
        f"{status2}/{balance2}/{ledger2}",
    )


def main():
    print(f"临时数据库: {os.environ['SQLITE_PATH']}")
    scenario_concurrent_create()
    scenario_concurrent_pay(balance=10000, label="")
    scenario_concurrent_pay(balance=30000, label="(余额充足)")
    scenario_concurrent_favorite()
    scenario_accept_vs_expire()
    scenario_concurrent_confirm(use_auto_scan=False, label="")
    scenario_concurrent_confirm(use_auto_scan=True, label="(手动 vs 自动)")
    scenario_pay_vs_timeout()

    print(f"\n== 汇总: {PASS} 项通过, {len(FAILED)} 项失败 ==")
    for item in FAILED:
        print(f"  - {item}")
    return 1 if FAILED else 0


if __name__ == "__main__":
    try:
        code = main()
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        code = 2
    sys.exit(code)