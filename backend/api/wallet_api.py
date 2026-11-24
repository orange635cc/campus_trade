from flask import Blueprint, g, request

from backend.extensions import db
from backend.middleware.auth_guard import jwt_required
from backend.models.user import BalanceTransaction, User
from backend.services.wallet_service import WalletService
from backend.utils.api_response import BizError, ErrorCode, ok
from backend.utils.helpers import cents_to_yuan

wallet_bp = Blueprint("wallet", __name__, url_prefix="/api/wallet")


@wallet_bp.get("")
@jwt_required
def my_wallet():
    user = g.current_user
    total = BalanceTransaction.query.filter_by(user_id=user.id).count()
    return ok(
        {
            "balance": cents_to_yuan(user.balance),
            "total_transactions": total,
        }
    )


@wallet_bp.get("/transactions")
@jwt_required
def my_transactions():
    page = max(1, int(request.args.get("page", 1) or 1))
    page_size = min(50, max(1, int(request.args.get("page_size", 15) or 15)))
    query = BalanceTransaction.query.filter_by(user_id=g.current_user.id).order_by(
        BalanceTransaction.id.desc()
    )
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    return ok({"list": [t.to_dict() for t in items], "total": total, "page": page, "page_size": page_size})


@wallet_bp.post("/recharge")
@jwt_required
def recharge():
    data = request.get_json(silent=True) or {}
    if data.get("confirm") is not True:
        raise BizError(ErrorCode.PARAM_INVALID, "请先确认充值操作")
    amount = data.get("amount")
    try:
        cents = int(round(float(amount) * 100))
    except (TypeError, ValueError):
        raise BizError(ErrorCode.PARAM_INVALID, "金额格式非法")
    if cents <= 0:
        raise BizError(ErrorCode.PARAM_INVALID, "充值金额须大于 0")
    if cents > 9999900:
        raise BizError(ErrorCode.PARAM_INVALID, "单笔充值金额过高")
    tx = WalletService.recharge(g.current_user.id, cents)
    db.session.commit()
    return ok({"balance": cents_to_yuan(WalletService.get_balance(g.current_user.id)), "transaction_id": tx.id})


@wallet_bp.post("/withdraw")
@jwt_required
def withdraw():
    data = request.get_json(silent=True) or {}
    if data.get("confirm") is not True:
        raise BizError(ErrorCode.PARAM_INVALID, "请先确认提现操作")
    amount = data.get("amount")
    try:
        cents = int(round(float(amount) * 100))
    except (TypeError, ValueError):
        raise BizError(ErrorCode.PARAM_INVALID, "金额格式非法")
    if cents <= 0:
        raise BizError(ErrorCode.PARAM_INVALID, "提现金额须大于 0")
    tx = WalletService.withdraw(g.current_user.id, cents)
    db.session.commit()
    return ok({"balance": cents_to_yuan(WalletService.get_balance(g.current_user.id)), "transaction_id": tx.id})