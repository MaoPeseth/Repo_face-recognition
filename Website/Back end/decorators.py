"""
Custom Decorators for Flask routes
"""

from functools import wraps
from flask import session, jsonify
import sys


def login_required(f):
    """
    Decorator to check if user is logged in (has a user in session)
    Returns 401 Unauthorized if not logged in
    
    Usage:
        @auth_bp.route("/protected", methods=["GET"])
        @login_required
        def protected_route():
            return jsonify({"message": "You are logged in"})
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Debug: Check what's in the session
        print(f"[DEBUG] Checking login - session keys: {list(session.keys())}", file=sys.stderr)
        print(f"[DEBUG] 'user' in session: {'user' in session}", file=sys.stderr)
        
        if "user" not in session:
            print(f"[DEBUG] Access denied - no user in session", file=sys.stderr)
            return jsonify(success=False, message="Unauthorized - please log in first"), 401
        
        print(f"[DEBUG] Access granted for user: {session.get('user', {}).get('phoneNumber')}", file=sys.stderr)
        return f(*args, **kwargs)
    return decorated_function
