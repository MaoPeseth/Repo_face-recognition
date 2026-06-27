"""
Flask Application Factory
Face Recognition System (PostgreSQL + Redis + InsightFace)
"""

from flask import Flask, send_from_directory, jsonify, request, redirect
from flask_login import LoginManager
from sqlalchemy import text
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Extensions
from extensions import db, migrate, init_redis, get_redis
from config import config

# Models
from postgreSQL.models import FaceEmbedding, User, Student

# Blueprints
from routes import auth_bp, students_bp, camera_bp, scheduling_bp, attendance_bp, stream_bp
from routes.embedding import embedding_bp

# Redis HNSW Index
from redis_cache.redis_db import create_hnsw_index
from postgreSQL.embedding_store import backfill_postgres_from_redis, rebuild_redis_from_postgres

# Scheduler Daemon
from scheduler import init_scheduler, shutdown_scheduler

# ── Flask-Login instance (created once, shared across app) ──
login_manager = LoginManager()


# ==========================================================
# APPLICATION FACTORY
# ==========================================================
def create_app(config_name="development"):

    app = Flask(
        __name__,
        static_folder=os.getenv("FRONTEND_PATH", "../Front end"),
        static_url_path=""
    )

    # ======================================================
    # 1. CONFIG
    # ======================================================
    app.config.from_object(config)
    app.secret_key = app.config["SECRET_KEY"]

    # ======================================================
    # 2. INIT EXTENSIONS
    # ======================================================
    db.init_app(app)
    migrate.init_app(app, db)

    init_redis(
        host=app.config["REDIS_HOST"],
        port=app.config["REDIS_PORT"]
    )

    # ── Flask-Login setup ──────────────────────────────────
    login_manager.init_app(app)
    login_manager.login_view    = "/"      # redirect here if not logged in
    login_manager.login_message = None     # suppress default flash message

    @login_manager.user_loader
    def load_user(user_id):
        """Tell Flask-Login how to reload a user from the session."""
        return User.query.get(int(user_id))

    @login_manager.unauthorized_handler
    def unauthorized():
        """
        Return JSON 401 for API routes.
        Redirect to login page for browser routes.
        """
        if request.path.startswith("/api/"):
            return jsonify(success=False, message="login required"), 401
        return redirect("/")

    # ======================================================
    # 3. APP CONTEXT SETUP
    # ======================================================
    with app.app_context():

        # Create DB tables
        db.create_all()

        # Create default users
        init_default_users()

        # InsightFace runs on edge PC only — not loaded on cloud
        app.face_model = None
        print("[INFO] InsightFace runs on edge only — not loaded on cloud")

        # Initialize Redis HNSW index
        try:
            create_hnsw_index()
            print("[OK] Redis HNSW index ready")
        except Exception as e:
            print(f"[WARN] Redis index issue: {e}")

        # Redis is a cache. Rebuild it from persisted PostgreSQL embeddings
        # whenever Flask starts so restarts do not hide registered faces.
        try:
            imported = backfill_postgres_from_redis()
            if imported:
                print(f"[OK] Redis-only embeddings imported to PostgreSQL: {imported}")
            restored = rebuild_redis_from_postgres()
            print(f"[OK] Redis embeddings restored from PostgreSQL: {restored}")
        except Exception as e:
            print(f"[WARN] Redis embedding restore failed: {e}")

        # Test Redis connection
        try:
            r = get_redis()
            r.ping()
            print("[OK] Redis connected")
        except Exception as e:
            print(f"[ERROR] Redis connection failed: {e}")

    # ======================================================
    # 4. SCHEDULER DAEMON
    # ======================================================
    init_scheduler(app)

    import atexit
    atexit.register(shutdown_scheduler)

    # ======================================================
    # 5. REGISTER BLUEPRINTS
    # ======================================================
    app.register_blueprint(auth_bp)
    app.register_blueprint(students_bp)
    app.register_blueprint(camera_bp)
    app.register_blueprint(embedding_bp)
    app.register_blueprint(scheduling_bp)
    app.register_blueprint(attendance_bp)
    app.register_blueprint(stream_bp)

    # ======================================================
    # 6. STATIC ROUTES (FRONTEND)
    # ======================================================
    @app.route("/")
    def index():
        return send_from_directory(app.static_folder, "index.html")

    @app.route("/<path:filename>")
    def serve_static(filename):
        return send_from_directory(app.static_folder, filename)

    # ======================================================
    # 7. ERROR HANDLERS
    # ======================================================
    @app.errorhandler(404)
    def not_found(e):
        return jsonify(success=False, message="Not Found"), 404

    @app.errorhandler(500)
    def server_error(e):
        return jsonify(success=False, message="Internal Server Error"), 500

    # ======================================================
    # 8. DAEMON STATUS
    # ======================================================
    @app.route("/api/daemon/status")
    def daemon_status():
        from scheduler import get_active_workers
        workers = get_active_workers()
        return jsonify(
            success=True,
            active_rooms=len(workers),
            workers=list(workers.values())
        )

    # ======================================================
    # 9. HEALTH CHECK
    # ======================================================
    @app.route("/health")
    def health():
        status = {
            "status":     "healthy",
            "database":   "unknown",
            "redis":      "unknown",
            "face_model": "edge_only"
        }

        try:
            db.session.execute(text("SELECT 1"))
            status["database"] = "connected"
        except Exception as e:
            status["database"] = str(e)
            status["status"]   = "degraded"

        try:
            r = get_redis()
            r.ping()
            status["redis"] = "connected"
        except Exception as e:
            status["redis"] = str(e)
            status["status"] = "degraded"

        return jsonify(status), 200 if status["status"] == "healthy" else 503

    return app


# ==========================================================
# DEFAULT USERS
# ==========================================================
def init_default_users():
    """
    Create default users on first run.
    Passwords loaded from .env — never hardcoded.

    Add to your .env:
        DEFAULT_LECTURER_PASS=yourpassword
        DEFAULT_HEADER_PASS=yourpassword
        DEFAULT_LECTURER2_PASS=yourpassword
    """
    if User.query.first():
        return

    users = [
        {
            "phoneNumber": "0123456789",
            "password":    os.getenv("DEFAULT_LECTURER_PASS", "changeme_lecturer1"),
            "role":        "lecturer",
            "name":        "John Doe",
            "email":       "john@example.com",
        },
        {
            "phoneNumber": "0987654321",
            "password":    os.getenv("DEFAULT_HEADER_PASS", "changeme_header"),
            "role":        "header",
            "name":        "Lecturer Ratha",
            "email":       "ratha@example.com",
        },
        {
            "phoneNumber": "0555555555",
            "password":    os.getenv("DEFAULT_LECTURER2_PASS", "changeme_lecturer2"),
            "role":        "lecturer",
            "name":        "Mike Johnson",
            "email":       "mike@example.com",
        },
    ]

    for u in users:
        user = User(
            phoneNumber = u["phoneNumber"],
            role        = u["role"],
            name        = u["name"],
            email       = u["email"]
        )
        user.set_password(u["password"])
        db.session.add(user)

    db.session.commit()
    print("[OK] Default users created")


# ==========================================================
# RUN SERVER
# ==========================================================
if __name__ == "__main__":
    app = create_app()
    app.run(
        host  = "0.0.0.0",
        port  = 5000,
        debug = app.config.get("DEBUG", True)
    )
