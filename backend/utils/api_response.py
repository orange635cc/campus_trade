from flask import jsonify


class ErrorCode:
    SUCCESS = 0
    PARAM_MISSING = 1001
    PARAM_INVALID = 1002
    CONTENT_BLOCKED = 1003
    UNAUTHORIZED = 2001
    PASSWORD_WRONG = 2002
    ACCOUNT_LOCKED = 2003
    ACCOUNT_BANNED = 2004
    FORBIDDEN = 2005
    SELF_OPERATION = 2006
    STUDENT_ID_TAKEN = 3001
    EMAIL_TAKEN = 3002
    NICKNAME_INVALID = 3003
    PASSWORD_WEAK = 3004
    PRODUCT_NOT_FOUND = 4001
    PRODUCT_NOT_ON_SALE = 4002
    PRODUCT_IN_TRADE = 4003
    CREDIT_TOO_LOW_PUBLISH = 4004
    IMAGE_INVALID = 4005
    ORDER_NOT_FOUND = 5001
    INVALID_STATE_TRANSITION = 5002
    INSUFFICIENT_BALANCE = 5003
    ORDER_ACCESS_DENIED = 5004
    REVIEW_WINDOW_CLOSED = 5005
    DUPLICATE_REVIEW = 5006
    CONVERSATION_NOT_FOUND = 6001
    NOT_CONVERSATION_MEMBER = 6002
    MESSAGE_LENGTH_INVALID = 6003
    PEER_UNAVAILABLE = 6004
    CREDIT_TOO_LOW_CHAT = 6005
    WTB_NOT_FOUND = 7001
    WTB_ENDED = 7002
    DUPLICATE_RESPONSE = 7003
    BUDGET_RANGE_INVALID = 7004
    ADMIN_OPERATION_INVALID = 8001
    ARBITRATION_ABNORMAL = 8002
    ALREADY_RESOLVED = 8003

    ACCOUNT_DEACTIVATED = 2007
    ACCOUNT_HAS_ACTIVE_ORDERS = 3005


class BizError(Exception):
    def __init__(self, code, message, data=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.data = data


def ok(data=None, message="ok"):
    return jsonify({"code": 0, "message": message, "data": data})


def fail(code, message, data=None, http_status=200):
    return jsonify({"code": code, "message": message, "data": data}), http_status