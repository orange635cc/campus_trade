from flask import Blueprint, g, request

from backend.middleware.auth_guard import jwt_required
from backend.services.favorite_service import FavoriteService
from backend.utils.api_response import ok

favorite_bp = Blueprint("favorite", __name__, url_prefix="/api/favorites")


@favorite_bp.get("")
@jwt_required
def list_favorites():
    page = max(1, int(request.args.get("page", 1) or 1))
    page_size = min(50, max(1, int(request.args.get("page_size", 12) or 12)))
    return ok(FavoriteService.list_favorites(g.current_user, page, page_size))