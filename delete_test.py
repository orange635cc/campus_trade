import os
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="trade_delete_test_"))
os.environ["SQLITE_PATH"] = str(_TMP / "test.db")
os.environ["UPLOAD_DIR"] = str(_TMP / "uploads")

from backend import create_app  # noqa: E402

app = create_app()
client = app.test_client()

passed = 0
failed = []


def check(name, cond, extra=""):
    global passed
    if cond:
        passed += 1
        print(f"PASS {name}")
    else:
        failed.append(name)
        print(f"FAIL {name} {extra}")


def call(method, url, token=None, json_body=None):
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = getattr(client, method.lower())(url, headers=headers, json=json_body)
    return r.get_json()


def register(sid, email, nick):
    r = call("POST", "/api/auth/register", json_body={
        "student_id": sid, "email": email, "password": "abc12345", "nickname": nick,
    })
    return r["data"]["token"], r["data"]["user"]["id"]


def publish(token, title, price, category):
    import io
    import struct
    import zlib

    def png_bytes():
        def chunk(tag, data):
            c = struct.pack(">I", len(data)) + tag + data
            return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

        ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
        idat = zlib.compress(b"\x00\xff\x00\x00")
        return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")

    r = client.post(
        "/api/products",
        data={
            "title": title,
            "price": price,
            "category": category,
            "condition": "used",
            "description": "x",
            "images": (io.BytesIO(png_bytes()), "a.png", "image/png"),
        },
        headers={"Authorization": f"Bearer {token}"},
        content_type="multipart/form-data",
    )
    return r.get_json()["data"]["id"]


def main():
    token_buyer, uid_buyer = register("2024020101", "buyer@campus.edu.cn", "买家")
    token_seller, uid_seller = register("2024020202", "seller@campus.edu.cn", "卖家")
    token_other, uid_other = register("2024020303", "other@campus.edu.cn", "路人")

    pid1 = publish(token_seller, "成交商品", "100.00", "digital")
    call("POST", "/api/wallet/recharge", token=token_buyer, json_body={"amount": "200.00", "confirm": True})
    r = call("POST", "/api/orders", token=token_buyer, json_body={"product_id": pid1})
    oid1 = r["data"]["order_id"]
    call("POST", f"/api/orders/{oid1}/pay", token=token_buyer, json_body={"confirm": True})
    call("POST", f"/api/orders/{oid1}/ship", token=token_seller)
    call("POST", f"/api/orders/{oid1}/confirm", token=token_buyer, json_body={"confirm": True})

    r = call("GET", f"/api/orders/{oid1}", token=token_buyer)
    check("completed order can_delete", r["data"]["can_delete"] is True, str(r))

    # 非参与方不能删除
    r = call("DELETE", f"/api/orders/{oid1}", token=token_other)
    check("non-party delete forbidden", r["code"] == 5004, str(r))

    # 买家删除后，自己不可见
    r = call("DELETE", f"/api/orders/{oid1}", token=token_buyer)
    check("buyer delete order ok", r["code"] == 0, str(r))
    r = call("GET", "/api/orders", token=token_buyer)
    check("buyer order list empty", r["data"]["total"] == 0, str(r["data"]))
    r = call("GET", f"/api/orders/{oid1}", token=token_buyer)
    check("buyer order detail hidden", r["code"] == 5001, str(r))

    # 卖家视角不受影响
    r = call("GET", "/api/orders?role=seller", token=token_seller)
    check("seller still sees order", r["data"]["total"] == 1, str(r["data"]))
    r = call("GET", f"/api/orders/{oid1}", token=token_seller)
    check("seller detail visible", r["code"] == 0 and r["data"]["can_delete"] is True, str(r))
    r = call("DELETE", f"/api/orders/{oid1}", token=token_seller)
    check("seller delete order ok", r["code"] == 0, str(r))
    r = call("GET", "/api/orders?role=seller", token=token_seller)
    check("seller order list empty", r["data"]["total"] == 0, str(r["data"]))

    # 资金流水与信用记录保留
    r = call("GET", "/api/wallet/transactions", token=token_buyer)
    check("balance transactions retained", r["data"]["total"] >= 1, str(r["data"]))
    r = call("GET", "/api/credit/records", token=token_buyer)
    check("credit records retained", r["data"]["total"] >= 1, str(r["data"]))

    # 管理员仍可查看已删除订单
    r = call("POST", "/api/auth/login", json_body={"account": "00000001", "password": "admin12345"})
    admin_token = r["data"]["token"]
    r = call("GET", f"/api/orders/{oid1}", token=admin_token)
    check("admin can still view deleted order", r["code"] == 0, str(r))

    # 进行中订单不可删除
    pid2 = publish(token_seller, "在售商品", "30.00", "daily")
    r = call("POST", "/api/orders", token=token_buyer, json_body={"product_id": pid2})
    oid2 = r["data"]["order_id"]
    r = call("DELETE", f"/api/orders/{oid2}", token=token_buyer)
    check("pending order undeletable", r["code"] == 5002, str(r))
    call("POST", f"/api/orders/{oid2}/cancel", token=token_buyer)
    r = call("DELETE", f"/api/orders/{oid2}", token=token_buyer)
    check("cancelled order deletable", r["code"] == 0, str(r))

    # ---- 聊天记录删除 ----
    r = call("POST", "/api/chat/conversations", token=token_buyer,
             json_body={"peer_id": uid_seller, "source_product_id": pid1})
    cid = r["data"]["conversation_id"]
    call("POST", f"/api/chat/conversations/{cid}/messages", token=token_buyer, json_body={"content": "你好"})
    call("POST", f"/api/chat/conversations/{cid}/messages", token=token_seller, json_body={"content": "在的"})

    r = call("DELETE", f"/api/chat/conversations/{cid}", token=token_other)
    check("non-member delete conversation forbidden", r["code"] == 6002, str(r))

    r = call("DELETE", f"/api/chat/conversations/{cid}", token=token_buyer)
    check("buyer delete conversation ok", r["code"] == 0, str(r))
    r = call("GET", "/api/chat/conversations", token=token_buyer)
    check("buyer conversation list empty", r["data"]["total"] == 0, str(r["data"]))
    r = call("GET", f"/api/chat/conversations/{cid}/messages", token=token_buyer)
    check("buyer history cleared", len(r["data"]["messages"]) == 0, str(r["data"]))

    r = call("GET", "/api/chat/conversations", token=token_seller)
    check("seller conversation unaffected", r["data"]["total"] == 1, str(r["data"]))
    r = call("GET", f"/api/chat/conversations/{cid}/messages", token=token_seller)
    check("seller messages retained", len(r["data"]["messages"]) == 2, str(r["data"]))

    # 对方再发消息后，会话重新出现且只显示新消息
    call("POST", f"/api/chat/conversations/{cid}/messages", token=token_seller, json_body={"content": "还在吗"})
    r = call("GET", "/api/chat/conversations", token=token_buyer)
    check("conversation back after new message", r["data"]["total"] == 1, str(r["data"]))
    r = call("GET", f"/api/chat/conversations/{cid}/messages", token=token_buyer)
    msgs = r["data"]["messages"]
    check("only new message visible", len(msgs) == 1 and msgs[0]["content"] == "还在吗", str(msgs))

    # ---- 通知删除 ----
    r = call("GET", "/api/notifications", token=token_buyer)
    check("notifications exist", r["data"]["total"] >= 1, str(r["data"]))
    nid = r["data"]["list"][0]["id"]
    before = r["data"]["total"]
    r = call("DELETE", f"/api/notifications/{nid}", token=token_buyer)
    check("delete single notification ok", r["code"] == 0, str(r))
    r = call("GET", "/api/notifications", token=token_buyer)
    check("notification removed", r["data"]["total"] == before - 1, str(r["data"]))
    r = call("DELETE", "/api/notifications", token=token_buyer)
    check("clear notifications ok", r["code"] == 0, str(r))
    r = call("GET", "/api/notifications", token=token_buyer)
    check("notifications empty", r["data"]["total"] == 0, str(r["data"]))
    r = call("DELETE", f"/api/notifications/{nid}", token=token_seller)
    check("cannot delete others notification", r["code"] == 1002, str(r))

    print(f"\n===== RESULT: {passed} passed, {len(failed)} failed =====")
    if failed:
        print("FAILED CASES:", failed)
        raise SystemExit(1)


if __name__ == "__main__":
    main()