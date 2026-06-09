from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
import time

app = Flask(__name__)
CORS(app)

def verify(key, hwid):
    conn = sqlite3.connect("licenses.db")
    c = conn.cursor()
    c.execute("SELECT * FROM licenses WHERE key = ?", (key,))
    row = c.fetchone()
    
    if not row:
        conn.close()
        return {"valid": False, "reason": "Invalid License"}
    
    db_key, db_hwid, expires_at, created_at, created_by = row
    
    if expires_at is not None and time.time() > expires_at:
        conn.close()
        return {"valid": False, "reason": "License Expired"}
    
    if db_hwid is None:
        c.execute("UPDATE licenses SET hwid = ? WHERE key = ?", (hwid, key))
        conn.commit()
        conn.close()
        return {"valid": True, "reason": "Activated"}
    
    conn.close()
    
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
    app.run(host="0.0.0.0", port=5000)  # غيرت 8000 إلى 5000