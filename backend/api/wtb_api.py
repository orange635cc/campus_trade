from flask import Blueprint, g, request

from backend.middleware.auth_guard import jwt_required
from backend.services.wtb_service import WtbService
from backend.utils.api_response import ok

wtb_bp = Blueprint("wtb", __name__, url_prefix="/api/wtb")


@wtb_bp.get("")
def list_wtb():
    return ok(WtbService.list_wtb(request.args))


@wtb_bp.post("")
@jwt_required
def publish_wtb():
    payload = request.get_json(silent=True) or {}
    wtb = WtbService.publish(g.current_user, payload)
    return ok(wtb.to_card())


@wtb_bp.get("/<int:wtb_id>")
def wtb_detail(wtb_id):
    return ok(WtbService.get_detail(wtb_id))


@wtb_bp.post("/<int:wtb_id>/close")
@jwt_required
def close_wtb(wtb_id):
    WtbService.close(g.current_user, wtb_id)
    return ok(None, message="求购已关闭")


@wtb_bp.post("/<int:wtb_id>/responses")
@jwt_required
def add_response(wtb_id):
    payload = request.get_json(silent=True) or {}
    resp = WtbService.add_response(g.current_user, wtb_id, payload)
    return ok({"response_id": resp.id})


@wtb_bp.put("/responses/<int:response_id>")
@jwt_required
def edit_response(response_id):
    payload = request.get_json(silent=True) or {}
    resp = WtbService.edit_response(g.current_user, response_id, payload)
    return ok({"response_id": resp.id})


@wtb_bp.post("/responses/<int:response_id>/accept")
@jwt_required
def accept_response(response_id):
    data = request.get_json(silent=True) or {}
    confirm = data.get("confirm") is True
    wtb = WtbService.accept_response(g.current_user, response_id, confirm)
    return ok({"wtb_status": wtb.status, "accepted_response_id": response_id})