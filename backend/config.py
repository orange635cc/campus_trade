import logging
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

logger = logging.getLogger(__name__)

DEFAULT_ALLOWED_EMAIL_DOMAINS = (
    "edu.cn",
    "campus.edu.cn",
    "stu.edu.cn",
    "university.edu.cn",
)


def _normalize_domain_items(items):
    normalized = []
    for item in items:
        value = str(item or "").strip().lower()
        if value and value not in normalized:
            normalized.append(value)
    return normalized


def parse_allowed_email_domains(raw, default=DEFAULT_ALLOWED_EMAIL_DOMAINS):
    defaults = _normalize_domain_items(default)
    if raw is None:
        return tuple(defaults)

    parsed = []
    for item in str(raw).replace("，", ",").split(","):
        value = item.strip().lower()
        if not value:
            continue
        if "@" in value or value.startswith(".") or value.endswith(".") or any(ch.isspace() for ch in value):
            logger.warning("忽略无效的校园邮箱域名配置项: %s", value)
            continue
        if value == "edu.com" or value.endswith(".edu.com"):
            logger.warning("校园邮箱白名单显式包含 .edu.com 域名: %s", value)
        if value not in parsed:
            parsed.append(value)

    if not parsed:
        logger.warning("ALLOWED_EMAIL_DOMAINS 为空或全部无效，已回退默认白名单")
        return tuple(defaults)

    merged = list(defaults)
    for value in parsed:
        if value not in merged:
            merged.append(value)
    return tuple(merged)


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "shiguang-market-secret-key-2026")
    JWT_EXPIRES_HOURS = int(os.environ.get("JWT_EXPIRES_HOURS", "2"))

    SQLITE_PATH = os.environ.get("SQLITE_PATH", str(BASE_DIR / "shiguang.db"))
    UPLOAD_DIR = os.environ.get("UPLOAD_DIR", str(BASE_DIR / "uploads"))
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{SQLITE_PATH}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    PAYMENT_TIMEOUT_HOURS = int(os.environ.get("PAYMENT_TIMEOUT_HOURS", "24"))
    AUTO_CONFIRM_DAYS = int(os.environ.get("AUTO_CONFIRM_DAYS", "7"))
    WTB_EXPIRE_DAYS = int(os.environ.get("WTB_EXPIRE_DAYS", "30"))
    MAX_FAVORITES = int(os.environ.get("MAX_FAVORITES", "200"))
    INIT_CREDIT_SCORE = int(os.environ.get("INIT_CREDIT_SCORE", "80"))

    ADMIN_SEED_STUDENT_ID = os.environ.get("ADMIN_SEED_STUDENT_ID", "00000001")
    ADMIN_SEED_EMAIL = os.environ.get("ADMIN_SEED_EMAIL", "admin@campus.edu.cn")
    ADMIN_SEED_PASSWORD = os.environ.get("ADMIN_SEED_PASSWORD", "admin12345")

    ALLOWED_EMAIL_DOMAINS = parse_allowed_email_domains(
        os.environ.get("ALLOWED_EMAIL_DOMAINS"), DEFAULT_ALLOWED_EMAIL_DOMAINS
    )

    MAX_IMAGE_SIZE = 5 * 1024 * 1024
    ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
    MAX_PRODUCT_IMAGES = 9

    REVIEW_WINDOW_DAYS = 15
    LOGIN_MAX_ATTEMPTS = 5
    LOGIN_LOCK_MINUTES = 15
