"""
models/analysis.py
--------------------
Data-access functions for the `analyses` table.
JSON columns are stored as text (json.dumps) and parsed back (json.loads)
by the service layer / routes.
"""

from utils.db import fetch_one, execute


def create_analysis(contract_id, data):
    query = """
        INSERT INTO analyses (
            contract_id, summary, contract_type, key_parties, risk_level, risk_reason,
            important_clauses, missing_clauses, negotiation_suggestions,
            fairness_score, completeness_score, trust_score, trust_reasons, trust_suggestions
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    params = (
        contract_id,
        data["summary"],
        data["contract_type"],
        data["key_parties_json"],
        data["risk_level"],
        data["risk_reason"],
        data["important_clauses_json"],
        data["missing_clauses_json"],
        data["negotiation_suggestions_json"],
        data["fairness_score"],
        data["completeness_score"],
        data["trust_score"],
        data["trust_reasons_json"],
        data["trust_suggestions_json"],
    )
    last_id, _ = execute(query, params)
    return last_id


def get_latest_analysis(contract_id):
    return fetch_one(
        "SELECT * FROM analyses WHERE contract_id = %s ORDER BY created_at DESC LIMIT 1",
        (contract_id,),
    )
