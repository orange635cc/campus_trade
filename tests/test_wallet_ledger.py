import pytest

from backend.extensions import db
from backend.models.user import BalanceTransaction
from backend.services.wallet_service import WalletService
from backend.utils.api_response import BizError, ErrorCode


def test_ledger_snapshot_equals_current_balance(make_user):
    user = make_user(balance=0)

    WalletService.recharge(user.id, 5000)
    WalletService.recharge(user.id, 2500)
    WalletService.withdraw(user.id, 1000)
    db.session.commit()

    last = (
        BalanceTransaction.query.filter_by(user_id=user.id)
        .order_by(BalanceTransaction.id.desc())
        .first()
    )
    assert last.balance_after_cents == 6500
    assert WalletService.get_balance(user.id) == 6500


def test_withdraw_insufficient_keeps_balance(make_user):
    user = make_user(balance=100)

    with pytest.raises(BizError) as exc:
        WalletService.withdraw(user.id, 101)

    assert exc.value.code == ErrorCode.INSUFFICIENT_BALANCE
    db.session.rollback()
    assert WalletService.get_balance(user.id) == 100


def test_escrow_out_then_release_in_keeps_books_balanced(make_user):
    buyer = make_user(balance=10000)
    seller = make_user(balance=0)

    WalletService.escrow_out(buyer.id, 8000, "SG-TEST-0001")
    WalletService.release_in(seller.id, 8000, "SG-TEST-0001")
    db.session.commit()

    assert WalletService.get_balance(buyer.id) == 2000
    assert WalletService.get_balance(seller.id) == 8000