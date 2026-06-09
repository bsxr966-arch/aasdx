from flask import Flask, request, jsonify
import sqlite3
import time
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

LICENSES_DB = "licenses.db"

def verify(key, hwid):
    conn = sqlite3.connect(LICENSES_DB)
    c = conn.cursor()
    c.execute("SELECT * FROM licenses WHERE key = ?", (key,))
    row = c.fetchone()
    conn.close()
    
    if not row:
        return {"valid": False, "reason": "Invalid License"}
    
    db_key, db_hwid, expires_at, created_at, created_by = row
    
    if expires_at is not None and time.time() > expires_at:
        return {"valid": False, "reason": "License Expired"}
    
    if db_hwid is None:
        conn = sqlite3.connect(LICENSES_DB)
        c = conn.cursor()
        c.execute("UPDATE licenses SET hwid = ? WHERE key = ?", (hwid, key))
        conn.commit()
        conn.close()
        return {"valid": True, "reason": "Activated"}
    
    if db_hwid != hwid:
        return {"valid": False, "reason": "Invalid License"}
    
    return {"valid": True, "reason": "OK"}

@app.route("/verify", methods=["POST"])
def verify_license():
    data = request.json
    key = data.get("key", "").upper()
    hwid = data.get("hwid", "")
    result = verify(key, hwid)
    return jsonify(result)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)