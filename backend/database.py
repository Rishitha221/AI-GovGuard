import sqlite3, os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "govguard.db")

def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            vendor      TEXT,
            department  TEXT,
            amount      INTEGER,
            date        TEXT,
            risk        TEXT,
            risk_score  INTEGER,
            reason      TEXT,
            filename    TEXT,
            uploaded_at TEXT
        )
    """)
    conn.commit(); conn.close()

init_db()

def insert_transaction(d: dict):
    conn = get_conn()
    conn.execute("""
        INSERT INTO transactions
            (vendor,department,amount,date,risk,risk_score,reason,filename,uploaded_at)
        VALUES (?,?,?,?,?,?,?,?,?)
    """, (d["vendor"],d["department"],d["amount"],d["date"],
          d["risk"],d["risk_score"],d["reason"],d["filename"],d["uploaded_at"]))
    conn.commit(); conn.close()

def get_all_transactions():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM transactions ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_stats():
    conn = get_conn()
    total  = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
    amount = conn.execute("SELECT SUM(amount) FROM transactions").fetchone()[0] or 0
    risks  = {}
    for r in conn.execute("SELECT risk, COUNT(*) FROM transactions GROUP BY risk").fetchall():
        risks[r[0]] = r[1]
    depts = []
    for r in conn.execute(
        "SELECT department,COUNT(*),SUM(amount) FROM transactions GROUP BY department ORDER BY 3 DESC LIMIT 5"
    ).fetchall():
        depts.append({"department": r[0], "count": r[1], "total": r[2]})
    recent = [dict(r) for r in conn.execute(
        "SELECT * FROM transactions ORDER BY id DESC LIMIT 6"
    ).fetchall()]
    conn.close()
    return {"total_transactions": total, "total_amount": amount,
            "risk_counts": risks, "top_departments": depts, "recent": recent}

def delete_transaction(tx_id: int) -> bool:
    conn = get_conn()
    cur  = conn.execute("DELETE FROM transactions WHERE id=?", (tx_id,))
    conn.commit()
    deleted = cur.rowcount > 0
    conn.close()
    return deleted
