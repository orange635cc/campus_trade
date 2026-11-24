import os
import tempfile
from pathlib import Path

import pytest

_TMP = Path(tempfile.mkdtemp(prefix="sg_pytest_"))
os.environ["SQLITE_PATH"] = str(_TMP / "test.db")
os.environ["UPLOAD_DIR"] = str(_TMP / "uploads")

from backend import create_app  # noqa: E402
from backend.extensions import db  # noqa: E402
from backend.models.product import Product  # noqa: E402
from backend.models.user import User  # noqa: E402

_seq = {"n": 0}


def _next():
    _seq["n"] += 1
    return _seq["n"]


@pytest.fixture(scope="session")
def app():
    application = create_app()
    application.config.update(TESTING=True)
    return application


@pytest.fixture(autouse=True)
def _app_ctx(app):
    with app.app_context():
        yield
        db.session.rollback()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def make_user():
    def factory(nickname="测试用户", credit=80, balance=0, role="user"):
        n = _next()
        user = User(
            student_id=f"2024{n:06d}",
            email=f"u{n}@campus.edu.cn",
            nickname=f"{nickname}{n}",
            role=role,
            credit_score=credit,
            balance=balance,
        )
        user.set_password("abc12345")
        db.session.add(user)
        db.session.commit()
        return user

    return factory


@pytest.fixture()
def make_product():
    def factory(seller, price_cents=10000, status=Product.STATUS_ON_SALE):
        n = _next()
        product = Product(
            seller_id=seller.id,
            title=f"测试商品{n}",
            price_cents=price_cents,
            category="digital",
            condition="good",
            status=status,
        )
        db.session.add(product)
        db.session.commit()
        return product

    return factory