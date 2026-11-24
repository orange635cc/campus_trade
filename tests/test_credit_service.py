from backend.extensions import db
from backend.models.credit import CreditRecord
from backend.models.user import User
from backend.services.credit_service import CreditService


def test_credit_clamped_at_zero(make_user):
    user = make_user(credit=3)

    CreditService.apply(user.id, -5, "PAYMENT_TIMEOUT")
    db.session.commit()
    db.session.expire_all()

    assert db.session.get(User, user.id).credit_score == 0


def test_credit_clamped_at_hundred(make_user):
    user = make_user(credit=98)

    CreditService.apply(user.id, 5, "GOOD_REVIEW")
    db.session.commit()
    db.session.expire_all()

    assert db.session.get(User, user.id).credit_score == 100


def test_each_apply_writes_one_record(make_user):
    user = make_user(credit=50)

    CreditService.apply(user.id, 2, "GOOD_REVIEW")
    CreditService.apply(user.id, -1, "BAD_REVIEW")
    db.session.commit()

    records = CreditRecord.query.filter_by(user_id=user.id).order_by(CreditRecord.id).all()
    assert [r.delta for r in records] == [2, -1]
    db.session.expire_all()
    assert db.session.get(User, user.id).credit_score == 51


def test_zero_delta_writes_nothing(make_user):
    user = make_user(credit=60)

    CreditService.apply(user.id, 0, "GOOD_REVIEW")
    db.session.commit()

    assert CreditRecord.query.filter_by(user_id=user.id).count() == 0