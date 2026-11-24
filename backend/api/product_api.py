from flask import Blueprint, g, request

from backend.middleware.auth_guard import jwt_required
from backend.services.favorite_service import FavoriteService
from backend.services.product_service import ProductService
from backend.utils.api_response import ok

product_bp = Blueprint("product", __name__, url_prefix="/api/products")
upload_bp = Blueprint("upload", __name__, url_prefix="/api/uploads")


@product_bp.get("")
def list_products():
    return ok(ProductService.list_products(request.args))


@product_bp.post("")
@jwt_required
def publish():
    product = ProductService.publish(g.current_user, request.form)
    return ok(product.to_card())


@product_bp.get("/<int:product_id>")
def product_detail(product_id):
    _, data = ProductService.get_detail(product_id)
    return ok(data)


@product_bp.put("/<int:product_id>")
@jwt_required
def update_product(product_id):
    payload = request.get_json(silent=True) or {}
    product = ProductService.update(g.current_user, product_id, payload)
    return ok(product.to_card())


@product_bp.post("/<int:product_id>/off-shelf")
@jwt_required
def off_shelf(product_id):
    ProductService.off_shelf(g.current_user, product_id)
    return ok(None, message="商品已下架")


@product_bp.delete("/<int:product_id>")
@jwt_required
def delete_product(product_id):
    ProductService.delete(g.current_user, product_id)
    return ok(None, message="商品已删除")


@product_bp.post("/<int:product_id>/view")
def report_view(product_id):
    from flask import request

    auth = request.headers.get("Authorization", "")
    from backend.middleware.auth_guard import _load_user_from_token

    user_key = "anon"
    if auth.startswith("Bearer "):
        try:
            user_key = f"u{_load_user_from_token().id}"
        except Exception:
            user_key = "anon"
    return ok(ProductService.report_view(product_id, user_key))


@product_bp.post("/<int:product_id>/favorite")
@jwt_required
def add_favorite(product_id):
    FavoriteService.add(g.current_user, product_id)
    return ok(None, message="收藏成功")


@product_bp.delete("/<int:product_id>/favorite")
@jwt_required
def remove_favorite(product_id):
    FavoriteService.remove(g.current_user, product_id)
    return ok(None, message="已取消收藏")


@upload_bp.post("/image")
@jwt_required
def upload_image():
    from backend.utils.uploader import save_image

    file = request.files.get("file")
    url = save_image(file)
    return ok({"url": url})