import json
import os
import sqlite3
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dados"
DB_PATH = ROOT / os.getenv("APP_DATA_DIR", "storage") / "aurora.db"

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=30, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA foreign_keys=ON")
    return db

def init_db(reset=False):
    db = connect()
    if reset:
        db.executescript("DROP TABLE IF EXISTS confirmations; DROP TABLE IF EXISTS events; DROP TABLE IF EXISTS sessions; DROP TABLE IF EXISTS visitors; DROP TABLE IF EXISTS reservations;")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS reservations (codigo TEXT PRIMARY KEY, apartamento TEXT NOT NULL, area TEXT NOT NULL, data TEXT NOT NULL, ativo INTEGER NOT NULL DEFAULT 1);
    CREATE UNIQUE INDEX IF NOT EXISTS one_active_reservation ON reservations(area, data) WHERE ativo=1;
    CREATE TABLE IF NOT EXISTS visitors (apartamento TEXT NOT NULL, nome TEXT NOT NULL, data TEXT NOT NULL, PRIMARY KEY(apartamento,nome,data));
    CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, apartamento TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL, kind TEXT NOT NULL, payload TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS confirmations (id TEXT PRIMARY KEY, session_id TEXT NOT NULL, action TEXT NOT NULL, details TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending');
    """)
    if reset or db.execute("SELECT COUNT(*) FROM reservations").fetchone()[0] == 0:
        for row in json.loads((DATA / "reservas.json").read_text(encoding="utf-8")):
            db.execute("INSERT OR IGNORE INTO reservations VALUES (?,?,?,?,1)", (row["codigo"], row["apartamento"], row["area"], row["data"]))
        for row in json.loads((DATA / "visitantes.json").read_text(encoding="utf-8")):
            db.execute("INSERT OR IGNORE INTO visitors VALUES (?,?,?)", (row["apartamento"], row["nome"], row["data"]))
    db.commit(); db.close()

def event(db, session_id, kind, payload):
    db.execute("INSERT INTO events(session_id,kind,payload) VALUES (?,?,?)", (session_id, kind, json.dumps(payload, ensure_ascii=False)))

def new_code(db):
    while True:
        code = "RSV-" + str(uuid.uuid4().int % 9000 + 1000)
        if not db.execute("SELECT 1 FROM reservations WHERE codigo=?", (code,)).fetchone(): return code

def get_session(db, session_id):
    return db.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()

def create_session(db, session_id, apartamento):
    db.execute("INSERT INTO sessions VALUES (?, ?, CURRENT_TIMESTAMP)", (session_id, apartamento)); db.commit()

def list_events(db, session_id):
    return db.execute("SELECT kind,payload,created_at FROM events WHERE session_id=? ORDER BY id", (session_id,)).fetchall()

def list_reservations(db, apartamento):
    return db.execute("SELECT codigo,area,data FROM reservations WHERE apartamento=? AND ativo=1 ORDER BY data", (apartamento,)).fetchall()

def list_visitors(db, apartamento):
    return db.execute("SELECT nome,data FROM visitors WHERE apartamento=? ORDER BY data", (apartamento,)).fetchall()

def reservation_exists(db, area, data):
    return db.execute("SELECT 1 FROM reservations WHERE area=? AND data=? AND ativo=1", (area, data)).fetchone() is not None

def cancel_reservation(db, apartamento, area, data):
    cursor = db.execute("UPDATE reservations SET ativo=0 WHERE apartamento=? AND area=? AND data=? AND ativo=1", (apartamento, area, data)); db.commit(); return cursor.rowcount

def create_reservation_atomic(db, apartamento, area, data):
    try:
        code = new_code(db); db.execute("INSERT INTO reservations VALUES (?,?,?,?,1)", (code, apartamento, area, data)); db.commit(); return code, None
    except sqlite3.IntegrityError:
        db.rollback(); return None, "ocupada"

def create_visitor(db, apartamento, nome, data):
    db.execute("INSERT OR IGNORE INTO visitors VALUES (?,?,?)", (apartamento, nome, data)); db.commit()

def pending_confirmations(db, session_id):
    return db.execute("SELECT * FROM confirmations WHERE session_id=? AND status='pending'", (session_id,)).fetchall()

def create_confirmation(db, confirmation_id, session_id, action, details):
    db.execute("INSERT INTO confirmations VALUES (?,?,?,?, 'pending')", (confirmation_id, session_id, action, json.dumps(details))); db.commit()

def get_pending_confirmation(db, confirmation_id, session_id):
    return db.execute("SELECT * FROM confirmations WHERE id=? AND session_id=? AND status='pending'", (confirmation_id, session_id)).fetchone()

def resolve_confirmation(db, confirmation_id, status):
    db.execute("UPDATE confirmations SET status=? WHERE id=?", (status, confirmation_id)); db.commit()

def reservation_available(db, area, data):
    return not reservation_exists(db, area, data)

def list_reservation_areas_for_apartment(db, apartamento):
    return db.execute("SELECT area,data FROM reservations WHERE apartamento=? AND ativo=1", (apartamento,)).fetchall()
