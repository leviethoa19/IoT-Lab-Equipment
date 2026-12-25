from contextlib import contextmanager
from pathlib import Path
import sqlite3
@contextmanager
def connect(path):
 c=sqlite3.connect(path,timeout=10);c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON')
 try:
  with c:yield c
 finally:c.close()
def migrate(path):
 from init_db import initialize
 if not Path(path).exists():initialize(path)
 with connect(path) as c:
  c.execute('PRAGMA journal_mode=WAL')
  c.executescript("""
  CREATE TABLE IF NOT EXISTS face_proofs(
   id TEXT PRIMARY KEY,student_id INTEGER NOT NULL REFERENCES students(id),
   station_id TEXT NOT NULL, expires_at TEXT NOT NULL,
   used_request_id TEXT REFERENCES requests(request_id),score REAL NOT NULL);
  CREATE TABLE IF NOT EXISTS runtime_events(
   id INTEGER PRIMARY KEY,kind TEXT NOT NULL,message TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
  CREATE TABLE IF NOT EXISTS pending_transactions(
   request_id TEXT PRIMARY KEY,payload_json TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,resolved INTEGER NOT NULL DEFAULT 0);
  """)
