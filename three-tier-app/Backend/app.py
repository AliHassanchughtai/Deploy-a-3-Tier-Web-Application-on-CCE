from flask import Flask, jsonify, request
import mysql.connector
import os
import time

app = Flask(__name__)

DB_HOST = os.environ.get("DB_HOST", "db")
DB_USER = os.environ.get("DB_USER", "root")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "rootpass")
DB_NAME = os.environ.get("DB_NAME", "flaskdb")

def get_conn():
    return mysql.connector.connect(
        host=DB_HOST, user=DB_USER, password=DB_PASSWORD, database=DB_NAME
    )

def wait_for_db(max_attempts=30, delay=2):
    """Poll MySQL until it’s reachable."""
    last_err = None
    for i in range(1, max_attempts + 1):
        try:
            conn = get_conn()
            conn.close()
            print(f"[startup] DB is ready (attempt {i})")
            return
        except Exception as e:
            last_err = e
            print(f"[startup] DB not ready (attempt {i}/{max_attempts}): {e}")
            time.sleep(delay)
    raise RuntimeError(f"DB not reachable: {last_err}")

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(120) NOT NULL,
            phone VARCHAR(40) NOT NULL,
            address VARCHAR(255) NOT NULL,
            notes VARCHAR(255) NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INT AUTO_INCREMENT PRIMARY KEY,
            message VARCHAR(255) NOT NULL
        )
    """)
    conn.commit()
    cur.close()
    conn.close()

@app.route("/api/customers", methods=["POST"])
def create_customer():
    data = request.get_json(silent=True) or {}
    required = ["name", "email", "phone", "address", "notes"]
    missing = [k for k in required if not data.get(k)]
    if missing:
        return jsonify({"ok": False, "error": f"Missing fields: {', '.join(missing)}"}), 400

    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO customers (name, email, phone, address, notes) VALUES (%s, %s, %s, %s, %s)",
        (data["name"], data["email"], data["phone"], data["address"], data["notes"])
    )
    conn.commit()
    new_id = cur.lastrowid
    cur.close()
    conn.close()
    return jsonify({"ok": True, "id": new_id}), 201

@app.route("/api/customers", methods=["GET"])
def list_customers():
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT id, name, email, phone, address, notes FROM customers ORDER BY id DESC")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify(rows)

@app.route("/api/data")
def get_sample_data():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT message FROM messages")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify([r[0] for r in rows])

@app.route("/health")
def health():
    try:
        conn = get_conn()
        conn.close()
        return jsonify({"ok": True}), 200
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/")
def home():
    return "Flask backend running!"

if __name__ == "__main__":
    wait_for_db()           # <-- must be defined above and called here
    init_db()
    app.run(host="0.0.0.0", port=5000)
