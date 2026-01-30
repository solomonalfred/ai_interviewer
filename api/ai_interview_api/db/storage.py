from __future__ import annotations
import sqlite3
import json
import secrets
import hashlib
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent / "app.db"

def _hash_password(pw: str) -> str:
    salt = "local-salt"
    return hashlib.sha256((salt + pw).encode("utf-8")).hexdigest()

def init_db() -> None:
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL
    )""")
    cur.execute("""
    CREATE TABLE IF NOT EXISTS tokens(
        token TEXT PRIMARY KEY,
        user_id INTEGER NOT NULL,
        created_at TEXT NOT NULL
    )""")
    cur.execute("""
    CREATE TABLE IF NOT EXISTS interviews(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        candidate_user_id INTEGER NOT NULL,
        profile_json TEXT NOT NULL,
        state_json TEXT NOT NULL,
        status TEXT NOT NULL,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )""")
    con.commit()
    con.close()

def ensure_default_admin() -> None:
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT id FROM users WHERE username=?",
                ("admin",))
    row = cur.fetchone()
    if not row:
        cur.execute("INSERT INTO users(username,password_hash,role) VALUES(?,?,?)",
                    ("admin", _hash_password("admin"), "interviewer"))
    con.commit()
    con.close()

def create_user(username: str, password: str, role: str) -> int:
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("INSERT INTO users(username,password_hash,role) VALUES(?,?,?)",
                (username, _hash_password(password), role))
    con.commit()
    uid = cur.lastrowid
    con.close()
    return int(uid)

def verify_user(username: str, password: str) -> tuple[int, str] | None:
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT id,password_hash,role FROM users WHERE username=?", (username,))
    row = cur.fetchone()
    con.close()
    if not row:
        return None
    uid, ph, role = row
    if ph != _hash_password(password):
        return None
    return int(uid), str(role)

def issue_token(user_id: int) -> str:
    token = secrets.token_urlsafe(24)
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("INSERT INTO tokens(token,user_id,created_at) VALUES(?,?,datetime('now'))",
                (token, user_id))
    con.commit()
    con.close()
    return token

def token_to_user(token: str) -> tuple[int, str] | None:
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT t.user_id, u.role FROM tokens t JOIN users u ON u.id=t.user_id WHERE t.token=?",
                (token,))
    row = cur.fetchone()
    con.close()
    if not row:
        return None
    return int(row[0]), str(row[1])

def create_interview(candidate_user_id: int, profile: dict, state: dict) -> int:
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute(
        "INSERT INTO interviews(candidate_user_id,profile_json,state_json,status,created_at,updated_at) "
        "VALUES(?,?,?,?,datetime('now'),datetime('now'))",
        (candidate_user_id,
         json.dumps(profile, ensure_ascii=False),
         json.dumps(state, ensure_ascii=False), "active"),
    )
    con.commit()
    iid = cur.lastrowid
    con.close()
    return int(iid)

def get_interview(iid: int) -> dict | None:
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT id,candidate_user_id,profile_json,state_json,status FROM interviews WHERE id=?",
                (iid,))
    row = cur.fetchone()
    con.close()
    if not row:
        return None
    return {
        "id": int(row[0]),
        "candidate_user_id": int(row[1]),
        "profile": json.loads(row[2]),
        "state": json.loads(row[3]),
        "status": str(row[4]),
    }

def list_interviews() -> list[dict]:
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT id,candidate_user_id,status,created_at,updated_at "
                "FROM interviews ORDER BY id DESC LIMIT 200")
    rows = cur.fetchall()
    con.close()
    return [{"id": int(r[0]),
             "candidate_user_id": int(r[1]),
             "status": r[2],
             "created_at": r[3],
             "updated_at": r[4]} for r in rows]

def update_interview_state(iid: int, state: dict, status: str | None = None) -> None:
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    st = json.dumps(state, ensure_ascii=False)
    if status is None:
        cur.execute("UPDATE interviews SET state_json=?, updated_at=datetime('now') WHERE id=?",
                    (st, iid))
    else:
        cur.execute("UPDATE interviews SET state_json=?, status=?, updated_at=datetime('now') WHERE id=?",
                    (st, status, iid))
    con.commit()
    con.close()
