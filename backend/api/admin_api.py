from flask import Blueprint, request

from backend.middleware.auth_guard import admin_required
from backend.services.admin_service import AdminService
from backend.utils.api_response import BizError, ErrorCode, ok

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@admin_bp.get("/stats")
@admin_required
def stats():
    return ok(AdminService.stats())


@admin_bp.get("/users")
@admin_required
def list_users():
    return ok(AdminService.list_users(request.args))


@admin_bp.post("/users/<int:user_id>/ban")
@admin_required
def ban_user(user_id):
    from flask import g

    data = request.get_json(silent=True) or {}
    target = AdminService.ban(g.current_user, user_id, data.get("reason"), data.get("confirm") is True)
    return ok({"status": target.status})


@admin_bp.post("/users/<int:user_id>/unban")
@admin_required
def unban_user(user_id):
    from flask import g

    target = AdminService.unban(g.current_user, user_id)
    return ok({"status": target.status})


@admin_bp.post("/users/<int:user_id>/reset-password")
@admin_required
def reset_password(user_id):
    from flask import g

    new_password = AdminService.reset_password(g.current_user, user_id)
    return ok({"new_password": new_password})


@admin_bp.post("/users/<int:user_id>/credit-adjust")
@admin_required
def credit_adjust(user_id):
    from flask import g

    data = request.get_json(silent=True) or {}
    target = AdminService.credit_adjust(
        g.current_user, user_id, data.get("delta"), data.get("reason"), data.get("confirm") is True
    )
    return ok({"credit_score": target.credit_score})


@admin_bp.get("/products")
@admin_required
def list_products():
    return ok(AdminService.list_products(request.args))


@admin_bp.post("/products/<int:product_id>/takedown")
@admin_required
def takedown(product_id):
    from flask import g

    data = request.get_json(silent=True) or {}
    AdminService.takedown(g.current_user, product_id, data.get("reason"), data.get("confirm") is True)
    return ok(None, message="商品已强制下架")


@admin_bp.get("/reports")
@admin_required
def list_reports():
    return ok(AdminService.list_reports(request.args))


@admin_bp.post("/reports/<int:report_id>/resolve")
@admin_required
def resolve_report(report_id):
    from flask import g

    data = request.get_json(silent=True) or {}
    result = data.get("result")
    if result == "confirmed":
        result = "confirmed"
    elif result == "rejected":
        result = "rejected"
    else:
        result = None
    report = AdminService.resolve_report(
        g.current_user, report_id, result, data.get("resolution"), data.get("takedown_product") is True, data.get("confirm") is True
    )
    return ok({"status": report.status})


@admin_bp.get("/disputes")
@admin_required
def list_disputes():
    return ok({"list": AdminService.list_disputes()})


@admin_bp.post("/disputes/<int:order_id>/arbitrate")
@admin_required
def arbitrate(order_id):
    from flask import g

    data = request.get_json(silent=True) or {}
    order = AdminService.arbitrate(
        g.current_user,
        order_id,
        data.get("result"),
        data.get("responsibility"),
        data.get("reason"),
        data.get("confirm") is True,
    )
    return ok({"order_status": order.status, "executed_at": order.completed_at.isoformat() + "Z" if order.completed_at else None})



@admin_bp.get("/audit-logs")
@admin_required
def audit_logs():
    return ok(AdminService.list_audit_logs(request.args))