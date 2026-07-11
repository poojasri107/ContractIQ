"""
routes/chat_routes.py
------------------------
AI chat scoped strictly to a single uploaded contract.
"""

from flask import Blueprint, request, jsonify, g

from models.contract import get_contract_by_id
from models.chat import add_message, get_messages
from services.groq_service import chat_about_contract
from utils.auth_utils import token_required

chat_bp = Blueprint("chat", __name__, url_prefix="/api/contracts")


@chat_bp.route("/<int:contract_id>/chat", methods=["GET"])
@token_required
def get_chat_history(contract_id):
    contract = get_contract_by_id(contract_id, g.user_id)
    if not contract:
        return jsonify({"success": False, "message": "Contract not found."}), 404

    messages = get_messages(contract_id, g.user_id)
    for m in messages:
        m["created_at"] = str(m["created_at"])

    return jsonify({"success": True, "messages": messages}), 200


@chat_bp.route("/<int:contract_id>/chat", methods=["POST"])
@token_required
def post_chat_message(contract_id):
    contract = get_contract_by_id(contract_id, g.user_id)
    if not contract:
        return jsonify({"success": False, "message": "Contract not found."}), 404

    data = request.get_json(silent=True) or {}
    user_message = (data.get("message") or "").strip()

    if not user_message:
        return jsonify({"success": False, "message": "Message cannot be empty."}), 400

    history = get_messages(contract_id, g.user_id)

    try:
        ai_reply = chat_about_contract(contract["extracted_text"], history, user_message)
    except Exception as exc:
        return jsonify({"success": False, "message": f"AI chat failed: {str(exc)}"}), 502

    add_message(contract_id, g.user_id, "user", user_message)
    add_message(contract_id, g.user_id, "assistant", ai_reply)

    return jsonify({
        "success": True,
        "reply": ai_reply,
    }), 200
