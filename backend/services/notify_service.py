from backend.extensions import db
from backend.models.chat import Notification


class NotifyService:
    @staticmethod
    def send(user_id, ntype, title, content, ref_type=None, ref_id=None):
        db.session.add(
            Notification(
                user_id=user_id,
                type=ntype,
                title=title,
                content=content,
                ref_type=ref_type,
                ref_id=ref_id,
            )
        )

    @staticmethod
    def send_order(user_id, title, content, order_id):
        NotifyService.send(user_id, "order", title, content, ref_type="order", ref_id=order_id)

    @staticmethod
    def send_wtb(user_id, title, content, wtb_id):
        NotifyService.send(user_id, "wtb", title, content, ref_type="wtb", ref_id=wtb_id)

    @staticmethod
    def send_credit(user_id, title, content):
        NotifyService.send(user_id, "credit", title, content)

    @staticmethod
    def send_arbitration(user_id, title, content, order_id):
        NotifyService.send(user_id, "arbitration", title, content, ref_type="order", ref_id=order_id)

    @staticmethod
    def send_admin(user_id, title, content):
        NotifyService.send(user_id, "admin", title, content)