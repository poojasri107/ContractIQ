"""
models/contract.py
--------------------
Data-access functions for the `contracts` table.
"""

from utils.db import fetch_one, fetch_all, execute


def create_contract(user_id, original_filename, stored_filename, file_path, extracted_text, page_count):
    query = """
        INSERT INTO contracts
            (user_id, original_filename, stored_filename, file_path, extracted_text, page_count, status)
        VALUES (%s, %s, %s, %s, %s, %s, 'uploaded')
    """
    last_id, _ = execute(
        query,
        (user_id, original_filename, stored_filename, file_path, extracted_text, page_count),
    )
    return last_id


def get_contract_by_id(contract_id, user_id):
    return fetch_one(
        "SELECT * FROM contracts WHERE id = %s AND user_id = %s", (contract_id, user_id)
    )


def list_contracts_for_user(user_id):
    return fetch_all(
        """
        SELECT c.id, c.original_filename, c.upload_date, c.status, c.page_count,
               a.risk_level, a.trust_score
        FROM contracts c
        LEFT JOIN analyses a ON a.id = (
            SELECT id FROM analyses WHERE contract_id = c.id ORDER BY created_at DESC LIMIT 1
        )
        WHERE c.user_id = %s
        ORDER BY c.upload_date DESC
        """,
        (user_id,),
    )


def update_contract_status(contract_id, status):
    execute("UPDATE contracts SET status = %s WHERE id = %s", (status, contract_id))


def delete_contract(contract_id, user_id):
    execute("DELETE FROM contracts WHERE id = %s AND user_id = %s", (contract_id, user_id))
