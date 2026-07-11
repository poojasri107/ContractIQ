"""
models/user.py
---------------
Data-access functions for the `users` table.
"""

from utils.db import fetch_one, execute


def create_user(name, email, password_hash):
    query = "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)"
    last_id, _ = execute(query, (name, email, password_hash))
    return last_id


def get_user_by_email(email):
    return fetch_one("SELECT * FROM users WHERE email = %s", (email,))


def get_user_by_id(user_id):
    return fetch_one("SELECT id, name, email, created_at FROM users WHERE id = %s", (user_id,))
