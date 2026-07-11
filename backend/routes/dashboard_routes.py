"""
routes/dashboard_routes.py
-----------------------------
Aggregate statistics for the user's dashboard view.
"""

from flask import Blueprint, jsonify, g

from utils.db import fetch_all, fetch_one
from utils.auth_utils import token_required

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@dashboard_bp.route("/stats", methods=["GET"])
@token_required
def stats():
    user_id = g.user_id

    totals = fetch_one(
        "SELECT COUNT(*) AS total_contracts FROM contracts WHERE user_id = %s",
        (user_id,),
    )

    analyzed = fetch_one(
        "SELECT COUNT(*) AS analyzed_count FROM contracts WHERE user_id = %s AND status = 'analyzed'",
        (user_id,),
    )

    avg_trust = fetch_one(
        """
        SELECT ROUND(AVG(a.trust_score)) AS avg_trust_score
        FROM analyses a
        JOIN contracts c ON c.id = a.contract_id
        WHERE c.user_id = %s
        """,
        (user_id,),
    )

    risk_breakdown = fetch_all(
        """
        SELECT a.risk_level, COUNT(*) AS count
        FROM analyses a
        JOIN contracts c ON c.id = a.contract_id
        WHERE c.user_id = %s
        GROUP BY a.risk_level
        """,
        (user_id,),
    )

    recent = fetch_all(
        """
        SELECT c.id, c.original_filename, c.upload_date, a.risk_level, a.trust_score
        FROM contracts c
        LEFT JOIN analyses a ON a.id = (
            SELECT id FROM analyses WHERE contract_id = c.id ORDER BY created_at DESC LIMIT 1
        )
        WHERE c.user_id = %s
        ORDER BY c.upload_date DESC
        LIMIT 5
        """,
        (user_id,),
    )
    for r in recent:
        r["upload_date"] = str(r["upload_date"])

    return jsonify({
        "success": True,
        "stats": {
            "total_contracts": totals["total_contracts"] if totals else 0,
            "analyzed_count": analyzed["analyzed_count"] if analyzed else 0,
            "avg_trust_score": avg_trust["avg_trust_score"] if avg_trust and avg_trust["avg_trust_score"] is not None else None,
            "risk_breakdown": risk_breakdown,
            "recent_contracts": recent,
        },
    }), 200
