"""
utils/auth_utils.py
--------------------
JWT token creation / verification and a decorator to protect routes.
"""

from functools import wraps
from datetime import datetime, timedelta, timezone

import jwt
from flask import request, jsonify, g

from config import Config


def generate_token(user_id, email):
    """Create a signed JWT for the given user."""
    payload = {
        "user_id": user_id,
        "email": email,
        "exp": datetime.now(timezone.utc) + timedelta(hours=Config.JWT_EXPIRY_HOURS),
        "iat": datetime.now(timezone.utc),
    }
    token = jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm="HS256")
    return token


def decode_token(token):
    """Decode a JWT. Raises jwt exceptions on failure."""
    return jwt.decode(token, Config.JWT_SECRET_KEY, algorithms=["HS256"])


def token_required(f):
    """Decorator that protects a route and injects g.user_id / g.user_email."""

    @wraps(f)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        token = None
        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1].strip()

        if not token:
            return jsonify({"success": False, "message": "Authentication token is missing."}), 401

        try:
            data = decode_token(token)
            g.user_id = data["user_id"]
            g.user_email = data["email"]
        except jwt.ExpiredSignatureError:
            return jsonify({"success": False, "message": "Session expired. Please log in again."}), 401
        except jwt.InvalidTokenError:
            return jsonify({"success": False, "message": "Invalid authentication token."}), 401

        return f(*args, **kwargs)

    return wrapper
