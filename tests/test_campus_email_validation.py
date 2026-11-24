import inspect
import logging

import pytest

from backend.config import (
    DEFAULT_ALLOWED_EMAIL_DOMAINS,
    parse_allowed_email_domains,
)
from backend.models.user import User
from backend.utils.validator import (
    EMAIL_FORMAT_MESSAGE,
    ValidationError,
    is_allowed_email_domain,
    normalize_and_check_email,
)

PASSWORD = "abc12345"
_seq = {"n": 0}


def _case():
    _seq["n"] += 1
    n = _seq["n"]
    return f"2025{n:06d}", f"case{n}"


def _register(client, student_id, email, password=PASSWORD, nickname="测试用户"):
    return client.post(
        "/api/auth/register",
        json={
            "student_id": student_id,
            "email": email,
            "password": password,
            "nickname": nickname,
        },
    ).get_json()


class TestParseAllowedDomains:
    def test_u01_default_without_warning(self, caplog):
        with caplog.at_level(logging.WARNING, logger="backend.config"):
            result = parse_allowed_email_domains(None)
        assert result == DEFAULT_ALLOWED_EMAIL_DOMAINS
        assert caplog.records == []

    @pytest.mark.parametrize("raw", ["", "   ", " , , "])
    def test_u02_u03_empty_falls_back_with_warning(self, raw, caplog):
        with caplog.at_level(logging.WARNING, logger="backend.config"):
            result = parse_allowed_email_domains(raw)
        assert result == DEFAULT_ALLOWED_EMAIL_DOMAINS
        assert caplog.records

    def test_u04_case_and_whitespace_normalized(self):
        result = parse_allowed_email_domains(" EDU.CN , Campus.EDU.CN ")
        assert "edu.cn" in result
        assert "campus.edu.cn" in result
        assert len(result) == len(set(result))
        assert all(item == item.strip().lower() for item in result)

    def test_u05_union_with_default(self):
        result = parse_allowed_email_domains("example.edu")
        assert "edu.cn" in result
        assert "example.edu" in result


class TestNormalizeAndCheckEmail:
    def test_u06_normalizes_trim_and_case(self):
        assert normalize_and_check_email("  Bit@BIT.EDU.CN  ") == (
            "bit@bit.edu.cn",
            "bit.edu.cn",
        )

    def test_u07_multiple_at_rejected(self):
        with pytest.raises(ValidationError) as exc:
            normalize_and_check_email("a@b@bit.edu.cn")
        assert exc.value.field == "email"

    @pytest.mark.parametrize(
        "value",
        [
            "a@",
            "@bit.edu.cn",
            "ab.edu.cn",
            "a b@bit.edu.cn",
            "a@bit..edu.cn",
            "a@bit.edu.cn.",
            "a@-bit.edu.cn",
            "a@bit-.edu.cn",
        ],
    )
    def test_u08_invalid_formats(self, value):
        with pytest.raises(ValidationError) as exc:
            normalize_and_check_email(value)
        assert exc.value.message == EMAIL_FORMAT_MESSAGE

    @pytest.mark.parametrize(
        "value",
        [
            "a@bit.edu.cn",
            "2023010101@stu.zju.edu.cn",
            "zhang.san+tag@buaa.edu.cn",
        ],
    )
    def test_u09_valid_formats(self, value):
        email, domain = normalize_and_check_email(value)
        assert email == value.lower()
        assert email.endswith(domain)


class TestIsAllowedEmailDomain:
    @pytest.mark.parametrize(
        "domain",
        [
            "edu.cn",
            "bit.edu.cn",
            "buaa.edu.cn",
            "zju.edu.cn",
            "stu.zju.edu.cn",
            "stu.campus.edu.cn",
        ],
    )
    def test_u10_u14_allowed_domains(self, domain):
        assert is_allowed_email_domain(domain, DEFAULT_ALLOWED_EMAIL_DOMAINS) is True

    @pytest.mark.parametrize(
        "domain",
        ["notedu.cn", "bit.edu.cn.evil.com", "edu.cn.attacker.com"],
    )
    def test_u11_phishing_domains_rejected(self, domain):
        assert is_allowed_email_domain(domain, ("edu.cn",)) is False

    @pytest.mark.parametrize(
        "domain",
        ["qq.com", "gmail.com", "163.com", "outlook.com", "foxmail.com"],
    )
    def test_u12_public_mailboxes_rejected(self, domain):
        assert is_allowed_email_domain(domain, DEFAULT_ALLOWED_EMAIL_DOMAINS) is False

    @pytest.mark.parametrize("domain", ["bit.edu.com", "stu.zju.edu.com"])
    def test_u13_edu_com_rejected(self, domain):
        assert is_allowed_email_domain(domain, DEFAULT_ALLOWED_EMAIL_DOMAINS) is False

    def test_u14_campus_subdomain_allowed(self):
        assert is_allowed_email_domain("stu.campus.edu.cn", ("campus.edu.cn",)) is True

    def test_u15_no_bare_endswith_regression(self):
        assert is_allowed_email_domain("notedu.cn", ("edu.cn",)) is False
        source = inspect.getsource(is_allowed_email_domain)
        assert 'endswith("." + candidate)' in source
        assert "endswith(item)" not in source


class TestRegisterEndpoint:
    def test_i01_bit_domain_register_success(self, client):
        student_id, local = _case()
        payload = _register(client, student_id, f"{local}@bit.edu.cn")
        assert payload["code"] == 0
        assert payload["data"]["token"]
        assert payload["data"]["user"]["credit_score"] == 80

    @pytest.mark.parametrize("domain", ["buaa.edu.cn", "zju.edu.cn", "stu.zju.edu.cn"])
    def test_i02_school_subdomains_success(self, client, domain):
        student_id, local = _case()
        payload = _register(client, student_id, f"{local}@{domain}")
        assert payload["code"] == 0, payload

    def test_i03_normalized_email_can_login(self, client):
        student_id, local = _case()
        payload = _register(client, student_id, f"  {local}@BIT.EDU.CN  ")
        assert payload["code"] == 0
        assert payload["data"]["user"]["email"] == f"{local}@bit.edu.cn"
        login = client.post(
            "/api/auth/login",
            json={"account": f"{local}@bit.edu.cn", "password": PASSWORD},
        ).get_json()
        assert login["code"] == 0

    def test_i04_duplicate_email_case_insensitive(self, client):
        first_id, local = _case()
        assert _register(client, first_id, f"{local}@bit.edu.cn")["code"] == 0
        second_id, _ = _case()
        payload = _register(client, second_id, f"{local.upper()}@BIT.EDU.CN")
        assert payload["code"] == 3002

    def test_i05_edu_com_rejected_and_not_persisted(self, client):
        student_id, local = _case()
        first = _register(client, student_id, f"{local}@bit.edu.com")
        second = _register(client, student_id, f"{local}@bit.edu.com")
        assert first["code"] == 1002
        assert second["code"] == 1002
        assert User.query.filter_by(email=f"{local}@bit.edu.com").first() is None

    def test_i06_public_mailbox_message_and_log_redaction(self, client, caplog):
        student_id, local = _case()
        caplog.set_level(logging.WARNING)
        payload = _register(client, student_id, f"{local}@qq.com")
        assert payload["code"] == 1002
        message = payload["message"]
        assert "bit.edu.cn" in message
        assert "认可列表" not in message
        assert "认证列表" not in message
        logs = [record.getMessage() for record in caplog.records]
        assert any("DOMAIN_NOT_ALLOWED" in item for item in logs)
        assert all(local not in item for item in logs)

    @pytest.mark.parametrize(
        "domain",
        ["bit.edu.cn.evil.com", "edu.cn.attacker.com", "notedu.cn"],
    )
    def test_i07_phishing_domains_rejected(self, client, domain):
        student_id, local = _case()
        assert _register(client, student_id, f"{local}@{domain}")["code"] == 1002

    def test_i08_multiple_at_returns_field_error(self, client):
        student_id, local = _case()
        payload = _register(client, student_id, f"a@{local}@bit.edu.cn")
        assert payload["code"] == 1002
        assert "email" in payload["data"]["errors"]

    @pytest.mark.parametrize(
        "email",
        ["a@", "@bit.edu.cn", "a b@bit.edu.cn", "a@bit..edu.cn", "ab.edu.cn"],
    )
    def test_i09_invalid_formats_return_1002(self, client, email):
        student_id, _ = _case()
        payload = _register(client, student_id, email)
        assert payload["code"] == 1002
        assert "email" in payload["data"]["errors"]

    def test_i10_too_long_email_rejected(self, client):
        student_id, _ = _case()
        payload = _register(client, student_id, "a" * 110 + "@bit.edu.cn")
        assert payload["code"] == 1002

    def test_i11_student_id_taken(self, client):
        student_id, local = _case()
        assert _register(client, student_id, f"{local}@bit.edu.cn")["code"] == 0
        _, other_local = _case()
        payload = _register(client, student_id, f"{other_local}@bit.edu.cn")
        assert payload["code"] == 3001

    def test_i12_email_taken(self, client):
        first_id, local = _case()
        assert _register(client, first_id, f"{local}@bit.edu.cn")["code"] == 0
        second_id, _ = _case()
        payload = _register(client, second_id, f"{local.upper()}@BIT.EDU.CN")
        assert payload["code"] == 3002

    def test_i13_weak_password_rejected(self, client):
        student_id, local = _case()
        payload = _register(client, student_id, f"{local}@bit.edu.cn", password="12345678")
        assert payload["code"] == 3004

    def test_i14_domain_checked_before_uniqueness(self, client):
        student_id, local = _case()
        assert _register(client, student_id, f"{local}@bit.edu.cn")["code"] == 0
        _, other_local = _case()
        payload = _register(client, student_id, f"{other_local}@qq.com")
        assert payload["code"] == 1002

    def test_i15_seed_admin_can_login(self, client):
        payload = client.post(
            "/api/auth/login",
            json={"account": "admin@campus.edu.cn", "password": "admin12345"},
        ).get_json()
        assert payload["code"] == 0