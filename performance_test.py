"""性能指标测量脚本（spec DFX 4.1）

测量项：
  1. 商品列表分页查询响应时间        ≤ 500ms   （100 条商品数据）
  2. 商品详情接口响应时间            ≤ 500ms
  3. 聊天消息送达延迟                ≤ 2000ms  （1000 条消息数据，按前端轮询周期折算）
  4. 页面首屏可交互时间              ≤ 3000ms  （dist 静态资源 HTTP 加载 + 首屏列表接口）

运行：uv run python performance_test.py
依赖：需先执行 `cd frontend && npm run build` 生成 frontend/dist。

说明：首屏一项测量的是静态资源网络获取与首屏接口耗时之和，
不包含浏览器解析、样式计算与 Vue 挂载，真实可交互时间请在浏览器
DevTools Performance 面板复核（见 21.5 人工核对项）。

脚本在导入 backend 之前将 SQLITE_PATH / UPLOAD_DIR 指向临时目录，
不会读写项目根目录的 shiguang.db 与 uploads/。
"""

import os
import re
import sys
import tempfile
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen

_TMP = Path(tempfile.mkdtemp(prefix="sg_perf_"))
os.environ.setdefault("SQLITE_PATH", str(_TMP / "perf.db"))
os.environ.setdefault("UPLOAD_DIR", str(_TMP / "uploads"))

from backend import create_app  # noqa: E402
from backend.extensions import db  # noqa: E402
from backend.models.chat import Conversation, Message  # noqa: E402
from backend.models.product import Product  # noqa: E402
from backend.models.user import User  # noqa: E402

BASE_DIR = Path(__file__).resolve().parent
PASSWORD = "abc12345"
PRODUCT_COUNT = 100
MESSAGE_COUNT = 1000
LIMITS = {"list": 500, "detail": 500, "message": 2000, "first_screen": 3000}

app = create_app()
client = app.test_client()

PASS = 0
FAILED = []


def check(name, cond, detail):
    global PASS
    if cond:
        PASS += 1
    else:
        FAILED.append(f"{name}: {detail}")
    print(("PASS " if cond else "FAIL ") + name + " -> " + detail)


def seed():
    with app.app_context():
        seller = User(
            student_id="90000000001",
            email="perf-seller@campus.edu.cn",
            nickname="性能卖家",
            role="user",
            credit_score=80,
            balance=0,
        )
        seller.set_password(PASSWORD)
        buyer = User(
            student_id="90000000002",
            email="perf-buyer@campus.edu.cn",
            nickname="性能买家",
            role="user",
            credit_score=80,
            balance=0,
        )
        buyer.set_password(PASSWORD)
        db.session.add_all([seller, buyer])
        db.session.commit()

        products = [
            Product(
                seller_id=seller.id,
                title=f"性能测试商品{i:03d}",
                price_cents=1000 + i * 100,
                category="digital",
                condition="good",
                description="性能测量用数据",
                status=Product.STATUS_ON_SALE,
            )
            for i in range(PRODUCT_COUNT)
        ]
        db.session.add_all(products)
        db.session.commit()

        convo = Conversation(
            user1_id=min(seller.id, buyer.id),
            user2_id=max(seller.id, buyer.id),
        )
        db.session.add(convo)
        db.session.commit()

        messages = [
            Message(
                conversation_id=convo.id,
                sender_id=seller.id if i % 2 == 0 else buyer.id,
                content=f"性能测量历史消息 {i:04d}",
            )
            for i in range(MESSAGE_COUNT)
        ]
        db.session.add_all(messages)
        db.session.commit()

        data = {
            "product_id": products[0].id,
            "conversation_id": convo.id,
            "last_message_id": messages[-1].id,
            "sellers": 1,
        }
        db.session.remove()
        return data


def login(account):
    resp = client.post("/api/auth/login", json={"account": account, "password": PASSWORD})
    body = resp.get_json()
    if body["code"] != 0:
        raise RuntimeError(f"登录失败: {body}")
    return body["data"]["token"]


def measure(fn, rounds=10):
    fn()
    samples = []
    for _ in range(rounds):
        t0 = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - t0) * 1000)
    samples.sort()
    return {
        "p50": samples[len(samples) // 2],
        "p95": samples[min(len(samples) - 1, int(len(samples) * 0.95))],
        "max": samples[-1],
    }


def fmt(stats):
    return f"p50={stats['p50']:.1f}ms p95={stats['p95']:.1f}ms max={stats['max']:.1f}ms"


def read_poll_interval():
    source = (BASE_DIR / "frontend/src/stores/chat.js").read_text(encoding="utf-8")
    match = re.search(r"startMessagePolling\(interval = (\d+)\)", source)
    if not match:
        raise RuntimeError("未能从 chat.js 解析消息轮询间隔")
    return int(match.group(1))


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):  # noqa: A002
        pass


def measure_first_screen(api_p95_ms):
    dist = BASE_DIR / "frontend/dist"
    if not (dist / "index.html").exists():
        return None

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(dist)))
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{httpd.server_address[1]}"
        t0 = time.perf_counter()
        html = urlopen(f"{base}/index.html", timeout=10).read().decode("utf-8")
        assets = list(dict.fromkeys(re.findall(r'(?:src|href)="(/assets/[^"]+)"', html)))
        total_bytes = len(html.encode("utf-8"))
        for asset in assets:
            total_bytes += len(urlopen(f"{base}{asset}", timeout=10).read())
        static_ms = (time.perf_counter() - t0) * 1000
    finally:
        httpd.shutdown()
        httpd.server_close()
    return {"static_ms": static_ms, "total_ms": static_ms + api_p95_ms, "bytes": total_bytes, "assets": len(assets)}


def main():
    print(f"临时数据库: {os.environ['SQLITE_PATH']}")
    data = seed()
    count_products = None
    count_messages = None
    with app.app_context():
        count_products = Product.query.count()
        count_messages = Message.query.count()
        db.session.remove()
    print(f"模拟数据: 商品 {count_products} 条, 消息 {count_messages} 条")

    buyer_token = login("90000000002")
    seller_token = login("90000000001")
    auth = {"Authorization": f"Bearer {buyer_token}"}

    list_stats = measure(
        lambda: client.get("/api/products?page=1&page_size=12&sort=publish_time_desc", headers=auth)
    )
    check(
        "商品列表分页查询 ≤500ms",
        list_stats["p95"] <= LIMITS["list"],
        fmt(list_stats),
    )

    detail_stats = measure(
        lambda: client.get(f"/api/products/{data['product_id']}", headers=auth)
    )
    check(
        "商品详情接口 ≤500ms",
        detail_stats["p95"] <= LIMITS["detail"],
        fmt(detail_stats),
    )

    cid = data["conversation_id"]
    last_id = data["last_message_id"]
    pull_stats = measure(
        lambda: client.get(
            f"/api/chat/conversations/{cid}/messages?after_id={last_id}&limit=50",
            headers=auth,
        )
    )
    interval = read_poll_interval()
    worst_case = interval + pull_stats["p95"]
    check(
        "聊天消息送达 ≤2000ms",
        worst_case <= LIMITS["message"],
        f"轮询间隔={interval}ms + 拉取p95={pull_stats['p95']:.1f}ms = {worst_case:.1f}ms",
    )

    send_stats = measure(
        lambda: client.post(
            f"/api/chat/conversations/{cid}/messages",
            headers=auth,
            json={"content": "性能测量增量消息"},
        ),
        rounds=5,
    )
    print(f"     发送接口 {fmt(send_stats)}（参考值）")

    first = measure_first_screen(list_stats["p95"])
    if first is None:
        check("页面首屏 ≤3000ms", False, "缺少 frontend/dist，请先执行 npm run build")
    else:
        check(
            "页面首屏 ≤3000ms",
            first["total_ms"] <= LIMITS["first_screen"],
            (
                f"静态资源 {first['static_ms']:.1f}ms / {first['bytes'] / 1024:.0f}KB "
                f"+ 列表接口 p95 {list_stats['p95']:.1f}ms = {first['total_ms']:.1f}ms"
            ),
        )

    print(f"\n== 汇总: {PASS} 项通过, {len(FAILED)} 项失败 ==")
    for item in FAILED:
        print(f"  - {item}")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())