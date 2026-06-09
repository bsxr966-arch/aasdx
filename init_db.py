import os
print(os.path.abspath("licenses.db"))
import sqlite3

db = sqlite3.connect("licenses.db")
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
db.close()

print("Database initialized.")