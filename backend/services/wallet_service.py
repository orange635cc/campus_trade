from sqlalchemy import text

from backend.extensions import db
from backend.models.user import BalanceTransaction, User
from backend.utils.api_response import BizError, ErrorCode


class WalletService:
    @staticmethod
    def get_balance(user_id):
        return db.session.execute(
            text("SELECT balance FROM users WHERE id = :uid"), {"uid": user_id}
        ).scalar()

    @staticmethod
    def _adjust(user_id, amount_cents, tx_type, order_no=None, source="user", remark=None):
        if amount_cents > 0:
            rows = db.session.execute(
                text("UPDATE users SET balance = balance + :amt WHERE id = :uid"),
                {"amt": amount_cents, "uid": user_id},
            ).rowcount
        else:
            rows = db.session.execute(
                text("UPDATE users SET balance = balance + :amt WHERE id = :uid AND balance + :amt >= 0"),
                {"amt": amount_cents, "uid": user_id},
            ).rowcount
        if rows == 0:
            return None
        new_balance = db.session.execute(
            text("SELECT balance FROM users WHERE id = :uid"), {"uid": user_id}
        ).scalar()
        tx = BalanceTransaction(
            user_id=user_id,
            type=tx_type,
            amount_cents=amount_cents,
            balance_after_cents=new_balance,
            order_no=order_no,
            source=source,
            remark=remark,
        )
        db.session.add(tx)
        return tx

    @staticmethod
    def recharge(user_id, amount_cents):
        tx = WalletService._adjust(user_id, amount_cents, "recharge", source="user", remark="余额充值")
        if tx is None:
            raise BizError(ErrorCode.PARAM_INVALID, "充值金额非法")
        return tx

    @staticmethod
    def withdraw(user_id, amount_cents):
        tx = WalletService._adjust(user_id, -amount_cents, "withdraw", source="user", remark="余额提现")
        if tx is None:
            raise BizError(ErrorCode.INSUFFICIENT_BALANCE, "余额不足，无法提现")
        return tx

    @staticmethod
    def escrow_out(buyer_id, amount_cents, order_no):
        tx = WalletService._adjust(buyer_id, -amount_cents, "escrow_out", order_no=order_no, source="system", remark="担保交易付款托管")
        if tx is None:
            raise BizError(ErrorCode.INSUFFICIENT_BALANCE, "余额不足，请先充值")
        return tx

    @staticmethod
    def release_in(seller_id, amount_cents, order_no, source="system", remark="担保交易放款到账"):
        tx = WalletService._adjust(seller_id, amount_cents, "release_in", order_no=order_no, source=source, remark=remark)
        if tx is None:
            raise BizError(ErrorCode.PARAM_INVALID, "放款失败")
        return tx

    @staticmethod
    def escrow_refund(buyer_id, amount_cents, order_no, tx_type="escrow_refund", remark="担保交易退款"):
        tx = WalletService._adjust(buyer_id, amount_cents, tx_type, order_no=order_no, source="system", remark=remark)
        if tx is None:
            raise BizError(ErrorCode.PARAM_INVALID, "退款失败")
        return tx

    @staticmethod
    def manual_adjust(admin_id, user_id, amount_cents, remark):
        tx = WalletService._adjust(user_id, amount_cents, "manual_adjust", source="admin", remark=remark)
        if tx is None:
            raise BizError(ErrorCode.INSUFFICIENT_BALANCE, "余额不足，无法执行该调整")
        return tx