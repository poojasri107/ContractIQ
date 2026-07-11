"""
routes/auth_routes.py
------------------------
Registration, login, and "who am I" endpoints.
"""

import re
from flask import Blueprint, request, jsonify, g
from werkzeug.security import generate_password_hash, check_password_hash

from models.user import create_user, get_user_by_email, get_user_by_id
from utils.auth_utils import generate_token, token_required

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not name or not email or not password:
        return jsonify({"success": False, "message": "Name, email and password are required."}), 400

    if not EMAIL_REGEX.match(email):
        return jsonify({"success": False, "message": "Please provide a valid email address."}), 400

    if len(password) < 6:
        return jsonify({"success": False, "message": "Password must be at least 6 characters long."}), 400

    if get_user_by_email(email):
        return jsonify({"success": False, "message": "An account with this email already exists."}), 409

    password_hash = generate_password_hash(password)
    user_id = create_user(name, email, password_hash)
    token = generate_token(user_id, email)

    return jsonify({
        "success": True,
        "message": "Account created successfully.",
        "token": token,
        "user": {"id": user_id, "name": name, "email": email},
    }), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"success": False, "message": "Email and password are required."}), 400

    user = get_user_by_email(email)
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"success": False, "message": "Invalid email or password."}), 401

    token = generate_token(user["id"], user["email"])

    return jsonify({
        "success": True,
        "message": "Login successful.",
        "token": token,
        "user": {"id": user["id"], "name": user["name"], "email": user["email"]},
    }), 200


@auth_bp.route("/me", methods=["GET"])
@token_required
def me():
    user = get_user_by_id(g.user_id)
    if not user:
        return jsonify({"success": False, "message": "User not found."}), 404
    return jsonify({"success": True, "user": user}), 200
