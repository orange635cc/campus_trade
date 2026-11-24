import pytest

from backend.models.product import Product
from backend.services.order_service import OrderService
from backend.utils.api_response import BizError, ErrorCode


def test_second_buyer_cannot_order_reserved_product(make_user, make_product):
    seller = make_user()
    buyer1 = make_user()
    buyer2 = make_user()
    product = make_product(seller)

    OrderService.create(buyer1, product.id)

    with pytest.raises(BizError) as exc:
        OrderService.create(buyer2, product.id)

    assert exc.value.code == ErrorCode.PRODUCT_IN_TRADE


def test_seller_cannot_buy_own_product(make_user, make_product):
    seller = make_user()
    product = make_product(seller)

    with pytest.raises(BizError) as exc:
        OrderService.create(seller, product.id)

    assert exc.value.code == ErrorCode.SELF_OPERATION


def test_off_shelf_product_cannot_be_ordered(make_user, make_product):
    seller = make_user()
    buyer = make_user()
    product = make_product(seller, status=Product.STATUS_OFF_SHELF)

    with pytest.raises(BizError) as exc:
        OrderService.create(buyer, product.id)

    assert exc.value.code == ErrorCode.PRODUCT_NOT_ON_SALE