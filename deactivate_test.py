from backend import create_app
from backend.utils.uploader import save_image  # noqa: F401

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
    token_a, uid_a = register("2024010101", "a@campus.edu.cn", "测试甲")
    token_b, uid_b = register("2024010202", "b@campus.edu.cn", "测试乙")

    # 甲发布两个商品
    pid1 = publish(token_a, "测试键盘", "100.00", "digital")
    pid2 = publish(token_a, "测试鼠标", "50.00", "digital")
    check("publish 2 products", pid1 and pid2)

    # 乙收藏 pid1
    call("POST", f"/api/products/{pid1}/favorite", token=token_b)

    # ---- 商品删除测试 ----
    # 非卖家删除 -> 2005
    r = call("DELETE", f"/api/products/{pid1}", token=token_b)
    check("non-owner delete forbidden", r["code"] == 2005, str(r))

    # 卖家删除 pid1
    r = call("DELETE", f"/api/products/{pid1}", token=token_a)
    check("owner delete ok", r["code"] == 0, str(r))
    r = call("GET", f"/api/products/{pid1}")
    check("deleted product gone", r["code"] == 4001, str(r))
    # 乙收藏列表不再包含 pid1
    r = call("GET", "/api/favorites", token=token_b)
    check("favorite cascaded", r["data"]["total"] == 0, str(r["data"]))

    # pid2 下架后删除
    call("POST", f"/api/products/{pid2}/off-shelf", token=token_a)
    r = call("DELETE", f"/api/products/{pid2}", token=token_a)
    check("delete off-shelf product ok", r["code"] == 0, str(r))

    # 已售商品不可删：丙买走甲的商品
    pid3 = publish(token_a, "出售中的书", "20.00", "books")
    call("POST", "/api/wallet/recharge", token=token_b, json_body={"amount": "50.00", "confirm": True})
    r = call("POST", "/api/orders", token=token_b, json_body={"product_id": pid3})
    oid = r["data"]["order_id"]
    call("POST", f"/api/orders/{oid}/pay", token=token_b, json_body={"confirm": True})
    r = call("DELETE", f"/api/products/{pid3}", token=token_a)
    check("reserved product undeletable", r["code"] == 5002, str(r))
    # 完成交易
    call("POST", f"/api/orders/{oid}/ship", token=token_a)
    call("POST", f"/api/orders/{oid}/confirm", token=token_b, json_body={"confirm": True})
    r = call("DELETE", f"/api/products/{pid3}", token=token_a)
    check("sold product undeletable", r["code"] == 5002, str(r))

    # ---- 注销测试 ----
    # 密码错误 -> 2002
    r = call("DELETE", "/api/auth/account", token=token_a, json_body={"password": "wrong", "confirm": True})
    check("deactivate wrong pwd", r["code"] == 2002, str(r))

    # 甲有已完成订单（无进行中）应可注销；先给乙制造进行中订单场景测乙
    token_c, uid_c = register("2024010303", "c@campus.edu.cn", "测试丙")
    pid4 = publish(token_c, "丙的桌子", "30.00", "daily")
    call("POST", "/api/wallet/recharge", token=token_b, json_body={"amount": "50.00", "confirm": True})
    r = call("POST", "/api/orders", token=token_b, json_body={"product_id": pid4})
    oid2 = r["data"]["order_id"]
    # 乙有进行中订单 -> 拒绝注销
    r = call("DELETE", "/api/auth/account", token=token_b, json_body={"password": "abc12345", "confirm": True})
    check("deactivate blocked by active order", r["code"] == 3005, str(r))
    # 取消后可注销
    call("POST", f"/api/orders/{oid2}/cancel", token=token_b)
    # 乙发布一个自己的商品，注销时应随之删除
    pid_b_own = publish(token_b, "乙的台灯", "18.00", "daily")
    r = call("DELETE", "/api/auth/account", token=token_b, json_body={"password": "abc12345", "confirm": True})
    check("deactivate ok after cancel", r["code"] == 0, str(r))

    # 注销后：token 失效 2007、无法登录（学号已匿名化，等同账号不存在）、个人信息匿名化、名下商品清除
    r = call("GET", "/api/auth/me", token=token_b)
    check("deactivated token rejected", r["code"] == 2007, str(r))
    r = call("POST", "/api/auth/login", json_body={"account": "2024010202", "password": "abc12345"})
    check("deactivated login rejected", r["code"] in (2002, 2007), str(r))
    # 乙自己的商品被清除；丙的商品（pid4）保留
    r = call("GET", "/api/products")
    ids = [p["id"] for p in r["data"]["list"]]
    check("deactivated user products removed", pid_b_own not in ids and pid4 in ids, str(ids))
    r = call("GET", f"/api/users/{uid_b}", token=token_a)
    check("anonymized nickname", r["data"]["nickname"] == "已注销用户", str(r.get("data")))

    # 聊天：甲无法向已注销的乙发起会话
    r = call("POST", "/api/chat/conversations", token=token_a, json_body={"peer_id": uid_b})
    check("chat to deactivated rejected", r["code"] == 6004, str(r))

    # 甲注销（有已完成订单，无进行中）
    r = call("DELETE", "/api/auth/account", token=token_a, json_body={"password": "abc12345", "confirm": True})
    check("seller with completed orders can deactivate", r["code"] == 0, str(r))
    # 已完成订单仍可查看（丙视角不受影响）
    r = call("GET", "/api/orders", token=token_c, json_body=None)
    check("peer orders unaffected", r["code"] == 0, str(r))

    # 丙发布商品供删除后验证上传文件清理
    pid5 = publish(token_c, "丙的灯", "15.00", "daily")
    from pathlib import Path

    from backend.extensions import db as _db
    from backend.models.product import ProductImage as _PI

    with app.app_context():
        img = _PI.query.filter_by(product_id=pid5).first()
        img_url = img.url if img else None
        filename = img_url.split("/")[-1] if img_url else None
        existed = filename and (Path(app.config["UPLOAD_DIR"]) / filename).exists()
    check("image file exists before delete", bool(existed))
    call("DELETE", f"/api/products/{pid5}", token=token_c)
    after_exists = filename and (Path(app.config["UPLOAD_DIR"]) / filename).exists()
    check("image file removed after delete", not after_exists)

    print(f"\n===== RESULT: {passed} passed, {len(failed)} failed =====")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()