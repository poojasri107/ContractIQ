"""
services/groq_service.py
--------------------------
All interactions with the Groq API (Llama 3.3) live here:
  1. analyze_contract()  -> structured JSON risk/clause/summary analysis
  2. chat_about_contract() -> Q&A strictly grounded in the contract text
"""

import json
import re
from groq import Groq

from config import Config

_client = None


def _get_client():
    global _client
    if _client is None:
        if not Config.GROQ_API_KEY:
            raise RuntimeError(
                "GROQ_API_KEY is not set. Please add it to your .env file."
            )
        _client = Groq(api_key=Config.GROQ_API_KEY)
    return _client


def _extract_json(raw_text):
    """
    The model is asked to return pure JSON, but as a safety net we strip
    markdown code fences if the model wraps the JSON anyway.
    """
    text = raw_text.strip()
    text = re.sub(r"^```(json)?", "", text.strip(), flags=re.IGNORECASE).strip()
    text = re.sub(r"```$", "", text.strip()).strip()
    return json.loads(text)


ANALYSIS_SYSTEM_PROMPT = """You are ContractIQ, an expert AI contract-review assistant used by lawyers,
founders and business teams to quickly assess legal risk in contracts.

You will be given the full text of a contract. Analyze it carefully and respond with
ONLY a valid JSON object (no markdown, no commentary, no code fences) with EXACTLY
this structure:

{
  "summary": "A clear plain-English summary of the contract in 4-6 sentences.",
  "contract_type": "e.g. Employment Agreement, NDA, Service Agreement, Lease, etc.",
  "key_parties": ["Party A name/role", "Party B name/role"],
  "risk_level": "High" | "Medium" | "Low",
  "risk_reason": "1-3 sentences explaining the overall risk rating.",
  "important_clauses": [
    {"title": "Clause name", "description": "What it says / means", "risk": "High" | "Medium" | "Low"}
  ],
  "missing_clauses": [
    {"clause": "Name of standard clause that is missing", "why_it_matters": "Why its absence is risky"}
  ],
  "negotiation_suggestions": [
    {"clause": "Related clause/topic", "suggestion": "Concrete negotiation advice"}
  ],
  "fairness_score": 0-100 (integer, how balanced/fair the contract terms are between parties),
  "completeness_score": 0-100 (integer, how complete the contract is vs a standard contract of this type)
}

Guidelines:
- Include at least 4-8 important_clauses covering payment, termination, liability, confidentiality,
  IP, indemnification, dispute resolution, renewal/auto-renewal where present.
- Include at least 2-6 missing_clauses if standard protective clauses are absent (e.g. limitation of
  liability, indemnification, governing law, confidentiality, force majeure, dispute resolution,
  termination notice period). If nothing important is missing, return an empty array.
- Include at least 3-6 concrete negotiation_suggestions.
- Be specific and reference actual terms/numbers found in the contract when possible.
- Return ONLY the JSON object, nothing else.
"""


def analyze_contract(contract_text):
    """Send the contract text to Llama 3.3 on Groq and return a parsed dict."""
    client = _get_client()

    completion = client.chat.completions.create(
        model=Config.GROQ_MODEL,
        temperature=0.2,
        max_tokens=4096,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": ANALYSIS_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Analyze the following contract text:\n\n{contract_text}",
            },
        ],
    )

    raw = completion.choices[0].message.content
    data = _extract_json(raw)

    # Defensive defaults in case the model omits a field
    data.setdefault("summary", "")
    data.setdefault("contract_type", "Unknown")
    data.setdefault("key_parties", [])
    data.setdefault("risk_level", "Medium")
    data.setdefault("risk_reason", "")
    data.setdefault("important_clauses", [])
    data.setdefault("missing_clauses", [])
    data.setdefault("negotiation_suggestions", [])
    data.setdefault("fairness_score", 50)
    data.setdefault("completeness_score", 50)

    return data


CHAT_SYSTEM_PROMPT_TEMPLATE = """You are ContractIQ's contract assistant. You must answer questions ONLY using
the content of the contract provided below. This is the ONLY source of truth you are allowed to use.

Rules:
- If the answer is present in the contract, answer clearly and cite the relevant clause/section if possible.
- If the question cannot be answered from the contract text, reply exactly:
  "I can only answer questions based on the uploaded contract, and I couldn't find information about that in it."
- Do NOT use outside legal knowledge to answer specifics that aren't in the contract.
- You may use general knowledge only to briefly explain a legal term that appears in the contract.
- Keep answers concise and easy to understand for a non-lawyer.

--- CONTRACT TEXT START ---
{contract_text}
--- CONTRACT TEXT END ---
"""


def chat_about_contract(contract_text, chat_history, user_message):
    """
    chat_history: list of {"role": "user"|"assistant", "message": str} from DB,
    in chronological order (oldest first).
    """
    client = _get_client()

    messages = [
        {
            "role": "system",
            "content": CHAT_SYSTEM_PROMPT_TEMPLATE.format(contract_text=contract_text),
        }
    ]

    # Keep only the most recent turns to control token usage
    for turn in chat_history[-12:]:
        role = "assistant" if turn["role"] == "assistant" else "user"
        messages.append({"role": role, "content": turn["message"]})

    messages.append({"role": "user", "content": user_message})

    completion = client.chat.completions.create(
        model=Config.GROQ_MODEL,
        temperature=0.3,
        max_tokens=1024,
        messages=messages,
    )

    return completion.choices[0].message.content.strip()
