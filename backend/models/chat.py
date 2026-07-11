"""
models/chat.py
----------------
Data-access functions for the `chat_messages` table.
"""

from utils.db import fetch_all, execute


def add_message(contract_id, user_id, role, message):
    query = "INSERT INTO chat_messages (contract_id, user_id, role, message) VALUES (%s, %s, %s, %s)"
    last_id, _ = execute(query, (contract_id, user_id, role, message))
    return last_id


def get_messages(contract_id, user_id, limit=50):
    return fetch_all(
        """
        SELECT role, message, created_at FROM chat_messages
        WHERE contract_id = %s AND user_id = %s
        ORDER BY created_at ASC
        LIMIT %s
        """,
        (contract_id, user_id, limit),
    )
