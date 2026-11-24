import random
from datetime import datetime


def utcnow():
    return datetime.utcnow()


def iso(dt):
    if dt is None:
        return None
    return dt.isoformat() + "Z"


def cents_to_yuan(cents):
    if cents is None:
        return None
    return f"{cents / 100:.2f}"


def yuan_to_cents(value):
    from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

    try:
        d = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    cents = int((d * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return cents


def gen_order_no():
    return "SG" + datetime.utcnow().strftime("%Y%m%d%H%M%S") + f"{random.randint(100000, 999999)}"


def credit_level(score):
    if score >= 95:
        return "outstanding"
    if score >= 80:
        return "excellent"
    if score >= 60:
        return "good"
    if score >= 40:
        return "fair"
    return "poor"


CREDIT_LEVEL_LABELS = {
    "poor": "差",
    "fair": "一般",
    "good": "良好",
    "excellent": "优秀",
    "outstanding": "极好",
}

PRODUCT_CATEGORIES = [
    "digital", "books", "daily", "apparel", "sports", "beauty", "instruments", "other",
]

PRODUCT_CONDITIONS = ["brand_new", "nearly_new", "lightly_used", "used"]

CATEGORY_LABELS = {
    "digital": "数码电子",
    "books": "图书教材",
    "daily": "生活用品",
    "apparel": "服饰鞋包",
    "sports": "运动健身",
    "beauty": "美妆个护",
    "instruments": "乐器文创",
    "other": "其他",
}

CONDITION_LABELS = {
    "brand_new": "全新",
    "nearly_new": "几乎全新",
    "lightly_used": "轻微使用",
    "used": "明显使用",
}