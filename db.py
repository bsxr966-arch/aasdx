import sqlite3

db = sqlite3.connect("licenses.db", check_same_thread=False)
cur = db.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS licenses(
    license_key TEXT PRIMARY KEY,
    hwid TEXT,
    expires_at TEXT,
    lifetime INTEGER DEFAULT 0,
    active INTEGER DEFAULT 1
)
""")

db.commit()