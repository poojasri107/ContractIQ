"""
routes/contract_routes.py
----------------------------
Upload a PDF, extract its text, run the AI analysis (summary, risk,
important/missing clauses, negotiation suggestions, trust score),
and expose history / detail endpoints.
"""

import os
import json
import uuid
from flask import Blueprint, request, jsonify, g, current_app

from models.contract import (
    create_contract,
    get_contract_by_id,
    list_contracts_for_user,
    update_contract_status,
    delete_contract,
)
from models.analysis import create_analysis, get_latest_analysis
from services.pdf_service import extract_text_from_pdf
from services.groq_service import analyze_contract
from services.trust_score_service import calculate_trust_score, trust_score_label
from utils.auth_utils import token_required

contract_bp = Blueprint("contracts", __name__, url_prefix="/api/contracts")

ALLOWED_EXTENSIONS = {"pdf"}


def _allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _parse_json_field(value):
    if value is None:
        return None
    if isinstance(value, (list, dict)):
        return value
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return value


def _serialize_analysis(row):
    if not row:
        return None
    return {
        "id": row["id"],
        "summary": row["summary"],
        "contract_type": row["contract_type"],
        "key_parties": _parse_json_field(row["key_parties"]),
        "risk_level": row["risk_level"],
        "risk_reason": row["risk_reason"],
        "important_clauses": _parse_json_field(row["important_clauses"]),
        "missing_clauses": _parse_json_field(row["missing_clauses"]),
        "negotiation_suggestions": _parse_json_field(row["negotiation_suggestions"]),
        "fairness_score": row["fairness_score"],
        "completeness_score": row["completeness_score"],
        "trust_score": row["trust_score"],
        "trust_label": trust_score_label(row["trust_score"])[0] if row["trust_score"] is not None else None,
        "trust_color": trust_score_label(row["trust_score"])[1] if row["trust_score"] is not None else None,
        "trust_reasons": _parse_json_field(row["trust_reasons"]),
        "trust_suggestions": _parse_json_field(row["trust_suggestions"]),
        "created_at": str(row["created_at"]),
    }


@contract_bp.route("/upload", methods=["POST"])
@token_required
def upload_contract():
    if "file" not in request.files:
        return jsonify({"success": False, "message": "No file part named 'file' in the request."}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"success": False, "message": "No file selected."}), 400

    if not _allowed_file(file.filename):
        return jsonify({"success": False, "message": "Only PDF files are supported."}), 400

    upload_folder = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_folder, exist_ok=True)

    stored_filename = f"{uuid.uuid4().hex}.pdf"
    file_path = os.path.join(upload_folder, stored_filename)
    file.save(file_path)

    try:
        extracted_text, page_count = extract_text_from_pdf(file_path)
    except Exception as exc:
        os.remove(file_path) if os.path.exists(file_path) else None
        return jsonify({"success": False, "message": f"Could not read PDF: {str(exc)}"}), 422

    contract_id = create_contract(
        user_id=g.user_id,
        original_filename=file.filename,
        stored_filename=stored_filename,
        file_path=file_path,
        extracted_text=extracted_text,
        page_count=page_count,
    )

    return jsonify({
        "success": True,
        "message": "Contract uploaded and text extracted successfully.",
        "contract": {
            "id": contract_id,
            "original_filename": file.filename,
            "page_count": page_count,
        },
    }), 201


@contract_bp.route("/<int:contract_id>/analyze", methods=["POST"])
@token_required
def analyze(contract_id):
    contract = get_contract_by_id(contract_id, g.user_id)
    if not contract:
        return jsonify({"success": False, "message": "Contract not found."}), 404

    try:
        result = analyze_contract(contract["extracted_text"])
    except Exception as exc:
        print("EXACT AI ERROR:", repr(exc))
        update_contract_status(contract_id, "failed")
        return jsonify({"success": False, "message": f"AI analysis failed: {str(exc)}"}), 502

    trust_score, trust_reasons, trust_suggestions = calculate_trust_score(result)

    analysis_data = {
        "summary": result["summary"],
        "contract_type": result["contract_type"],
        "key_parties_json": json.dumps(result["key_parties"]),
        "risk_level": result["risk_level"],
        "risk_reason": result["risk_reason"],
        "important_clauses_json": json.dumps(result["important_clauses"]),
        "missing_clauses_json": json.dumps(result["missing_clauses"]),
        "negotiation_suggestions_json": json.dumps(result["negotiation_suggestions"]),
        "fairness_score": result["fairness_score"],
        "completeness_score": result["completeness_score"],
        "trust_score": trust_score,
        "trust_reasons_json": json.dumps(trust_reasons),
        "trust_suggestions_json": json.dumps(trust_suggestions),
    }

    create_analysis(contract_id, analysis_data)
    update_contract_status(contract_id, "analyzed")

    analysis_row = get_latest_analysis(contract_id)

    return jsonify({
        "success": True,
        "message": "Analysis completed successfully.",
        "analysis": _serialize_analysis(analysis_row),
    }), 200


@contract_bp.route("", methods=["GET"])
@token_required
def list_contracts():
    contracts = list_contracts_for_user(g.user_id)
    for c in contracts:
        c["upload_date"] = str(c["upload_date"])
    return jsonify({"success": True, "contracts": contracts}), 200


@contract_bp.route("/<int:contract_id>", methods=["GET"])
@token_required
def get_contract_detail(contract_id):
    contract = get_contract_by_id(contract_id, g.user_id)
    if not contract:
        return jsonify({"success": False, "message": "Contract not found."}), 404

    analysis_row = get_latest_analysis(contract_id)

    return jsonify({
        "success": True,
        "contract": {
            "id": contract["id"],
            "original_filename": contract["original_filename"],
            "upload_date": str(contract["upload_date"]),
            "status": contract["status"],
            "page_count": contract["page_count"],
            "extracted_text_preview": (contract["extracted_text"] or "")[:2000],
        },
        "analysis": _serialize_analysis(analysis_row),
    }), 200


@contract_bp.route("/<int:contract_id>", methods=["DELETE"])
@token_required
def remove_contract(contract_id):
    contract = get_contract_by_id(contract_id, g.user_id)
    if not contract:
        return jsonify({"success": False, "message": "Contract not found."}), 404

    if contract["file_path"] and os.path.exists(contract["file_path"]):
        os.remove(contract["file_path"])

    delete_contract(contract_id, g.user_id)
    return jsonify({"success": True, "message": "Contract deleted."}), 200
