"""
services/trust_score_service.py
----------------------------------
UNIQUE FEATURE: Contract Trust Score (0-100)

Combines four signals coming out of the LLM analysis into a single,
explainable trust score:
    1. Overall risk level (High / Medium / Low)
    2. Clause fairness score (0-100, from LLM)
    3. Missing clauses (count + severity)
    4. Contract completeness score (0-100, from LLM)

The score is computed with a transparent weighted formula (not another
LLM call) so it is deterministic, fast, and always explainable with
concrete reasons + improvement suggestions.
"""

RISK_PENALTY = {
    "High": 30,
    "Medium": 15,
    "Low": 5,
}

# Clauses that are considered "critical" - missing these hurts the score more
CRITICAL_CLAUSE_KEYWORDS = [
    "limitation of liability",
    "indemnification",
    "governing law",
    "dispute resolution",
    "confidentiality",
    "termination",
    "force majeure",
    "payment terms",
]


def _missing_clause_penalty(missing_clauses):
    """Each missing clause costs points; critical ones cost more, capped at 35."""
    penalty = 0
    for item in missing_clauses:
        name = (item.get("clause") or "").lower()
        is_critical = any(keyword in name for keyword in CRITICAL_CLAUSE_KEYWORDS)
        penalty += 6 if is_critical else 3
    return min(penalty, 35)


def calculate_trust_score(analysis):
    """
    analysis: dict produced by groq_service.analyze_contract()
    Returns: (trust_score:int, reasons:list[str], suggestions:list[str])
    """
    risk_level = analysis.get("risk_level", "Medium")
    fairness_score = int(analysis.get("fairness_score", 50))
    completeness_score = int(analysis.get("completeness_score", 50))
    missing_clauses = analysis.get("missing_clauses", []) or []

    score = 100.0
    reasons = []

    # 1. Risk level penalty
    risk_penalty = RISK_PENALTY.get(risk_level, 15)
    score -= risk_penalty
    reasons.append(f"Overall contract risk is rated '{risk_level}', applying a -{risk_penalty} point adjustment.")

    # 2. Missing clause penalty
    missing_penalty = _missing_clause_penalty(missing_clauses)
    if missing_penalty > 0:
        score -= missing_penalty
        reasons.append(
            f"{len(missing_clauses)} standard protective clause(s) appear to be missing, "
            f"reducing the score by {missing_penalty} points."
        )
    else:
        reasons.append("No critical standard clauses appear to be missing.")

    # 3. Fairness contribution (fairness_score of 50 is neutral baseline)
    fairness_adjustment = (fairness_score - 50) * 0.3
    score += fairness_adjustment
    if fairness_score >= 70:
        reasons.append(f"Clause fairness score is high ({fairness_score}/100), boosting trust.")
    elif fairness_score <= 40:
        reasons.append(f"Clause fairness score is low ({fairness_score}/100), terms may favor one party.")
    else:
        reasons.append(f"Clause fairness score is moderate ({fairness_score}/100).")

    # 4. Completeness contribution (50 is neutral baseline)
    completeness_adjustment = (completeness_score - 50) * 0.3
    score += completeness_adjustment
    if completeness_score >= 70:
        reasons.append(f"Contract completeness is strong ({completeness_score}/100).")
    elif completeness_score <= 40:
        reasons.append(f"Contract completeness is weak ({completeness_score}/100); several sections may need expansion.")
    else:
        reasons.append(f"Contract completeness is average ({completeness_score}/100).")

    # Clamp to 0-100
    final_score = max(0, min(100, round(score)))

    # Suggestions to IMPROVE the trust score
    suggestions = []
    if missing_clauses:
        top_missing = ", ".join([m.get("clause", "") for m in missing_clauses[:3]])
        suggestions.append(f"Add the following missing clause(s) to strengthen protection: {top_missing}.")
    if fairness_score < 60:
        suggestions.append("Renegotiate one-sided terms (e.g. liability, termination rights) to improve balance between parties.")
    if completeness_score < 60:
        suggestions.append("Expand thin sections (e.g. scope of work, deliverables, payment schedule) with more specific detail.")
    if risk_level == "High":
        suggestions.append("Have a legal professional review high-risk clauses before signing.")
    if not suggestions:
        suggestions.append("This contract is in good shape. Do a final legal review before signing as best practice.")

    return final_score, reasons, suggestions


def trust_score_label(score):
    """Human-friendly label + color hint for the UI."""
    if score >= 80:
        return "Excellent", "#16a34a"
    if score >= 60:
        return "Good", "#65a30d"
    if score >= 40:
        return "Fair", "#d97706"
    return "Poor", "#dc2626"
