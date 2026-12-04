import sqlite3
from contextlib import closing
from app.config import DB_PATH

def connect():
    con = sqlite3.connect(DB_PATH)
    con.execute("PRAGMA journal_mode=WAL")
    return con

def init_db():
    with closing(connect()) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS messages(
            user_id INTEGER, role TEXT, content TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS alerts(
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, symbol TEXT,
            target REAL, direction TEXT, active INTEGER DEFAULT 1
        )""")
        con.commit()

def add_message(user_id, role, content):
    with closing(connect()) as con:
        con.execute("INSERT INTO messages(user_id,role,content) VALUES(?,?,?)",
                    (user_id, role, content))
        con.execute("""DELETE FROM messages WHERE user_id=? AND rowid NOT IN
                    (SELECT rowid FROM messages WHERE user_id=? ORDER BY rowid DESC LIMIT 20)""",
                    (user_id, user_id))
        con.commit()

def get_history(user_id):
    with closing(connect()) as con:
        rows = con.execute(
            "SELECT role,content FROM messages WHERE user_id=? ORDER BY rowid DESC LIMIT 20",
            (user_id,)
        ).fetchall()
    return [{"role": r, "content": c} for r, c in reversed(rows)]

def clear_history(user_id):
    with closing(connect()) as con:
        con.execute("DELETE FROM messages WHERE user_id=?", (user_id,))
        con.commit()

def add_alert(user_id, symbol, target, direction):
    with closing(connect()) as con:
        con.execute("INSERT INTO alerts(user_id,symbol,target,direction) VALUES(?,?,?,?)",
                    (user_id, symbol.upper(), target, direction))
        con.commit()

def get_active_alerts():
    with closing(connect()) as con:
        return con.execute(
            "SELECT id,user_id,symbol,target,direction FROM alerts WHERE active=1"
        ).fetchall()

def deactivate_alert(alert_id):
    with closing(connect()) as con:
        con.execute("UPDATE alerts SET active=0 WHERE id=?", (alert_id,))
        con.commit()
