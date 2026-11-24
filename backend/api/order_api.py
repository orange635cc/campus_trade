from flask import Blueprint, g, request

from backend.middleware.auth_guard import jwt_required
from backend.models.user import User
from backend.services.order_service import OrderService
from backend.utils.api_response import BizError, ErrorCode, ok
from backend.utils.helpers import cents_to_yuan

order_bp = Blueprint("order", __name__, url_prefix="/api/orders")


@order_bp.post("")
@jwt_required
def create_order():
    data = request.get_json(silent=True) or {}
    product_id = data.get("product_id")
    if not product_id:
        raise BizError(ErrorCode.PARAM_MISSING, "缺少商品参数")
    order = OrderService.create(g.current_user, product_id)
    return ok(
        {
            "order_id": order.id,
            "order_no": order.order_no,
            "amount": cents_to_yuan(order.amount_cents),
            "status": order.status,
            "payment_deadline": order.payment_deadline.isoformat() + "Z" if order.payment_deadline else None,
        }
    )


@order_bp.get("")
@jwt_required
def list_orders():
    role = request.args.get("role", "buyer")
    if role not in ("buyer", "seller"):
        role = "buyer"
    status = request.args.get("status") or None
    page = max(1, int(request.args.get("page", 1) or 1))
    page_size = min(50, max(1, int(request.args.get("page_size", 10) or 10)))
    return ok(OrderService.list_orders(g.current_user, role, status, page, page_size))


@order_bp.get("/<int:order_id>")
@jwt_required
def order_detail(order_id):
    order = OrderService.get_order_for(g.current_user, order_id)
    return ok(order.to_detail(g.current_user.id))


@order_bp.delete("/<int:order_id>")
@jwt_required
def delete_order(order_id):
    OrderService.hide(g.current_user, order_id)
    return ok(None, message="订单记录已删除")


@order_bp.post("/<int:order_id>/pay")
@jwt_required
def pay(order_id):
    data = request.get_json(silent=True) or {}
    confirm = data.get("confirm") is True
    order, buyer = OrderService.pay(g.current_user, order_id, confirm)
    from backend.services.wallet_service import WalletService

    return ok(
        {
            "status": order.status,
            "balance": cents_to_yuan(WalletService.get_balance(order.buyer_id)),
            "paid_at": order.paid_at.isoformat() + "Z" if order.paid_at else None,
        }
    )


@order_bp.post("/<int:order_id>/ship")
@jwt_required
def ship(order_id):
    order = OrderService.ship(g.current_user, order_id)
    return ok(
        {
            "status": order.status,
            "shipped_at": order.shipped_at.isoformat() + "Z" if order.shipped_at else None,
            "confirm_deadline": order.confirm_deadline.isoformat() + "Z" if order.confirm_deadline else None,
        }
    )


@order_bp.post("/<int:order_id>/confirm")
@jwt_required
def confirm(order_id):
    data = request.get_json(silent=True) or {}
    confirm_flag = data.get("confirm") is True
    order = OrderService.confirm(g.current_user, order_id, confirm_flag, auto=False)
    return ok(
        {
            "status": order.status,
            "confirmed_at": order.confirmed_at.isoformat() + "Z" if order.confirmed_at else None,
        }
    )


@order_bp.post("/<int:order_id>/cancel")
@jwt_required
def cancel(order_id):
    order = OrderService.cancel(g.current_user, order_id)
    return ok({"status": order.status})


@order_bp.post("/<int:order_id>/refund-request")
@jwt_required
def refund_request(order_id):
    data = request.get_json(silent=True) or {}
    order = OrderService.request_refund(g.current_user, order_id, data.get("reason"))
    return ok({"status": order.status})


@order_bp.post("/<int:order_id>/refund-respond")
@jwt_required
def refund_respond(order_id):
    data = request.get_json(silent=True) or {}
    agree = data.get("agree") is True
    order = OrderService.respond_refund(g.current_user, order_id, agree)
    return ok({"status": order.status})


@order_bp.post("/<int:order_id>/dispute")
@jwt_required
def dispute(order_id):
    data = request.get_json(silent=True) or {}
    order = OrderService.open_dispute(g.current_user, order_id, data.get("statement"))
    return ok({"status": order.status})


@order_bp.post("/<int:order_id>/review")
@jwt_required
def review(order_id):
    data = request.get_json(silent=True) or {}
    review = OrderService.review(g.current_user, order_id, data.get("rating"), data.get("comment"))
    return ok({"review_id": review.id})