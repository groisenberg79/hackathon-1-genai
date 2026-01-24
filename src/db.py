# db.py
# Uses .env variables: DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT
# Do not use DATABASE_URL in this project.

import os
from dotenv import load_dotenv
import psycopg2

load_dotenv()

def get_connection():
    return psycopg2.connect(
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT")),
)

def run_select_one(sql: str, params=None):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(sql, params)
        row = cur.fetchone()
        return row
    finally:
        cur.close()
        conn.close()

def run_select_all(sql: str, params=None):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(sql, params)
        rows = cur.fetchall()
        return rows
    finally:
        cur.close()
        conn.close()

def run_execute(sql: str, params=None):
    """
    Run an INSERT/UPDATE/DELETE (no returned rows).
    Commits if successful; rolls back if there is an error.
    """
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(sql, params)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()