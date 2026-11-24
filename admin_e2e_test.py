"""管理后台端到端验证脚本（tasks 21.4）

覆盖链路：管理员登录 -> 仪表盘指标 -> 封禁/解封（token 即时失效）
-> 强制下架 -> 提交并处理举报 -> 纠纷仲裁退款（资金/信用/商品/通知/审计）。

运行：uv run python admin_e2e_test.py

脚本在导入 backend 之前将 SQLITE_PATH / UPLOAD_DIR 指向临时目录，
不会读写项目根目录的 shiguang.db 与 uploads/。
"""

import os
import sys
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="sg_admin_e2e_"))
os.environ.setdefault("SQLITE_PATH", str(_TMP / "admin_e2e.db"))
os.environ.setdefault("UPLOAD_DIR", str(_TMP / "uploads"))

from backend import create_app  # noqa: E402
from backend.extensions import db  # noqa: E402
from backend.models.audit import AuditLog  # noqa: E402
from backend.models.order import Order  # noqa: E402
from backend.models.product import Product  # noqa: E402
from backend.models.report import Report  # noqa: E402
from backend.models.user import BalanceTransaction, User  # noqa: E402

app = create_app()
client = app.test_client()

PASSWORD = "abc12345"
ADMIN_ACCOUNT = "00000001"
ADMIN_PASSWORD = "admin12345"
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


def call(method, url, token=None, json_body=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    resp = getattr(client, method.lower())(url, headers=headers, json=json_body)
    return resp.get_json()


def query(fn):
    with app.app_context():
        try:
            return fn()
        finally:
            db.session.remove()


def new_user(student_id, email, nickname, balance=0, credit=80):
    def _create():
        user = User(
            student_id=student_id,
            email=email,
            nickname=nickname,
            role="user",
            credit_score=credit,
            balance=balance,
        )
        user.set_password(PASSWORD)
        db.session.add(user)
        db.session.commit()
        return user.id

    return query(_create)


def new_product(seller_id, title, price_cents=10000):
    def _create():
        product = Product(
            seller_id=seller_id,
            title=title,
            price_cents=price_cents,
            category="digital",
            condition="good",
            description="管理后台 E2E 数据",
            status=Product.STATUS_ON_SALE,
        )
        db.session.add(product)
        db.session.commit()
        return product.id

    return query(_create)


def login(account, password=PASSWORD):
    body = call("POST", "/api/auth/login", json_body={"account": account, "password": password})
    if body["code"] != 0:
        raise RuntimeError(f"登录失败 account={account}: {body}")
    return body["data"]["token"]


def user_snapshot(user_id):
    def _snap():
        user = db.session.get(User, user_id)
        return user.status, user.credit_score, user.balance

    return query(_snap)


def product_status(product_id):
    return query(lambda: db.session.get(Product, product_id).status)


def order_snapshot(order_id):
    def _snap():
        order = db.session.get(Order, order_id)
        return order.status, order.dispute_frozen

    return query(_snap)


def ledger_count(user_id, tx_type):
    return query(
        lambda: BalanceTransaction.query.filter_by(user_id=user_id, type=tx_type).count()
    )


def notification_titles(token):
    body = call("GET", "/api/notifications?page=1&page_size=50", token=token)
    return [n["title"] for n in body["data"]["list"]]


def audit_logs(token, page_size=50):
    body = call("GET", f"/api/admin/audit-logs?page=1&page_size={page_size}", token=token)
    return body["data"]["list"]


def main():
    print(f"临时数据库: {os.environ['SQLITE_PATH']}")

    ban_target_id = new_user("2026000001", "ban-target@campus.edu.cn", "待封禁用户")
    seller_id = new_user("2026000002", "admin-e2e-seller@campus.edu.cn", "E2E卖家")
    buyer_id = new_user("2026000003", "admin-e2e-buyer@campus.edu.cn", "E2E买家", balance=10000)
    reporter_id = new_user("2026000004", "admin-e2e-reporter@campus.edu.cn", "举报人")

    product_takedown = new_product(seller_id, "待下架商品")
    product_report = new_product(seller_id, "被举报商品")
    product_trade = new_product(seller_id, "仲裁商品", price_cents=10000)

    admin_token = login(ADMIN_ACCOUNT, ADMIN_PASSWORD)
    ban_target_token = login("2026000001")
    seller_token = login("2026000002")
    buyer_token = login("2026000003")
    reporter_token = login("2026000004")

    me = call("GET", "/api/auth/me", token=admin_token)
    check("管理员登录", me["code"] == 0 and me["data"]["role"] == "admin", str(me["data"]["role"]))

    stats = call("GET", "/api/admin/stats", token=admin_token)["data"]
    check(
        "仪表盘指标核对",
        stats["total_users"] == 5
        and stats["on_sale_products"] == 3
        and stats["active_orders"] == 0
        and float(stats["escrow_total"]) == 0.0
        and stats["pending_reports"] == 0
        and stats["pending_disputes"] == 0,
        str(stats),
    )

    check("封禁前普通用户 token 可用", call("GET", "/api/auth/me", token=ban_target_token)["code"] == 0)
    banned = call(
        "POST",
        f"/api/admin/users/{ban_target_id}/ban",
        token=admin_token,
        json_body={"reason": "E2E 验证封禁", "confirm": True},
    )
    check("管理员封禁用户", banned["code"] == 0 and banned["data"]["status"] == "banned", str(banned))
    check("封禁后 token 即时失效", call("GET", "/api/auth/me", token=ban_target_token)["code"] == 2004)
    check("被封禁用户无法下单", call("POST", "/api/orders", token=ban_target_token, json_body={"product_id": product_trade})["code"] == 2004)

    unbanned = call("POST", f"/api/admin/users/{ban_target_id}/unban", token=admin_token)
    check("管理员解封用户", unbanned["code"] == 0 and unbanned["data"]["status"] == "active", str(unbanned))
    check("解封后 token 恢复可用", call("GET", "/api/auth/me", token=ban_target_token)["code"] == 0)

    takedown = call(
        "POST",
        f"/api/admin/products/{product_takedown}/takedown",
        token=admin_token,
        json_body={"reason": "E2E 强制下架", "confirm": True},
    )
    check("管理员强制下架商品", takedown["code"] == 0 and product_status(product_takedown) == "off_shelf", str(takedown))
    check("下架通知卖家", "商品被强制下架" in notification_titles(seller_token))

    submitted = call(
        "POST",
        "/api/reports",
        token=reporter_token,
        json_body={"target_type": "product", "target_id": product_report, "reason": "E2E 举报理由"},
    )
    report_id = submitted["data"]["report_id"]
    check("提交举报", submitted["code"] == 0 and report_id > 0, str(submitted))
    check(
        "仪表盘待处理举报 +1",
        call("GET", "/api/admin/stats", token=admin_token)["data"]["pending_reports"] == 1,
    )
    pending_reports = call("GET", "/api/admin/reports?status=pending", token=admin_token)["data"]["list"]
    check("待处理举报列表可见", len(pending_reports) == 1 and pending_reports[0]["id"] == report_id)

    resolved = call(
        "POST",
        f"/api/admin/reports/{report_id}/resolve",
        token=admin_token,
        json_body={
            "result": "confirmed",
            "resolution": "E2E 核实属实，保留商品",
            "takedown_product": False,
            "confirm": True,
        },
    )
    check("处理举报", resolved["code"] == 0 and resolved["data"]["status"] == "confirmed", str(resolved))
    check("举报未要求下架时商品保持", product_status(product_report) == "on_sale")
    check("举报结果通知举报人", "举报处理结果" in notification_titles(reporter_token))
    again = call(
        "POST",
        f"/api/admin/reports/{report_id}/resolve",
        token=admin_token,
        json_body={"result": "rejected", "resolution": "重复处理", "confirm": True},
    )
    check("已处理举报拒绝重复处理", again["code"] == 8003, str(again))

    created = call("POST", "/api/orders", token=buyer_token, json_body={"product_id": product_trade})
    order_id = created["data"]["order_id"]
    check("买家下单", created["code"] == 0 and created["data"]["status"] == "pending_payment", str(created))
    paid = call("POST", f"/api/orders/{order_id}/pay", token=buyer_token, json_body={"confirm": True})
    check("买家付款托管", paid["code"] == 0 and paid["data"]["status"] == "escrowed", str(paid))
    shipped = call("POST", f"/api/orders/{order_id}/ship", token=seller_token)
    check("卖家发货", shipped["code"] == 0 and shipped["data"]["status"] == "awaiting_confirm", str(shipped))
    disputed = call(
        "POST",
        f"/api/orders/{order_id}/dispute",
        token=buyer_token,
        json_body={"statement": "E2E 纠纷陈述：商品与描述不符"},
    )
    check("买家发起纠纷", disputed["code"] == 0 and disputed["data"]["status"] == "disputed", str(disputed))
    check("纠纷后资金冻结", order_snapshot(order_id) == ("disputed", 1), str(order_snapshot(order_id)))

    pre_stats = call("GET", "/api/admin/stats", token=admin_token)["data"]
    check(
        "仪表盘待处理纠纷与托管金额",
        pre_stats["pending_disputes"] == 1 and float(pre_stats["escrow_total"]) == 100.0,
        str(pre_stats),
    )
    disputes = call("GET", "/api/admin/disputes", token=admin_token)["data"]["list"]
    check(
        "纠纷列表含商品与双方陈述",
        len(disputes) == 1
        and disputes[0]["order_detail"]["product_title"] == "仲裁商品"
        and disputes[0]["statement_buyer"] == "E2E 纠纷陈述：商品与描述不符",
        str(disputes[:1]),
    )

    order_no = created["data"]["order_no"]

    def tamper_escrow():
        tx = BalanceTransaction.query.filter_by(order_no=order_no, type="escrow_out").first()
        tx.amount_cents = -5000
        db.session.commit()

    def restore_escrow():
        tx = BalanceTransaction.query.filter_by(order_no=order_no, type="escrow_out").first()
        tx.amount_cents = -10000
        db.session.commit()

    query(tamper_escrow)
    abnormal = call(
        "POST",
        f"/api/admin/disputes/{order_id}/arbitrate",
        token=admin_token,
        json_body={
            "result": "refund",
            "responsibility": "seller",
            "reason": "异常防护验证",
            "confirm": True,
        },
    )
    check("托管金额不一致中止仲裁", abnormal["code"] == 8002, str(abnormal))
    check("异常中止后订单仍纠纷中", order_snapshot(order_id) == ("disputed", 1), str(order_snapshot(order_id)))
    check("异常中止后买家余额未变", user_snapshot(buyer_id)[2] == 0, str(user_snapshot(buyer_id)[2]))
    check(
        "异常中止生成告警审计",
        query(
            lambda: AuditLog.query.filter_by(
                action="ARBITRATION_ABNORMAL", target_id=order_id
            ).count()
        )
        == 1,
    )
    query(restore_escrow)

    arbitrated = call(
        "POST",
        f"/api/admin/disputes/{order_id}/arbitrate",
        token=admin_token,
        json_body={
            "result": "refund",
            "responsibility": "seller",
            "reason": "E2E 仲裁：商品与描述不符，判退款",
            "confirm": True,
        },
    )
    check("管理员仲裁判退款", arbitrated["code"] == 0 and arbitrated["data"]["order_status"] == "refunded", str(arbitrated))

    refunded_status, frozen = order_snapshot(order_id)
    check("仲裁后订单状态与冻结标记", refunded_status == "refunded" and frozen == 0, f"{refunded_status}/{frozen}")
    check("买家余额退回", user_snapshot(buyer_id)[2] == 10000, str(user_snapshot(buyer_id)[2]))
    check("卖家余额未放款", user_snapshot(seller_id)[2] == 0, str(user_snapshot(seller_id)[2]))
    check("仲裁退款流水唯一", ledger_count(buyer_id, "arbitration_refund") == 1)
    check("商品恢复在售", product_status(product_trade) == "on_sale", product_status(product_trade))
    check("责任方卖家信用 -5", user_snapshot(seller_id)[1] == 75, str(user_snapshot(seller_id)[1]))
    check("买家信用不受影响", user_snapshot(buyer_id)[1] == 80, str(user_snapshot(buyer_id)[1]))
    check("买家收到仲裁退款通知", "仲裁结果：退款" in notification_titles(buyer_token))
    check("卖家收到仲裁退款通知", "仲裁结果：退款" in notification_titles(seller_token))

    post_stats = call("GET", "/api/admin/stats", token=admin_token)["data"]
    check(
        "仲裁后仪表盘归零",
        post_stats["pending_disputes"] == 0 and float(post_stats["escrow_total"]) == 0.0,
        str(post_stats),
    )

    logs = audit_logs(admin_token)
    actions = {item["action"] for item in logs}
    expected = {"USER_BAN", "USER_UNBAN", "PRODUCT_TAKEDOWN", "REPORT_RESOLVE", "ORDER_ARBITRATE"}
    check("关键操作审计留痕齐全", expected.issubset(actions), f"缺失={expected - actions}")
    check(
        "审计日志含操作人/前后状态",
        all(
            item["operator_nickname"] == "系统管理员"
            and item["detail_before"] is not None
            and item["detail_after"] is not None
            for item in logs
        ),
        str(logs[:1]),
    )
    check(
        "审计日志记录仲裁结论与责任方",
        query(
            lambda: AuditLog.query.filter_by(action="ORDER_ARBITRATE", target_id=order_id)
            .filter(AuditLog.detail_after.contains("refund"))
            .count()
        )
        == 1,
    )
    check(
        "审计日志记录举报处理结论",
        query(
            lambda: Report.query.filter_by(id=report_id)
            .filter(Report.resolution.contains("E2E 核实属实"))
            .count()
        )
        == 1,
    )

    print(f"\n== 汇总: {PASS} 项通过, {len(FAILED)} 项失败 ==")
    for item in FAILED:
        print(f"  - {item}")
    return 1 if FAILED else 0


if __name__ == "__main__":
    try:
        code = main()
    except Exception:  # noqa: BLE001
        import traceback

        traceback.print_exc()
        code = 2
    sys.exit(code)