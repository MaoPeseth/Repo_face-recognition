"""
routes/auth.py
Login, logout, current user, and user management routes.

Endpoints:
  POST /api/login           — verify phone + password + role → set session
  POST /api/logout          — clear session
  GET  /api/me              — return current logged-in user info
  GET  /api/me/photo        — serve profile picture bytes
  POST /api/me/photo        — upload / replace profile picture
  POST /api/auth/register   — create new user (header only, multipart or JSON)
  GET  /api/users           — list all users (header only)
  GET  /api/users/<id>/photo — serve any user's photo (header only)
  PUT  /api/users/<id>      — edit user details + optional photo (header only)
  DELETE /api/users/<id>    — delete user (header only, cannot delete self)

Add to app.py:
  from routes.auth import auth_bp
  app.register_blueprint(auth_bp)
"""

from flask import Blueprint, request, jsonify, session, Response
from flask_login import login_user, logout_user, login_required, current_user
from postgreSQL.models import User

auth_bp = Blueprint("auth", __name__, url_prefix="/api")

# ── POST /api/login ───────────────────────────────────────────────────────────
@auth_bp.route("/login", methods=["POST"])
def login():
    """
    Verify credentials and start a session.

    Expected JSON:
    {
        "phoneNumber": "0123456789",
        "password":    "yourpassword",
        "role":        "lecturer"   ← optional, validates role matches
    }
    """
    try:
        data        = request.get_json(force=True)
        phone       = data.get("phoneNumber", "").strip()
        password    = data.get("password",    "").strip()
        role        = data.get("role",        "").strip()

        if not phone or not password:
            return jsonify(
                success=False,
                message="Phone number and password are required"
            ), 400

        # Find user by phone number
        user = User.query.filter_by(phoneNumber=phone).first()

        if not user:
            return jsonify(
                success=False,
                message="No account found with that phone number"
            ), 401

        # Check password
        if not user.check_password(password):
            return jsonify(
                success=False,
                message="Incorrect password. Please try again."
            ), 401

        # Check role matches if provided
        if role and user.role != role:
            return jsonify(
                success=False,
                message=f"This account is registered as '{user.role}', not '{role}'."
            ), 403

        # Log in with Flask-Login
        login_user(user, remember=data.get("remember", False))

        return jsonify(
            success=True,
            message=f"Welcome back, {user.name}!",
            user={
                "id":          user.id,
                "name":        user.name,
                "role":        user.role,
                "email":       user.email,
                "phoneNumber": user.phoneNumber,
            }
        )

    except Exception as e:
        import traceback; traceback.print_exc()
        return jsonify(success=False, message=f"Server error: {str(e)}"), 500


# ── POST /api/logout ──────────────────────────────────────────────────────────
@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """Clear the session and log out."""
    logout_user()
    return jsonify(success=True, message="Logged out successfully")


# ── GET /api/me ───────────────────────────────────────────────────────────────
@auth_bp.route("/me", methods=["GET"])
@login_required
def me():
    """
    Return current logged-in user info.
    Called by dashboard.html, monitoring.html, etc. to display user name.
    Returns 401 if not logged in (triggers redirect to login page).
    """
    return jsonify(
        success=True,
        user={
            "id":          current_user.id,
            "name":        current_user.name,
            "role":        current_user.role,
            "email":       current_user.email,
            "phoneNumber": current_user.phoneNumber,
            "picture_url": "/api/me/photo" if current_user.picture else None,
        }
    )


# ── GET /api/me/photo ─────────────────────────────────────────────────────────
@auth_bp.route("/me/photo", methods=["GET"])
@login_required
def me_photo():
    if not current_user.picture:
        return jsonify(success=False, message="No photo"), 404
    return Response(
        current_user.picture,
        mimetype=current_user.picture_mime or "image/jpeg",
        headers={"Content-Length": str(len(current_user.picture)),
                 "Cache-Control": "no-cache"},
    )


# ── POST /api/me/photo ────────────────────────────────────────────────────────
@auth_bp.route("/me/photo", methods=["POST"])
@login_required
def upload_me_photo():
    MAX_BYTES = 5 * 1024 * 1024
    ALLOWED   = {"image/jpeg", "image/png", "image/webp"}

    pic = request.files.get("picture")
    if not pic:
        return jsonify(success=False, message="No file in 'picture' field"), 400

    mime = pic.mimetype or "image/jpeg"
    if mime not in ALLOWED:
        return jsonify(success=False, message="Only JPEG, PNG, or WebP allowed"), 400

    data = pic.read()
    if len(data) > MAX_BYTES:
        return jsonify(success=False, message="File too large (max 5 MB)"), 413

    from extensions import db
    current_user.picture      = data
    current_user.picture_mime = mime
    db.session.commit()
    return jsonify(success=True, message="Photo updated", picture_url="/api/me/photo")


_ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp"}
_MAX_PHOTO    = 5 * 1024 * 1024


def _read_picture(pic_file):
    """Return (bytes, mime) or (None, None) if no file supplied."""
    if not pic_file:
        return None, None
    mime = pic_file.mimetype or "image/jpeg"
    if mime not in _ALLOWED_MIME:
        raise ValueError("Only JPEG, PNG, or WebP allowed")
    data = pic_file.read()
    if len(data) > _MAX_PHOTO:
        raise ValueError("Photo too large (max 5 MB)")
    return data, mime


def _user_dict(u):
    return {
        "id":          u.id,
        "name":        u.name,
        "role":        u.role,
        "email":       u.email,
        "phoneNumber": u.phoneNumber,
        "picture_url": f"/api/users/{u.id}/photo" if u.picture else None,
        "created_at":  u.created_at.isoformat() if u.created_at else None,
    }


# ── POST /api/auth/register ───────────────────────────────────────────────────
@auth_bp.route("/auth/register", methods=["POST"])
@login_required
def register():
    """Create a new user (header only). Accepts multipart/form-data or JSON."""
    try:
        if current_user.role != "header":
            return jsonify(success=False, message="Only department head can register new users"), 403

        is_form = request.content_type and "multipart" in request.content_type
        if is_form:
            name     = (request.form.get("name",        "") or "").strip()
            phone    = (request.form.get("phoneNumber", "") or "").strip()
            email    = (request.form.get("email",       "") or "").strip()
            password = (request.form.get("password",    "") or "").strip()
            role     = (request.form.get("role",        "lecturer") or "lecturer").strip()
            pic_bytes, pic_mime = _read_picture(request.files.get("picture"))
        else:
            data     = request.get_json(force=True)
            name     = (data.get("name",        "") or "").strip()
            phone    = (data.get("phoneNumber", "") or "").strip()
            email    = (data.get("email",       "") or "").strip()
            password = (data.get("password",    "") or "").strip()
            role     = (data.get("role",        "lecturer") or "lecturer").strip()
            pic_bytes, pic_mime = None, None

        if not all([name, phone, email, password]):
            return jsonify(success=False, message="Name, phone, email and password are required"), 400

        if User.query.filter_by(phoneNumber=phone).first():
            return jsonify(success=False, message="Phone number already registered"), 409
        if User.query.filter_by(email=email).first():
            return jsonify(success=False, message="Email already registered"), 409

        from extensions import db
        user = User(name=name, phoneNumber=phone, email=email, role=role,
                    picture=pic_bytes, picture_mime=pic_mime)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        return jsonify(success=True, message=f"{name} registered successfully",
                       user=_user_dict(user)), 201

    except ValueError as ve:
        return jsonify(success=False, message=str(ve)), 400
    except Exception as e:
        import traceback; traceback.print_exc()
        return jsonify(success=False, message=f"Server error: {str(e)}"), 500


# ── GET /api/users ────────────────────────────────────────────────────────────
@auth_bp.route("/users", methods=["GET"])
@login_required
def list_users():
    """Return all users sorted by name (header only)."""
    if current_user.role != "header":
        return jsonify(success=False, message="Forbidden"), 403
    users = User.query.order_by(User.name).all()
    return jsonify(success=True, users=[_user_dict(u) for u in users])


# ── GET /api/users/<id>/photo ─────────────────────────────────────────────────
@auth_bp.route("/users/<int:user_id>/photo", methods=["GET"])
@login_required
def user_photo(user_id):
    """Serve any user's profile photo."""
    u = db_get_user(user_id)
    if not u or not u.picture:
        return jsonify(success=False, message="No photo"), 404
    return Response(
        u.picture,
        mimetype=u.picture_mime or "image/jpeg",
        headers={"Content-Length": str(len(u.picture)), "Cache-Control": "no-cache"},
    )


def db_get_user(user_id):
    from extensions import db as _db
    return _db.session.get(User, user_id)


# ── PUT /api/users/<id> ───────────────────────────────────────────────────────
@auth_bp.route("/users/<int:user_id>", methods=["PUT"])
@login_required
def update_user(user_id):
    """Edit user details and/or photo (header only)."""
    if current_user.role != "header":
        return jsonify(success=False, message="Forbidden"), 403

    u = db_get_user(user_id)
    if not u:
        return jsonify(success=False, message="User not found"), 404

    try:
        is_form = request.content_type and "multipart" in request.content_type
        if is_form:
            name     = (request.form.get("name")        or "").strip() or u.name
            phone    = (request.form.get("phoneNumber") or "").strip() or u.phoneNumber
            email    = (request.form.get("email")       or "").strip() or u.email
            role     = (request.form.get("role")        or "").strip() or u.role
            password = (request.form.get("password")    or "").strip()
            pic_bytes, pic_mime = _read_picture(request.files.get("picture"))
        else:
            data     = request.get_json(force=True)
            name     = (data.get("name")        or "").strip() or u.name
            phone    = (data.get("phoneNumber") or "").strip() or u.phoneNumber
            email    = (data.get("email")       or "").strip() or u.email
            role     = (data.get("role")        or "").strip() or u.role
            password = (data.get("password")    or "").strip()
            pic_bytes, pic_mime = None, None

        # Unique checks (skip if unchanged)
        if phone != u.phoneNumber and User.query.filter_by(phoneNumber=phone).first():
            return jsonify(success=False, message="Phone number already in use"), 409
        if email != u.email and User.query.filter_by(email=email).first():
            return jsonify(success=False, message="Email already in use"), 409

        from extensions import db
        u.name = name; u.phoneNumber = phone; u.email = email; u.role = role
        if password:
            u.set_password(password)
        if pic_bytes:
            u.picture = pic_bytes; u.picture_mime = pic_mime
        db.session.commit()
        return jsonify(success=True, message="User updated", user=_user_dict(u))

    except ValueError as ve:
        return jsonify(success=False, message=str(ve)), 400
    except Exception as e:
        import traceback; traceback.print_exc()
        return jsonify(success=False, message=f"Server error: {str(e)}"), 500


# ── DELETE /api/users/<id> ────────────────────────────────────────────────────
@auth_bp.route("/users/<int:user_id>", methods=["DELETE"])
@login_required
def delete_user(user_id):
    """Delete a user (header only, cannot delete self)."""
    if current_user.role != "header":
        return jsonify(success=False, message="Forbidden"), 403
    if current_user.id == user_id:
        return jsonify(success=False, message="Cannot delete your own account"), 400

    u = db_get_user(user_id)
    if not u:
        return jsonify(success=False, message="User not found"), 404

    from extensions import db
    db.session.delete(u)
    db.session.commit()
    return jsonify(success=True, message=f"{u.name} deleted")

