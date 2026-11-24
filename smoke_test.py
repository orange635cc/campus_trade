import io
import json
import struct
import zlib

from backend import create_app

app = create_app()
client = app.test_client()


def png_bytes():
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    idat = zlib.compress(b"\x00\xff\x00\x00")
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def png_file(name="a.png"):
    return (io.BytesIO(png_bytes()), name, "image/png")


def call(method, url, token=None, json_body=None, data=None, files=None):
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    kwargs = {"headers": headers}
    if json_body is not None:
        kwargs["json"] = json_body
    if data is not None:
        if files:
            data = dict(data)
            data["images"] = [png_file(f) for f in files]
        kwargs["data"] = data
    r = getattr(client, method.lower())(url, **kwargs)
    return r.get_json()


def main():
    ok_count = 0
    failed = []

    def check(name, cond, extra=""):
        nonlocal ok_count
        if cond:
            ok_count += 1
        else:
            failed.append(f"{name} {extra}")
        print(("PASS " if cond else "FAIL ") + name + (f" {extra}" if not cond else ""))

    r = call("GET", "/api/health")
    check("health", r["code"] == 0)

    # 注册卖家
    r = call("POST", "/api/auth/register", json_body={
        "student_id": "2023000101", "email": "seller@campus.edu.cn",
        "password": "abc12345", "nickname": "卖家小明",
    })
    check("register seller", r["code"] == 0, str(r))
    seller_token = r["data"]["token"]
    seller_id = r["data"]["user"]["id"]

    # 重复注册
    r = call("POST", "/api/auth/register", json_body={
        "student_id": "2023000101", "email": "seller2@campus.edu.cn",
        "password": "abc12345", "nickname": "重复",
    })
    check("duplicate student_id 3001", r["code"] == 3001, str(r))

    # 弱密码
    r = call("POST", "/api/auth/register", json_body={
        "student_id": "2023000199", "email": "weak@campus.edu.cn",
        "password": "12345678", "nickname": "弱密码",
    })
    check("weak password 3004", r["code"] == 3004, str(r))

    # 注册买家
    r = call("POST", "/api/auth/register", json_body={
        "student_id": "2023000202", "email": "buyer@campus.edu.cn",
        "password": "abc12345", "nickname": "买家小红",
    })
    buyer_token = r["data"]["token"]
    buyer_id = r["data"]["user"]["id"]
    check("register buyer", r["code"] == 0, str(r))

    # 登录锁定：连续5次错误
    for i in range(5):
        r = call("POST", "/api/auth/login", json_body={"account": "2023000202", "password": "wrong999"})
    check("login lock 2003", r["code"] == 2003, str(r))
    r = call("POST", "/api/auth/login", json_body={"account": "2023000202", "password": "abc12345"})
    check("locked correct pwd rejected", r["code"] == 2003, str(r))

    # 解锁：直接改库
    from backend.extensions import db
    from backend.models.user import User
    with app.app_context():
        u = db.session.get(User, buyer_id)
        u.locked_until = None
        db.session.commit()
    r = call("POST", "/api/auth/login", json_body={"account": "2023000202", "password": "abc12345"})
    check("login after unlock", r["code"] == 0, str(r))
    buyer_token = r["data"]["token"]

    # 敏感词
    r = call("POST", "/api/products", token=seller_token, data={
        "title": "出售毒品", "price": "10.00", "category": "other", "condition": "used",
        "description": "测试",
    }, files=["a.png"])
    check("sensitive word 1003", r["code"] == 1003, str(r))

    # 发布商品（multipart）
    r = call("POST", "/api/products", token=seller_token, data={
        "title": "考研数学全书", "price": "59.00", "category": "books",
        "condition": "nearly_new", "description": "几乎全新，含笔记",
    }, files=["a.png"])
    check("publish product", r["code"] == 0, str(r))
    pid = r["data"]["id"]

    # 非法价格
    r = call("POST", "/api/products", token=seller_token, data={
        "title": "超价商品", "price": "100000", "category": "books",
        "condition": "used", "description": "x",
    }, files=["a.png"])
    check("price over limit 1002", r["code"] == 1002, str(r))

    # 匿名列表
    r = call("GET", "/api/products?keyword=考研&category=books")
    check("list products filter", r["code"] == 0 and r["data"]["total"] == 1, str(r.get("data")))

    # 自买自卖
    r = call("POST", "/api/orders", token=seller_token, json_body={"product_id": pid})
    check("self buy 2006", r["code"] == 2006, str(r))

    # 收藏（须在下单锁定商品前测试）
    r = call("POST", f"/api/products/{pid}/favorite", token=buyer_token)
    check("favorite", r["code"] == 0, str(r))
    r = call("POST", f"/api/products/{pid}/favorite", token=buyer_token)
    check("favorite dup ok", r["code"] == 0, str(r))
    r = call("GET", "/api/favorites", token=buyer_token)
    check("favorites list", r["code"] == 0 and r["data"]["total"] == 1, str(r.get("data")))

    # 买家充值
    r = call("POST", "/api/wallet/recharge", token=buyer_token, json_body={"amount": "100.00", "confirm": True})
    check("recharge", r["code"] == 0 and r["data"]["balance"] == "100.00", str(r))

    # 下单
    r = call("POST", "/api/orders", token=buyer_token, json_body={"product_id": pid})
    check("create order", r["code"] == 0, str(r))
    oid = r["data"]["order_id"]

    # 非法状态转移：直接确认收货
    r = call("POST", f"/api/orders/{oid}/confirm", token=buyer_token, json_body={"confirm": True})
    check("invalid transition 5002", r["code"] == 5002, str(r))

    # 付款
    r = call("POST", f"/api/orders/{oid}/pay", token=buyer_token, json_body={"confirm": True})
    check("pay escrow", r["code"] == 0 and r["data"]["status"] == "escrowed", str(r))

    # 余额不足再买
    r = call("POST", f"/api/orders/{oid}/pay", token=buyer_token, json_body={"confirm": True})
    check("double pay 5002", r["code"] == 5002, str(r))

    # 发货
    r = call("POST", f"/api/orders/{oid}/ship", token=seller_token)
    check("ship", r["code"] == 0 and r["data"]["status"] == "awaiting_confirm", str(r))

    # 确认收货
    r = call("POST", f"/api/orders/{oid}/confirm", token=buyer_token, json_body={"confirm": True})
    check("confirm complete", r["code"] == 0 and r["data"]["status"] == "completed", str(r))

    # 卖家余额到账 + 信用加分
    r = call("GET", "/api/auth/me", token=seller_token)
    check("seller balance 59", r["data"]["balance"] == "59.00", str(r["data"]))
    check("seller credit up", r["data"]["credit_score"] > 80, str(r["data"]["credit_score"]))

    # 重复评价 & 差评扣分
    r = call("POST", f"/api/orders/{oid}/review", token=buyer_token, json_body={"rating": "good", "comment": "很好"})
    check("review good", r["code"] == 0, str(r))
    r = call("POST", f"/api/orders/{oid}/review", token=buyer_token, json_body={"rating": "bad", "comment": "改"})
    check("duplicate review 5006", r["code"] == 5006, str(r))


    # 聊天
    r = call("POST", "/api/chat/conversations", token=buyer_token, json_body={"peer_id": seller_id, "source_product_id": pid})
    check("conversation", r["code"] == 0, str(r))
    cid = r["data"]["conversation_id"]
    r = call("POST", f"/api/chat/conversations/{cid}/messages", token=buyer_token, json_body={"content": "同学你好"})
    check("send message", r["code"] == 0, str(r))
    r = call("GET", "/api/chat/conversations", token=seller_token)
    check("unread=1", r["data"]["list"][0]["unread"] == 1, str(r["data"]["list"]))
    r = call("GET", f"/api/chat/conversations/{cid}/messages?after_id=0", token=seller_token)
    check("pull messages", r["code"] == 0 and len(r["data"]["messages"]) == 1, str(r.get("data")))
    r = call("GET", "/api/chat/conversations", token=seller_token)
    check("unread cleared after enter", r["data"]["list"][0]["unread"] == 0, str(r["data"]["list"]))

    # 求购
    r = call("POST", "/api/wtb", token=buyer_token, json_body={"title": "求二手吉他", "category": "instruments", "budget_min": "100", "budget_max": "300"})
    check("wtb publish", r["code"] == 0, str(r))
    wid = r["data"]["id"]
    r = call("POST", f"/api/wtb/{wid}/responses", token=seller_token, json_body={"content": "我有一把九成新吉他"})
    check("wtb response", r["code"] == 0, str(r))
    rid = r["data"]["response_id"]
    r = call("POST", f"/api/wtb/{wid}/responses", token=seller_token, json_body={"content": "再来一条"})
    check("dup response 7003", r["code"] == 7003, str(r))
    r = call("POST", f"/api/wtb/responses/{rid}/accept", token=buyer_token, json_body={"confirm": True})
    check("accept response", r["code"] == 0 and r["data"]["wtb_status"] == "satisfied", str(r))

    # 通知
    r = call("GET", "/api/notifications", token=seller_token)
    check("seller notifications", r["code"] == 0 and r["data"]["total"] >= 3, str(r.get("data", {}).get("total")))

    # 管理员
    r = call("POST", "/api/auth/login", json_body={"account": "00000001", "password": "admin12345"})
    check("admin login", r["code"] == 0, str(r))
    admin_token = r["data"]["token"]

    r = call("GET", "/api/admin/stats", token=admin_token)
    check("admin stats", r["code"] == 0 and r["data"]["total_users"] == 3, str(r.get("data")))

    r = call("GET", "/api/admin/stats", token=buyer_token)
    check("non-admin 2005", r["code"] == 2005, str(r))

    # 举报 + 处理
    r = call("POST", "/api/reports", token=buyer_token, json_body={"target_type": "product", "target_id": pid, "reason": "测试举报"})
    check("report submit", r["code"] == 0, str(r))
    rep_id = r["data"]["report_id"]
    r = call("POST", f"/api/admin/reports/{rep_id}/resolve", token=admin_token, json_body={"result": "rejected", "resolution": "不属实", "confirm": True})
    check("report resolve", r["code"] == 0, str(r))

    # 封禁
    r = call("POST", f"/api/admin/users/{buyer_id}/ban", token=admin_token, json_body={"reason": "违规", "confirm": True})
    check("ban user", r["code"] == 0, str(r))
    r = call("GET", "/api/auth/me", token=buyer_token)
    check("banned token invalid 2004", r["code"] == 2004, str(r))
    r = call("POST", f"/api/admin/users/{buyer_id}/unban", token=admin_token)
    check("unban", r["code"] == 0, str(r))

    # 审计日志
    r = call("GET", "/api/admin/audit-logs", token=admin_token)
    check("audit logs", r["code"] == 0 and r["data"]["total"] >= 3, str(r.get("data", {}).get("total")))

    print(f"\n===== RESULT: {ok_count} passed, {len(failed)} failed =====")
    if failed:
        for f_ in failed:
            print("FAILED:", f_)
        raise SystemExit(1)


if __name__ == "__main__":
    main()