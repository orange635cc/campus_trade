from sqlalchemy import text

from backend.extensions import db
from backend.models.credit import CreditRecord
from backend.models.user import User
from backend.utils.api_response import BizError, ErrorCode


REASON_LABELS = {
    "ON_TIME_SHIP": "按时发货",
    "TIMELY_CONFIRM": "及时确认收货",
    "GOOD_REVIEW": "获得好评",
    "BAD_REVIEW": "获得差评",
    "CLEAN_COMPLETE": "零纠纷完成交易",
    "WTB_DEAL": "响应求购成交",
    "DISPUTE_RESPONSIBLE": "纠纷判定为责任方",
    "PAYMENT_TIMEOUT": "付款超时",
    "MANUAL_ADJUST": "管理员调整",
}


class CreditService:
    @staticmethod
    def apply(user_id, delta, reason, ref_type=None, ref_id=None, commit=False):
        if delta == 0:
            return
        db.session.execute(
            text("UPDATE users SET credit_score = MAX(0, MIN(100, credit_score + :delta)) WHERE id = :uid"),
            {"delta": delta, "uid": user_id},
        )
        db.session.add(
            CreditRecord(
                user_id=user_id,
                delta=delta,
                reason=reason,
                ref_type=ref_type,
                ref_id=ref_id,
            )
        )
        if commit:
            db.session.commit()

    @staticmethod

    def check_publish_allowed(user):
        if user.credit_score < 40:
            raise BizError(ErrorCode.CREDIT_TOO_LOW_PUBLISH, "信用分过低，暂不能发布商品或响应求购")

    @staticmethod
    def check_chat_allowed(user):
        if user.credit_score < 20:
            raise BizError(ErrorCode.CREDIT_TOO_LOW_CHAT, "信用分过低，暂不能发起会话")