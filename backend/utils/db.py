"""
utils/db.py
-----------
Small helper layer around mysql-connector-python.
No ORM is used so the SQL stays explicit and easy to follow.
"""

import mysql.connector
from mysql.connector import pooling
from config import Config

_pool = None


def init_pool():
    """Create a global connection pool (called once at app startup)."""
    global _pool
    if _pool is None:
        _pool = pooling.MySQLConnectionPool(
            pool_name="contractiq_pool",
            pool_size=10,
            host=Config.DB_HOST,
            port=Config.DB_PORT,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD,
            database=Config.DB_NAME,
            autocommit=True,
        )
    return _pool


def get_connection():
    """Return a pooled MySQL connection."""
    global _pool
    if _pool is None:
        init_pool()
    return _pool.get_connection()


def fetch_one(query, params=None):
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(query, params or ())
        row = cur.fetchone()
        cur.close()
        return row
    finally:
        conn.close()


def fetch_all(query, params=None):
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(query, params or ())
        rows = cur.fetchall()
        cur.close()
        return rows
    finally:
        conn.close()


def execute(query, params=None):
    """Run an INSERT/UPDATE/DELETE and return (lastrowid, rowcount)."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(query, params or ())
        last_id = cur.lastrowid
        row_count = cur.rowcount
        cur.close()
        return last_id, row_count
    finally:
        conn.close()
