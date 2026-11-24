from flask import Blueprint, g, request

from backend.extensions import db
from backend.middleware.auth_guard import jwt_required
from backend.models.report import Report
from backend.utils.api_response import BizError, ErrorCode, ok
from backend.utils.sensitive_words import contains_blocked

report_bp = Blueprint("report", __name__, url_prefix="/api/reports")


@report_bp.post("")
@jwt_required
def submit_report():
    data = request.get_json(silent=True) or {}
    target_type = data.get("target_type")
    if target_type not in Report.TARGET_TYPES:
        raise BizError(ErrorCode.PARAM_INVALID, "举报对象类型取值非法")
    target_id = data.get("target_id")
    if not target_id:
        raise BizError(ErrorCode.PARAM_MISSING, "缺少举报对象参数")
    reason = (data.get("reason") or "").strip()
    if not 1 <= len(reason) <= 300:
        raise BizError(ErrorCode.PARAM_INVALID, "举报理由长度须为 1-300 个字符")
    if contains_blocked(reason):
        raise BizError(ErrorCode.CONTENT_BLOCKED, "举报理由包含违规内容")
    report = Report(
        reporter_id=g.current_user.id,
        target_type=target_type,
        target_id=int(target_id),
        reason=reason,
        status=Report.STATUS_PENDING,
    )
    db.session.add(report)
    db.session.commit()
    return ok({"report_id": report.id}, message="举报已提交，管理员会尽快处理")