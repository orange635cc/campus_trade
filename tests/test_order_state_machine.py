import pytest

from backend.services.order_service import TRANSITIONS, OrderService
from backend.utils.api_response import BizError, ErrorCode


def test_invalid_event_is_rejected(make_user, make_product):
    buyer = make_user()
    seller = make_user()
    product = make_product(seller)
    order = OrderService.create(buyer, product.id)

    with pytest.raises(BizError) as exc:
        OrderService._transition(order, "seller_ship")

    assert exc.value.code == ErrorCode.INVALID_STATE_TRANSITION


def test_completed_order_has_no_outgoing_transition(make_user, make_product):
    buyer = make_user()
    seller = make_user()
    product = make_product(seller)
    order = OrderService.create(buyer, product.id)
    order.status = "completed"

    with pytest.raises(BizError) as exc:
        OrderService._transition(order, "buyer_pay")

    assert exc.value.code == ErrorCode.INVALID_STATE_TRANSITION


def test_transition_whitelist_shape():
    assert TRANSITIONS[("pending_payment", "buyer_pay")] == "escrowed"
    assert TRANSITIONS[("awaiting_confirm", "buyer_confirm")] == "completed"
    assert TRANSITIONS[("disputed", "admin_arbitrate_refund")] == "refunded"
    assert ("completed", "buyer_pay") not in TRANSITIONS