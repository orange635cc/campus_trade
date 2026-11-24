from backend.extensions import db
from backend.models.user import User
from backend.utils.api_response import ErrorCode


def _login(client, account, password):
    return client.post(
        "/api/auth/login", json={"account": account, "password": password}
    ).get_json()


def test_login_locks_after_five_failures(client, make_user):
    user = make_user()

    for _ in range(4):
        body = _login(client, user.student_id, "wrong-pass")
        assert body["code"] == ErrorCode.PASSWORD_WRONG

    body = _login(client, user.student_id, "wrong-pass")
    assert body["code"] == ErrorCode.ACCOUNT_LOCKED

    body = _login(client, user.student_id, "abc12345")
    assert body["code"] == ErrorCode.ACCOUNT_LOCKED

    fresh = db.session.get(User, user.id)
    db.session.refresh(fresh)
    assert fresh.locked_until is not None


def test_successful_login_resets_attempts(client, make_user):
    user = make_user()

    for _ in range(3):
        _login(client, user.student_id, "wrong-pass")

    body = _login(client, user.student_id, "abc12345")
    assert body["code"] == 0

    fresh = db.session.get(User, user.id)
    db.session.refresh(fresh)
    assert fresh.failed_attempts == 0
    assert fresh.locked_until is None