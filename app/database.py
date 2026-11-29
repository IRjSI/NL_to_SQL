import sqlite3

DB_PATH = "database/shop.db"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    # Enable foreign key enforcement
    conn.execute("PRAGMA foreign_keys = ON")

    return conn