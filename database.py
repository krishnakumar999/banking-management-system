# database.py
import sqlite3
from typing import Any, List, Tuple

DB_PATH = "bank.db"

def get_connection():
    """Open a new SQLite connection. Safe to call from any thread."""
    return sqlite3.connect(DB_PATH, timeout=10)

def db_query(query: str, params: Tuple[Any, ...] = ()) -> List[Tuple]:
    """
    Execute a query and return fetched rows (if any).
    Opens/closes a connection for each call to avoid thread issues.
    """
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(query, params)
        try:
            rows = cur.fetchall()
        except Exception:
            rows = []
        conn.commit()
        return rows
    finally:
        cur.close()
        conn.close()

def create_tables():
    """Create customers, transactions and quick_contacts tables if they don't exist."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute('''
            CREATE TABLE IF NOT EXISTS customers (
                username TEXT PRIMARY KEY,
                password TEXT NOT NULL,
                name TEXT NOT NULL,
                age INTEGER NOT NULL,
                city TEXT NOT NULL,
                balance INTEGER NOT NULL DEFAULT 0,
                savings INTEGER NOT NULL DEFAULT 0,
                account_number INTEGER UNIQUE NOT NULL,
                status BOOLEAN NOT NULL
            )
        ''')
        cur.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                timedate TEXT,
                account_number INTEGER,
                remarks TEXT,
                amount INTEGER
            )
        ''')
        cur.execute('''
            CREATE TABLE IF NOT EXISTS quick_contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_username TEXT NOT NULL,
                contact_name TEXT NOT NULL,
                contact_account INTEGER NOT NULL,
                avatar_url TEXT
            )
        ''')
        conn.commit()
    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":
    create_tables()
