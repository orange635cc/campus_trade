import re


class ValidationError(Exception):
    def __init__(self, field, message):
        super().__init__(message)
        self.field = field
        self.message = message

    def to_dict(self):
        return {self.field: self.message}


def require_str(data, field, min_len=1, max_len=None, label=None):
    label = label or field
    value = data.get(field)
    if value is None or (isinstance(value, str) and value.strip() == ""):
        raise ValidationError(field, f"{label}不能为空")
    value = str(value).strip()
    if len(value) < min_len:
        raise ValidationError(field, f"{label}长度不能少于{min_len}个字符")
    if max_len is not None and len(value) > max_len:
        raise ValidationError(field, f"{label}长度不能超过{max_len}个字符")
    return value


def optional_str(data, field, max_len=None, label=None):
    label = label or field
    value = data.get(field)
    if value is None or str(value).strip() == "":
        return None
    value = str(value).strip()
    if max_len is not None and len(value) > max_len:
        raise ValidationError(field, f"{label}长度不能超过{max_len}个字符")
    return value


def require_enum(data, field, allowed, label=None):
    label = label or field
    value = data.get(field)
    if value not in allowed:
        raise ValidationError(field, f"{label}取值非法")
    return value


def require_regex(data, field, pattern, message, label=None):
    label = label or field
    value = data.get(field)
    if not value or not re.fullmatch(pattern, str(value)):
        raise ValidationError(field, message)
    return str(value)


def require_amount(data, field, min_yuan=0.01, max_yuan=99999.0, label="金额"):
    value = data.get(field)
    if value is None:
        raise ValidationError(field, f"{label}不能为空")
    try:
        amount = round(float(str(value)), 2)
    except (TypeError, ValueError):
        raise ValidationError(field, f"{label}格式非法")
    if amount < min_yuan or amount > max_yuan:
        raise ValidationError(field, f"{label}须在{min_yuan}~{max_yuan}元之间（两位小数）")
    return amount


def require_bool(data, field, default=False):
    value = data.get(field, default)
    return value is True or value == "true" or value == 1


def require_positive_int(data, field, label=None):
    label = label or field
    value = data.get(field)
    try:
        iv = int(value)
    except (TypeError, ValueError):
        raise ValidationError(field, f"{label}须为整数")
    if iv <= 0:
        raise ValidationError(field, f"{label}须为正整数")
    return iv


def validate_password(password):
    if not password or len(str(password)) < 8:
        return "密码需不少于8位且同时包含字母与数字"
    if not re.search(r"[A-Za-z]", str(password)) or not re.search(r"\d", str(password)):
        return "密码需不少于8位且同时包含字母与数字"
    return None

EMAIL_FORMAT_MESSAGE = "邮箱格式不正确，请填写完整的校园邮箱地址"
_EMAIL_DOMAIN_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$")
_EMAIL_MAX_LEN = 120
_EMAIL_LOCAL_MAX_LEN = 64


def normalize_and_check_email(raw):
    value = str(raw if raw is not None else "").strip().lower()
    if not 3 <= len(value) <= _EMAIL_MAX_LEN:
        raise ValidationError("email", EMAIL_FORMAT_MESSAGE)
    if not value.isascii() or value.count("@") != 1:
        raise ValidationError("email", EMAIL_FORMAT_MESSAGE)

    local, domain = value.split("@")
    if not local or len(local) > _EMAIL_LOCAL_MAX_LEN or any(ch.isspace() for ch in local):
        raise ValidationError("email", EMAIL_FORMAT_MESSAGE)
    if "." not in domain or domain.startswith(".") or domain.endswith(".") or ".." in domain:
        raise ValidationError("email", EMAIL_FORMAT_MESSAGE)
    for label in domain.split("."):
        if not 1 <= len(label) <= 63 or not _EMAIL_DOMAIN_LABEL_RE.fullmatch(label):
            raise ValidationError("email", EMAIL_FORMAT_MESSAGE)
    return value, domain


def is_allowed_email_domain(domain, allowed):
    d = str(domain or "").strip().lower()
    if not d:
        return False
    if isinstance(allowed, str):
        allowed = (allowed,)
    for item in allowed or ():
        candidate = str(item or "").strip().lower()
        if candidate and (d == candidate or d.endswith("." + candidate)):
            return True
    return False