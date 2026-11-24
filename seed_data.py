import io
import random
import struct
import sys
import zlib
from datetime import timedelta
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from backend.config import Config

PASSWORD = "shiguang123"
ADMIN_ACCOUNT = Config.ADMIN_SEED_STUDENT_ID
ADMIN_PASSWORD = Config.ADMIN_SEED_PASSWORD


def make_png(color_top, color_bottom, accent=None, width=480, height=480):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    x0, x1 = int(width * 0.28), int(width * 0.72)
    y0, y1 = int(height * 0.30), int(height * 0.70)
    rows = []
    for y in range(height):
        t = y / height
        base = [int(color_top[i] + (color_bottom[i] - color_top[i]) * t) for i in range(3)]
        if accent is not None and y0 <= y <= y1:
            row = bytearray()
            for x in range(width):
                row.extend(accent if x0 <= x <= x1 else base)
            rows.append(b"\x00" + bytes(row))
        else:
            rows.append(b"\x00" + bytes(base) * width)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(b"".join(rows))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


CATEGORY_COLORS = {
    "digital": ((59, 130, 246), (30, 64, 175)),
    "books": ((245, 158, 11), (180, 83, 9)),
    "daily": ((16, 185, 129), (4, 120, 87)),
    "apparel": ((244, 114, 182), (190, 24, 93)),
    "sports": ((239, 68, 68), (153, 27, 27)),
    "beauty": ((168, 85, 247), (109, 40, 217)),
    "instruments": ((251, 191, 36), (161, 98, 7)),
    "other": ((100, 116, 139), (51, 65, 85)),
}

USERS = [
    {"sid": "2023010101", "email": "zhang@campus.edu.cn", "nickname": "小张同学",
     "signature": "数码控，闲置定期清理，支持当面验机", "location": "图书馆东门", "color": ((96, 165, 250), (37, 99, 235))},
    {"sid": "2023010202", "email": "li@campus.edu.cn", "nickname": "小李淘好物",
     "signature": "把闲置交给需要的人", "location": "一号宿舍楼下", "color": ((52, 211, 153), (5, 150, 105))},
    {"sid": "2023010303", "email": "wang@campus.edu.cn", "nickname": "小王学长",
     "signature": "毕业清仓，价格好商量", "location": "二食堂门口", "color": ((251, 191, 36), (217, 119, 6))},
    {"sid": "2023010404", "email": "chen@campus.edu.cn", "nickname": "小陈学姐",
     "signature": "艺术生，出一些画材和乐器", "location": "艺术楼大厅", "color": ((244, 114, 182), (219, 39, 119))},
    {"sid": "2023010505", "email": "ajie@campus.edu.cn", "nickname": "阿杰",
     "signature": "数码爱好者，交易爽快", "location": "操场看台", "color": ((147, 197, 253), (29, 78, 216))},
    {"sid": "2023010606", "email": "xiaoyu@campus.edu.cn", "nickname": "小雨",
     "signature": "备考中，收二手书和文具", "location": "三教一楼", "color": ((196, 181, 253), (124, 58, 237))},
    {"sid": "2023010707", "email": "muzi@campus.edu.cn", "nickname": "木子",
     "signature": "喜欢运动，偶尔出闲置", "location": "体育馆北门", "color": ((253, 164, 175), (225, 29, 72))},
    {"sid": "2023010808", "email": "dapeng@campus.edu.cn", "nickname": "大鹏",
     "signature": "诚心交易，拒绝放鸽子", "location": "快递驿站", "color": ((134, 239, 172), (22, 163, 74))},
    {"sid": "2023010909", "email": "xiaoma@campus.edu.cn", "nickname": "小马",
     "signature": "", "location": "", "color": ((203, 213, 225), (100, 116, 139))},
    {"sid": "2023011010", "email": "shandian@campus.edu.cn", "nickname": "闪电侠",
     "signature": "", "location": "", "color": ((248, 113, 113), (185, 28, 28))},
]

PRODUCTS = [
    {"key": "p01", "seller": 0, "title": "iPad 9 九成新 64G wifi版", "price": "1350.00",
     "category": "digital", "condition": "nearly_new",
     "desc": "自用一年，无磕碰无划痕，电池健康度 92%。含原装充电器和保护壳，包装盒还在。可当面验机，图书馆门口面交。"},
    {"key": "p02", "seller": 1, "title": "小米 Redmi Buds4 无线耳机", "price": "89.00",
     "category": "digital", "condition": "lightly_used",
     "desc": "使用半年，音质正常，续航没问题。含充电仓和两对备用耳帽，盒装齐全。"},
    {"key": "p03", "seller": 2, "title": "考研数学复习全书 2026版", "price": "35.00",
     "category": "books", "condition": "lightly_used",
     "desc": "高数部分有少量笔记，线代概率论几乎全新。附赠打印的公式总结一份，考研加油！"},
    {"key": "p04", "seller": 3, "title": "优衣库轻型羽绒服 男款 L 码", "price": "129.00",
     "category": "apparel", "condition": "nearly_new",
     "desc": "只穿过两三次，洗过一次收纳至今，无污渍无破损。原价 599，冬季保暖神器。"},
    {"key": "p05", "seller": 0, "title": "宿舍护眼小台灯（三档调光）", "price": "25.00",
     "category": "daily", "condition": "lightly_used",
     "desc": "USB 供电，三档亮度可调，宿舍熄灯后神器。用了一学期，功能完好，夹子牢固。"},
    {"key": "p06", "seller": 1, "title": "卡马 D1C 民谣吉他 入门款", "price": "268.00",
     "category": "instruments", "condition": "lightly_used",
     "desc": "社团活动买的，练了一年指法，音准正常无开裂。附琴包、变调夹和三片拨片。"},
    {"key": "p07", "seller": 2, "title": "可调节哑铃一对（2-10kg）", "price": "120.00",
     "category": "sports", "condition": "lightly_used",
     "desc": "宿舍健身一年，杠铃片齐全可自由组合重量，握感防滑。毕业搬家忍痛出。"},
    {"key": "p08", "seller": 3, "title": "素描画具套装（48色+画板）", "price": "59.00",
     "category": "instruments", "condition": "lightly_used",
     "desc": "美术选修课用具，彩铅素描铅笔齐全，画板 4K 带支架，课程结束低价出。"},
    {"key": "p09", "seller": 0, "title": "抽屉式收纳箱三件套", "price": "30.00",
     "category": "daily", "condition": "used",
     "desc": "搬家用不上了，三个大小不一可叠放，装衣服杂物都合适。自提可小刀。"},
    {"key": "p10", "seller": 1, "title": "TPE 瑜伽垫 8mm 加厚", "price": "39.00",
     "category": "sports", "condition": "nearly_new",
     "desc": "买来只用了几次，回弹性好不硌膝盖，附绑带和网袋。"},
    {"key": "p11", "seller": 2, "title": "珂润洗面奶 150ml 未开封", "price": "45.00",
     "category": "beauty", "condition": "brand_new",
     "desc": "双十一囤多了，全新未拆封，生产日期新鲜，敏感肌友好。"},
    {"key": "p12", "seller": 3, "title": "床上折叠电脑桌", "price": "28.00",
     "category": "other", "condition": "used",
     "desc": "宿舍床上写作业看剧神器，可折叠不占地，桌腿有一处掉漆不影响使用。"},
    {"key": "p13", "seller": 0, "title": "手持挂烫机 小巧便携", "price": "35.00",
     "category": "other", "condition": "nearly_new",
     "desc": "面试前买的，用过三次，出蒸汽快，衣服皱褶一烫就平。附量杯。"},
    {"key": "p14", "seller": 0, "title": "索尼 WH-1000XM4 降噪耳机", "price": "899.00",
     "category": "digital", "condition": "nearly_new",
     "desc": "去年双十一入手，用了不到十次，降噪效果很好，配件发票齐全。想换新出掉。"},
    {"key": "p15", "seller": 0, "title": "《算法导论》第三版 中文版", "price": "65.00",
     "category": "books", "condition": "lightly_used",
     "desc": "计算机专业教材，书角有轻微磨损，内页干净无笔记，适合准备秋招的同学。"},
    {"key": "p16", "seller": 1, "title": "宿舍折叠衣架 十个装", "price": "12.00",
     "category": "daily", "condition": "used",
     "desc": "搬家出，十个小衣架，晾袜子内衣很方便，功能完好。"},
    {"key": "p17", "seller": 1, "title": "Converse 帆布鞋 42码 黑色", "price": "89.00",
     "category": "apparel", "condition": "lightly_used",
     "desc": "穿过一学期，鞋底磨损轻微，已清洗晾晒，无明显污渍。尺码偏大建议 42.5 穿。"},
    {"key": "p18", "seller": 2, "title": "李宁羽毛球拍 单拍", "price": "95.00",
     "category": "sports", "condition": "nearly_new",
     "desc": "体育课用过几次，拍面完好未拉线，附拍套。适合入门练习。"},
    {"key": "p19", "seller": 2, "title": "兰蔻小黑瓶精华 50ml", "price": "320.00",
     "category": "beauty", "condition": "brand_new",
     "desc": "专柜购入，全新未拆封，有购买小票，日期到 2027 年。"},
    {"key": "p20", "seller": 3, "title": "尤克里里 23寸 桃花心木", "price": "128.00",
     "category": "instruments", "condition": "lightly_used",
     "desc": "入手两个月，学会了几个和弦，音色清亮。附琴包和拨片，因换吉他出。"},
    {"key": "p21", "seller": 3, "title": "桌面多层收纳架", "price": "22.00",
     "category": "other", "condition": "brand_new",
     "desc": "买重复了，全新未拆封，可放书和化妆品，组装简单。"},
    {"key": "p22", "seller": 0, "title": "罗技 MX Master 3S 鼠标", "price": "399.00",
     "category": "digital", "condition": "lightly_used",
     "desc": "用了一个学期，滚轮顺滑，蓝牙和接收器双模，附 Type-C 充电线。"},
    {"key": "p23", "seller": 1, "title": "大学英语四级词汇书", "price": "15.00",
     "category": "books", "condition": "used",
     "desc": "背过一遍，有荧光笔标记，不影响使用。附赠听力练习册。"},
    {"key": "p24", "seller": 2, "title": "机械键盘 87键 青轴", "price": "60.00",
     "category": "digital", "condition": "used",
     "desc": "用了两年，手感依旧，键帽有打油，宿舍用青轴可能有点吵。已闲置。"},
    {"key": "p25", "seller": 3, "title": "旧双肩书包 大容量", "price": "20.00",
     "category": "apparel", "condition": "used",
     "desc": "高中用到现在的书包，拉链完好，内衬有磨损，便宜出给需要装书的同学。"},
    {"key": "p26", "seller": 9, "title": "渠道货智能手机 全新未拆", "price": "999.00",
     "category": "digital", "condition": "brand_new",
     "desc": "朋友渠道拿的货，比官网便宜很多，支持验货，数量有限先到先得。"},
]

ORDERS = [
    {"key": "ipad", "product": "p01", "buyer": 4, "flow": "completed"},
    {"key": "buds", "product": "p02", "buyer": 5, "flow": "completed"},
    {"key": "math", "product": "p03", "buyer": 6, "flow": "completed"},
    {"key": "down", "product": "p04", "buyer": 4, "flow": "pending"},
    {"key": "lamp", "product": "p05", "buyer": 5, "flow": "pending"},
    {"key": "guitar", "product": "p06", "buyer": 6, "flow": "escrowed"},
    {"key": "dumbbell", "product": "p07", "buyer": 7, "flow": "escrowed"},
    {"key": "sketch", "product": "p08", "buyer": 4, "flow": "awaiting_confirm"},
    {"key": "box", "product": "p09", "buyer": 5, "flow": "awaiting_confirm"},
    {"key": "yogamat", "product": "p10", "buyer": 6, "flow": "refunding",
     "refund_reason": "和室友买重了，想退掉一单，商品还没发货"},
    {"key": "cleanser", "product": "p11", "buyer": 7, "flow": "refunded",
     "refund_reason": "收到后发现生产批次和描述不一致，申请退款"},
    {"key": "desk", "product": "p12", "buyer": 4, "flow": "disputed",
     "statement": "卖家说桌腿完好，但收到后发现一側桌腿裂开了，拍照给卖家也不回，申请平台介入"},
    {"key": "steamer", "product": "p13", "buyer": 5, "flow": "cancelled"},
]

REVIEWS = [
    {"order": "ipad", "reviewer": 4, "rating": "good", "comment": "平板和描述一致，包装很仔细，卖家人很好，下次还来"},
    {"order": "ipad", "reviewer": 0, "rating": "good", "comment": "买家很爽快，当面验机十分钟就成交了"},
    {"order": "buds", "reviewer": 5, "rating": "good", "comment": "耳机音质不错，续航也和描述一致"},
    {"order": "buds", "reviewer": 1, "rating": "neutral", "comment": "交易过程正常，就是约时间改了两次"},
    {"order": "math", "reviewer": 6, "rating": "good", "comment": "书很新，笔记也整理得很清楚，祝学长毕业顺利"},
]

WTBS = [
    {"key": "monitor", "user": 4, "title": "求购 24 寸显示器", "category": "digital",
     "desc": "宿舍外接笔记本用，1080P 即可，希望无坏点，可上门自提。",
     "budget_min": "300", "budget_max": "800",
     "responses": [
         {"user": 0, "content": "我有一台 24 寸 IPS，显示正常，500 出，可以来图书馆东门看"},
         {"user": 2, "content": "有个 27 寸的，稍微超预算，700，需要的话联系我"},
     ]},
    {"key": "english", "user": 5, "title": "求购考研英语真题", "category": "books",
     "desc": "12 月考试，求近十年真题和解析，有笔记也可以。",
     "budget_min": "10", "budget_max": "50",
     "responses": [
         {"user": 0, "content": "我有一整套黄皮书真题，做过一部分，20 元给你"},
     ],
     "accept": 0},
    {"key": "bike", "user": 6, "title": "求购山地自行车", "category": "sports",
     "desc": "想骑车去实习，车况能骑就行，最好带锁。",
     "budget_min": "200", "budget_max": "600",
     "responses": []},
    {"key": "fridge", "user": 7, "title": "求购宿舍小冰箱", "category": "other",
     "desc": "单门小冰箱即可，能制冷无异味。",
     "budget_min": "150", "budget_max": "400",
     "responses": [], "close": True},
    {"key": "earphone", "user": 4, "title": "求购四六级听力耳机", "category": "digital",
     "desc": "考试用，能正常收音就行，考试后也可以再转手。",
     "budget_min": "20", "budget_max": "60",
     "responses": [
         {"user": 3, "content": "我有一个用过两次的听力耳机，35 元，附电池"},
     ]},
]

CHATS = [
    {"a": 4, "b": 0, "product": "p01", "messages": [
        (4, "同学你好，这个 iPad 还在吗？"),
        (0, "在的，九成新，电池健康度 92%，可以当面验机"),
        (4, "能便宜一点吗？1300 可以吗"),
        (0, "1350 已经是实价啦，可以送你保护壳和钢化膜"),
        (4, "好的，那我拍了，明天图书馆东门见"),
        (0, "没问题，到了给我发消息"),
    ]},
    {"a": 5, "b": 1, "product": "p02", "messages": [
        (5, "耳机续航大概多久呀？"),
        (1, "单次四五个小时，充电仓能充三次左右"),
        (5, "好的，我下单了"),
        (1, "收到，下午给你送到宿舍楼下"),
    ]},
    {"a": 6, "b": 2, "product": "p03", "messages": [
        (6, "学长，数学全书还在吗？"),
        (2, "在的，高数有少量笔记，其他部分很新"),
        (6, "可以，我拍了"),
        (2, "好的，明天上午放三教一楼的柜子里，密码发你"),
        (2, "对了，公式总结也一起给你，记得拿"),
    ]},
    {"a": 7, "b": 3, "product": "p12", "messages": [
        (7, "学姐，桌子收到了，但是一侧桌腿裂开了"),
        (3, "不可能呀，我发货前检查过是好的，是不是运输磕到了"),
        (7, "外包装没有破损，打开就是裂的"),
        (3, "那可能是快递的问题，我这边也没办法"),
        (7, "那我申请平台介入吧，照片我都留了"),
    ]},
]

FAVORITES = [
    {"user": 4, "products": ["p14", "p22"]},
    {"user": 5, "products": ["p15", "p16"]},
    {"user": 6, "products": ["p18"]},
]

REPORTS = [
    {"reporter": 5, "target_type": "product", "target": "p26",
     "reason": "卖家在聊天里引导加微信私下转账，怀疑对方在骗取货款，请平台核实",
     "resolve": None},
    {"reporter": 4, "target_type": "product", "target": "p25",
     "reason": "商品描述里含违规词，疑似售卖违禁物品，请管理员核查",
     "resolve": {"result": "confirmed",
                 "resolution": "经核实商品描述违反平台规范，已下架处理并警告卖家",
                 "takedown_product": True}},
    {"reporter": 6, "target_type": "user", "target_user": 9,
     "reason": "该用户多次给我发骚扰消息，还要求线下转账",
     "resolve": {"result": "rejected",
                 "resolution": "经核查聊天记录，未发现骚扰行为，本次举报不成立",
                 "takedown_product": False}},
]

STATUS_LABELS = {
    "pending_payment": "待付款",
    "escrowed": "已付款待发货",
    "shipped": "已发货",
    "awaiting_confirm": "待确认收货",
    "completed": "已完成",
    "cancelled": "已取消",
    "refunding": "退款中",
    "disputed": "纠纷中",
    "refunded": "已退款",
}


class Api:
    def __init__(self, app):
        self.client = app.test_client()

    def request(self, method, path, token=None, **kwargs):
        headers = dict(kwargs.pop("headers", {}) or {})
        if token:
            headers["Authorization"] = f"Bearer {token}"
        resp = self.client.open(path, method=method, headers=headers, **kwargs)
        payload = resp.get_json(silent=True)
        if not payload or payload.get("code") != 0:
            body = resp.get_data(as_text=True)[:400]
            raise RuntimeError(f"{method} {path} 失败: status={resp.status_code} body={body}")
        return payload["data"]

    def try_request(self, method, path, token=None, **kwargs):
        headers = dict(kwargs.pop("headers", {}) or {})
        if token:
            headers["Authorization"] = f"Bearer {token}"
        resp = self.client.open(path, method=method, headers=headers, **kwargs)
        return resp.get_json(silent=True) or {}

    def get(self, path, token=None, **kwargs):
        return self.request("GET", path, token=token, **kwargs)

    def post(self, path, token=None, **kwargs):
        return self.request("POST", path, token=token, **kwargs)

    def put(self, path, token=None, **kwargs):
        return self.request("PUT", path, token=token, **kwargs)


def reset_database():
    db_path = Path(Config.SQLITE_PATH)
    for suffix in ("", "-wal", "-shm"):
        target = Path(str(db_path) + suffix)
        if target.exists():
            try:
                target.unlink()
            except OSError as exc:
                raise SystemExit(
                    f"无法删除 {target}，请先关闭正在运行的后端服务再执行本脚本。原始错误：{exc}"
                )
    upload_dir = Path(Config.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    for item in upload_dir.iterdir():
        if item.is_file():
            item.unlink()
    print(f"[重置] 数据库已清空: {db_path}")
    print(f"[重置] 上传目录已清空: {upload_dir}")


def register_users(api):
    tokens, ids = [], []
    for user in USERS:
        payload = api.try_request(
            "POST",
            "/api/auth/register",
            json={
                "student_id": user["sid"],
                "email": user["email"],
                "password": PASSWORD,
                "nickname": user["nickname"],
            },
        )
        if payload.get("code") == 0:
            tokens.append(payload["data"]["token"])
            ids.append(payload["data"]["user"]["id"])
        else:
            login = api.try_request(
                "POST",
                "/api/auth/login",
                json={"account": user["sid"], "password": PASSWORD},
            )
            if login.get("code") != 0:
                raise RuntimeError(f"注册/登录失败: {user['nickname']} {payload} {login}")
            tokens.append(login["data"]["token"])
            ids.append(login["data"]["user"]["id"])
    return tokens, ids


def setup_profiles(api, tokens):
    for user, token in zip(USERS, tokens):
        if not user["signature"] and not user["location"]:
            continue
        api.put(
            "/api/auth/profile",
            token=token,
            json={"signature": user["signature"], "trade_location": user["location"]},
        )


def upload_avatars(api, tokens):
    for user, token in zip(USERS, tokens):
        top, bottom = user["color"]
        img = make_png(top, bottom, tuple(int(c * 0.6) for c in bottom), width=128, height=128)
        api.post(
            "/api/users/avatar",
            token=token,
            data={"file": (io.BytesIO(img), "avatar.png", "image/png")},
            content_type="multipart/form-data",
        )


def recharge_wallets(api, tokens):
    plan = [(4, "2000.00"), (5, "1500.00"), (6, "1200.00"), (7, "1500.00")]
    for idx, amount in plan:
        api.post("/api/wallet/recharge", token=tokens[idx], json={"amount": amount, "confirm": True})
    api.post("/api/wallet/withdraw", token=tokens[5], json={"amount": "100.00", "confirm": True})


def publish_products(api, tokens):
    ids = {}
    for product in PRODUCTS:
        top, bottom = CATEGORY_COLORS[product["category"]]
        accent = tuple(int(c * 0.55) for c in bottom)
        img = make_png(top, bottom, accent)
        payload = api.post(
            "/api/products",
            token=tokens[product["seller"]],
            data={
                "title": product["title"],
                "price": product["price"],
                "category": product["category"],
                "condition": product["condition"],
                "description": product["desc"],
                "images": (io.BytesIO(img), "cover.png", "image/png"),
            },
            content_type="multipart/form-data",
        )
        ids[product["key"]] = payload["id"]
    return ids


def run_orders(api, tokens, product_ids):
    ids = {}
    for order in ORDERS:
        product = next(p for p in PRODUCTS if p["key"] == order["product"])
        buyer = order["buyer"]
        seller = product["seller"]
        created = api.post(
            "/api/orders",
            token=tokens[buyer],
            json={"product_id": product_ids[order["product"]]},
        )
        order_id = created["order_id"]
        ids[order["key"]] = order_id
        flow = order["flow"]
        if flow == "pending":
            continue
        if flow == "cancelled":
            api.post(f"/api/orders/{order_id}/cancel", token=tokens[buyer])
            continue

        api.post(f"/api/orders/{order_id}/pay", token=tokens[buyer], json={"confirm": True})

        if flow == "escrowed":
            continue
        if flow == "refunding":
            api.post(
                f"/api/orders/{order_id}/refund-request",
                token=tokens[buyer],
                json={"reason": order["refund_reason"]},
            )
            continue
        if flow == "disputed":
            api.post(
                f"/api/orders/{order_id}/dispute",
                token=tokens[buyer],
                json={"statement": order["statement"]},
            )
            continue
        if flow == "refunded":
            api.post(
                f"/api/orders/{order_id}/refund-request",
                token=tokens[buyer],
                json={"reason": order["refund_reason"]},
            )
            api.post(f"/api/orders/{order_id}/refund-respond", token=tokens[seller], json={"agree": True})
            continue

        api.post(f"/api/orders/{order_id}/ship", token=tokens[seller])

        if flow == "awaiting_confirm":
            continue
        if flow == "completed":
            api.post(f"/api/orders/{order_id}/confirm", token=tokens[buyer], json={"confirm": True})
    return ids


def write_reviews(api, tokens, order_ids):
    for review in REVIEWS:
        api.post(
            f"/api/orders/{order_ids[review['order']]}/review",
            token=tokens[review["reviewer"]],
            json={"rating": review["rating"], "comment": review["comment"]},
        )


def publish_wtbs(api, tokens):
    for wtb in WTBS:
        created = api.post(
            "/api/wtb",
            token=tokens[wtb["user"]],
            json={
                "title": wtb["title"],
                "description": wtb["desc"],
                "category": wtb["category"],
                "budget_min": wtb["budget_min"],
                "budget_max": wtb["budget_max"],
            },
        )
        wtb_id = created["id"]
        response_ids = []
        for response in wtb["responses"]:
            payload = api.post(
                f"/api/wtb/{wtb_id}/responses",
                token=tokens[response["user"]],
                json={"content": response["content"]},
            )
            response_ids.append(payload["response_id"])
        if wtb.get("accept") is not None:
            api.post(
                f"/api/wtb/responses/{response_ids[wtb['accept']]}/accept",
                token=tokens[wtb["user"]],
                json={"confirm": True},
            )
        if wtb.get("close"):
            api.post(f"/api/wtb/{wtb_id}/close", token=tokens[wtb["user"]])


def setup_chat(api, tokens, user_ids, product_ids):
    for chat in CHATS:
        created = api.post(
            "/api/chat/conversations",
            token=tokens[chat["a"]],
            json={"peer_id": user_ids[chat["b"]], "source_product_id": product_ids[chat["product"]]},
        )
        conversation_id = created["conversation_id"]
        for sender, content in chat["messages"]:
            api.post(
                f"/api/chat/conversations/{conversation_id}/messages",
                token=tokens[sender],
                json={"content": content},
            )


def setup_favorites(api, tokens, product_ids):
    for favorite in FAVORITES:
        for key in favorite["products"]:
            api.post(f"/api/products/{product_ids[key]}/favorite", token=tokens[favorite["user"]])


def submit_reports(api, tokens, product_ids, user_ids):
    report_ids = []
    for report in REPORTS:
        if report["target_type"] == "product":
            target_id = product_ids[report["target"]]
        else:
            target_id = user_ids[report["target_user"]]
        payload = api.post(
            "/api/reports",
            token=tokens[report["reporter"]],
            json={"target_type": report["target_type"], "target_id": target_id, "reason": report["reason"]},
        )
        report_ids.append(payload["report_id"])
    return report_ids


def admin_actions(api, tokens, user_ids, product_ids, report_ids):
    admin = api.post(
        "/api/auth/login",
        json={"account": ADMIN_ACCOUNT, "password": ADMIN_PASSWORD},
    )
    admin_token = admin["token"]

    api.post(
        f"/api/admin/users/{user_ids[0]}/credit-adjust",
        token=admin_token,
        json={"delta": 16, "reason": "历史交易准时率高，管理员调分", "confirm": True},
    )
    api.post(
        f"/api/admin/users/{user_ids[2]}/credit-adjust",
        token=admin_token,
        json={"delta": 12, "reason": "长期活跃且无纠纷，管理员调分", "confirm": True},
    )
    api.post(
        f"/api/admin/users/{user_ids[8]}/credit-adjust",
        token=admin_token,
        json={"delta": -45, "reason": "多次交易违约、放鸽子，管理员扣分", "confirm": True},
    )
    api.post(
        f"/api/admin/users/{user_ids[9]}/ban",
        token=admin_token,
        json={"reason": "发布违规商品并引导站外私下交易", "confirm": True},
    )

    api.post(f"/api/products/{product_ids['p24']}/off-shelf", token=tokens[2])

    for report, report_id in zip(REPORTS, report_ids):
        resolve = report.get("resolve")
        if not resolve:
            continue
        api.post(
            f"/api/admin/reports/{report_id}/resolve",
            token=admin_token,
            json={
                "result": resolve["result"],
                "resolution": resolve["resolution"],
                "takedown_product": resolve["takedown_product"],
                "confirm": True,
            },
        )
    return admin_token



def seed_extra_notifications(app, user_ids):
    from backend.extensions import db
    from backend.models.chat import Notification
    from backend.utils.helpers import utcnow

    with app.app_context():
        now = utcnow()
        extra = [
            (user_ids[0], "system", "欢迎回到拾光集市", "校园二手交易请优先使用平台担保交易，切勿私下转账。", 1, 12),
            (user_ids[1], "system", "本周五线下交易会", "本周五 18:00 在大学生活动中心有闲置交易会，欢迎带着好物来参加。", 0, 4),
            (user_ids[4], "system", "本周五线下交易会", "本周五 18:00 在大学生活动中心有闲置交易会，你的收藏商品卖家也会到场。", 0, 3),
            (user_ids[8], "credit", "信用分提醒", "你当前的信用分较低，暂时无法发布商品或响应求购，请按时完成交易以恢复信用。", 0, 6),
            (user_ids[3], "system", "你的商品被多人收藏", "「素描画具套装（48色+画板）」近三天被收藏 5 次，可以适当补充描述提升成交率。", 0, 8),
        ]
        for user_id, ntype, title, content, is_read, hours_ago in extra:
            db.session.add(
                Notification(
                    user_id=user_id,
                    type=ntype,
                    title=title,
                    content=content,
                    is_read=is_read,
                    created_at=now - timedelta(hours=hours_ago),
                )
            )
        db.session.commit()


def spread_times(app):
    from backend.extensions import db
    from backend.models.chat import Conversation, Message
    from backend.models.order import Order
    from backend.models.product import Product
    from backend.models.wtb import WantToBuy, WtbResponse
    from backend.utils.helpers import utcnow

    with app.app_context():
        now = utcnow()
        products = Product.query.order_by(Product.id).all()
        for index, product in enumerate(products):
            product.created_at = now - timedelta(days=32 - index * 0.6)
            product.views = 12 + (index * 37) % 280

        order_days = {
            "completed": (7.0, 9.0),
            "refunded": (5.0, 6.0),
            "cancelled": (3.5, 4.5),
            "escrowed": (1.0, 2.0),
            "awaiting_confirm": (0.5, 1.2),
            "refunding": (1.0, 2.0),
            "disputed": (1.0, 1.8),
        }
        orders = Order.query.order_by(Order.id).all()
        for index, order in enumerate(orders):
            if order.status == "pending_payment":
                continue
            low, high = order_days.get(order.status, (1.0, 2.5))
            days = low + (index % 3) * (high - low) / 3
            shift = timedelta(days=days)
            order.created_at = order.created_at - shift
            for field in ("paid_at", "shipped_at", "confirmed_at", "completed_at"):
                value = getattr(order, field)
                if value:
                    setattr(order, field, value - shift)
            if order.payment_deadline:
                order.payment_deadline = order.payment_deadline - shift
            if order.confirm_deadline:
                order.confirm_deadline = order.confirm_deadline - shift

        wtbs = WantToBuy.query.order_by(WantToBuy.id).all()
        for index, wtb in enumerate(wtbs):
            created = now - timedelta(days=16 - index * 1.5)
            wtb.created_at = created
            wtb.expires_at = created + timedelta(days=30)
            for offset, response in enumerate(
                WtbResponse.query.filter_by(wtb_id=wtb.id).order_by(WtbResponse.id).all()
            ):
                response.created_at = created + timedelta(hours=3 + offset * 5)

        conversations = Conversation.query.order_by(Conversation.id).all()
        for index, convo in enumerate(conversations):
            start = now - timedelta(days=5 - index * 0.8)
            messages = Message.query.filter_by(conversation_id=convo.id).order_by(Message.id).all()
            for offset, message in enumerate(messages):
                message.created_at = start + timedelta(minutes=offset * 9)
        db.session.commit()


def print_summary(app, admin_token, api):
    from backend.extensions import db

    with app.app_context():
        from backend.models.audit import AuditLog
        from backend.models.chat import Conversation, ConversationRead, Message, Notification
        from backend.models.credit import CreditRecord
        from backend.models.order import Order, OrderReview
        from backend.models.product import Favorite, Product, ProductImage
        from backend.models.report import Report
        from backend.models.user import BalanceTransaction, User
        from backend.models.wtb import WantToBuy, WtbResponse

        tables = [
            ("users", User),
            ("products", Product),
            ("product_images", ProductImage),
            ("orders", Order),
            ("order_reviews", OrderReview),
            ("balance_transactions", BalanceTransaction),
            ("credit_records", CreditRecord),
            ("notifications", Notification),
            ("favorites", Favorite),
            ("conversations", Conversation),
            ("messages", Message),
            ("conversation_reads", ConversationRead),
            ("want_to_buys", WantToBuy),
            ("wtb_responses", WtbResponse),
            ("reports", Report),
            ("audit_logs", AuditLog),
        ]
        print("\n================ 数据统计 ================")
        for name, model in tables:
            print(f"  {name:<22} {model.query.count()}")

        print("\n================ 商品状态 ================")
        for status, count in (
            db.session.query(Product.status, db.func.count(Product.id)).group_by(Product.status).all()
        ):
            print(f"  {status:<22} {count}")

        print("\n================ 订单状态 ================")
        for status, count in (
            db.session.query(Order.status, db.func.count(Order.id)).group_by(Order.status).all()
        ):
            print(f"  {STATUS_LABELS.get(status, status):<22} {count}")

        stats = api.get("/api/admin/stats", token=admin_token)
        print("\n================ 管理端概览 ================")
        print(f"  用户总数: {stats['total_users']}  在售商品: {stats['on_sale_products']}")
        print(f"  进行中订单: {stats['active_orders']}  托管金额: {stats['escrow_total']} 元")
        print(f"  待处理举报: {stats['pending_reports']}  待仲裁纠纷: {stats['pending_disputes']}")

        print("\n================ 测试账号 ================")
        print(f"  管理员    {ADMIN_ACCOUNT} / {ADMIN_PASSWORD}")
        for user in USERS:
            print(f"  {user['nickname']:<8} {user['sid']} / {PASSWORD}")

        print("\n首页商品检查:")
        page = api.get("/api/products?page=1&page_size=12")
        print(f"  在售总数: {page['total']}")
        for item in page["list"][:6]:
            print(f"    - {item['title']}  ¥{item['price']}  [{item['category_label']}]")


def main():
    reset_database()
    random.seed(20261119)

    from backend import create_app

    app = create_app()
    api = Api(app)

    tokens, user_ids = register_users(api)

    print(f"[用户] 注册完成 {len(tokens)} 个")
    setup_profiles(api, tokens)
    upload_avatars(api, tokens)
    print("[用户] 资料与头像已设置")

    recharge_wallets(api, tokens)
    print("[钱包] 充值/提现流水已生成")

    product_ids = publish_products(api, tokens)
    print(f"[商品] 发布完成 {len(product_ids)} 个")

    order_ids = run_orders(api, tokens, product_ids)
    print(f"[订单] 生成完成 {len(order_ids)} 笔")
    write_reviews(api, tokens, order_ids)
    print(f"[评价] 写入 {len(REVIEWS)} 条")

    publish_wtbs(api, tokens)
    print(f"[求购] 发布 {len(WTBS)} 条")

    setup_chat(api, tokens, user_ids, product_ids)
    print(f"[聊天] 会话 {len(CHATS)} 个")

    setup_favorites(api, tokens, product_ids)
    print(f"[收藏] 写入 {sum(len(f['products']) for f in FAVORITES)} 条")

    report_ids = submit_reports(api, tokens, product_ids, user_ids)
    admin_token = admin_actions(api, tokens, user_ids, product_ids, report_ids)
    print(f"[举报] 提交 {len(report_ids)} 条，管理员已处理举报/调分/封禁")

    seed_extra_notifications(app, user_ids)
    spread_times(app)
    print("[时间] 历史时间线已铺设")

    print_summary(app, admin_token, api)


if __name__ == "__main__":
    main()