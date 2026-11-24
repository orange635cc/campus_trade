import traceback

from flask import current_app, jsonify
from sqlalchemy.exc import SQLAlchemyError

from backend.utils.api_response import BizError
from backend.utils.validator import ValidationError


def register_error_handlers(app):
    @app.errorhandler(BizError)
    def handle_biz_error(e):
        return jsonify({"code": e.code, "message": e.message, "data": e.data}), 200

    @app.errorhandler(ValidationError)
    def handle_validation_error(e):
        return jsonify({
            "code": 1002,
            "message": e.message,
            "data": {"errors": e.to_dict()},
        }), 200

    @app.errorhandler(404)
    def handle_404(e):
        return jsonify({"code": 1001, "message": "接口不存在", "data": None}), 404

    @app.errorhandler(405)
    def handle_405(e):
        return jsonify({"code": 1001, "message": "请求方法不支持", "data": None}), 405

    @app.errorhandler(Exception)
    def handle_unexpected(e):
        if isinstance(e, SQLAlchemyError):
            from backend.extensions import db
            db.session.rollback()
        current_app.logger.error("unhandled error: %s\n%s", str(e), traceback.format_exc())
        return jsonify({"code": 9999, "message": "服务器开小差了，请稍后重试", "data": None}), 500