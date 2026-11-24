from pathlib import Path

from flask import Flask, jsonify, send_from_directory
from sqlalchemy import event, inspect, text

from backend.config import Config
from backend.extensions import db


def _register_blueprints(app):
    from backend.api.admin_api import admin_bp
    from backend.api.auth_api import auth_bp
    from backend.api.chat_api import chat_bp
    from backend.api.credit_api import credit_bp
    from backend.api.favorite_api import favorite_bp
    from backend.api.notification_api import notification_bp
    from backend.api.order_api import order_bp
    from backend.api.product_api import product_bp, upload_bp
    from backend.api.report_api import report_bp
    from backend.api.user_api import user_bp
    from backend.api.wallet_api import wallet_bp
    from backend.api.wtb_api import wtb_bp

    for bp in (
        auth_bp, user_bp, product_bp, upload_bp, favorite_bp, order_bp,
        chat_bp, notification_bp, credit_bp, wtb_bp, wallet_bp, report_bp, admin_bp,
    ):
        app.register_blueprint(bp)


def _seed_admin(app):
    from backend.models.user import User

    exists = User.query.filter_by(student_id=app.config["ADMIN_SEED_STUDENT_ID"]).first()
    if exists:
        return
    admin = User(
        student_id=app.config["ADMIN_SEED_STUDENT_ID"],
        email=app.config["ADMIN_SEED_EMAIL"],
        nickname="系统管理员",
        role="admin",
        status="active",
        credit_score=app.config["INIT_CREDIT_SCORE"],
        balance=0,
    )
    admin.set_password(app.config["ADMIN_SEED_PASSWORD"])
    db.session.add(admin)
    db.session.commit()
    app.logger.info("seed admin account created: %s", app.config["ADMIN_SEED_STUDENT_ID"])


def _apply_light_migrations(app):
    migrations = {
        "orders": (
            ("buyer_deleted", "INTEGER NOT NULL DEFAULT 0"),
            ("seller_deleted", "INTEGER NOT NULL DEFAULT 0"),
        ),
        "conversations": (
            ("user1_cleared_id", "INTEGER NOT NULL DEFAULT 0"),
            ("user2_cleared_id", "INTEGER NOT NULL DEFAULT 0"),
        ),
    }
    inspector = inspect(db.engine)
    tables = set(inspector.get_table_names())
    changed = False
    for table, columns in migrations.items():
        if table not in tables:
            continue
        existing = {c["name"] for c in inspector.get_columns(table)}
        for name, ddl in columns:
            if name not in existing:
                db.session.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))
                changed = True

    if changed:
        db.session.commit()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    Path(app.config["UPLOAD_DIR"]).mkdir(parents=True, exist_ok=True)

    db.init_app(app)

    from backend.middleware.error_handler import register_error_handlers

    register_error_handlers(app)
    _register_blueprints(app)

    @app.get("/api/health")
    def health():
        return jsonify({"code": 0, "message": "ok", "data": {"status": "up"}})

    @app.route("/uploads/<path:filename>")
    def uploads(filename):
        return send_from_directory(app.config["UPLOAD_DIR"], filename)

    with app.app_context():
        @event.listens_for(db.engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA busy_timeout=5000")
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        import backend.models  # noqa: F401

        db.create_all()
        _apply_light_migrations(app)
        _seed_admin(app)

    return app