import sqlite3
from datetime import datetime, timedelta

db = sqlite3.connect("licenses.db")
cur = db.cursor()

key = "TELL-TEST-1234"
expire = datetime.now() + timedelta(days=30)

cur.execute(
    "INSERT INTO licenses (license_key, hwid, expires_at, lifetime, active) VALUES (?, ?, ?, ?, ?)",
    (
        key,
        None,
        expire.isoformat(),
        0,
        1
    )
)

db.commit()

print("Created:", key)

cur.execute("SELECT * FROM licenses")
print(cur.fetchall())

db.close()