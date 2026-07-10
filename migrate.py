# migrate_add_savings.py
import sqlite3

DB = "bank.db"

def column_exists(cursor, table, column):
    cursor.execute(f"PRAGMA table_info({table})")
    cols = [row[1] for row in cursor.fetchall()]
    return column in cols

con = sqlite3.connect(DB)
cur = con.cursor()

if not column_exists(cur, "customers", "savings"):
    try:
        cur.execute("ALTER TABLE customers ADD COLUMN savings INTEGER NOT NULL DEFAULT 0")
        print("Added savings column.")
        # Initialize savings to 25% of balance for existing accounts (optional)
        cur.execute("UPDATE customers SET savings = CAST(balance * 0.25 AS INTEGER) WHERE savings IS NULL OR savings = 0")
        con.commit()
        print("Initialized savings for existing users.")
    except Exception as e:
        print("Migration error:", e)
else:
    print("savings column already exists; no action taken.")

cur.close()
con.close()
