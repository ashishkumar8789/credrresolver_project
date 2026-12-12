"""SQLite persistence for the demo application and agent workflow."""
import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from config import DB_PATH

def now(): return datetime.now(timezone.utc).isoformat()

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS customers(id INTEGER PRIMARY KEY, name TEXT, phone TEXT, balance REAL);
CREATE TABLE IF NOT EXISTS agents(id INTEGER PRIMARY KEY, name TEXT, region TEXT);
CREATE TABLE IF NOT EXISTS transactions(id INTEGER PRIMARY KEY, customer_id INTEGER, agent_id INTEGER, amount REAL, status TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS issues(id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT, title TEXT, description TEXT, classification TEXT, rationale TEXT, confidence REAL, status TEXT, priority TEXT DEFAULT 'Normal', root_cause TEXT, created_at TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT, role TEXT, content TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT, issue_id INTEGER, tool TEXT, arguments TEXT, result TEXT, error TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS approvals(id INTEGER PRIMARY KEY AUTOINCREMENT, issue_id INTEGER, action TEXT, artifact_hash TEXT, approved_by TEXT, decision TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS prds(id INTEGER PRIMARY KEY AUTOINCREMENT, issue_id INTEGER, version INTEGER, content TEXT, status TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS requirements(id INTEGER PRIMARY KEY AUTOINCREMENT, issue_id INTEGER, stakeholder TEXT, text TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY AUTOINCREMENT, issue_id INTEGER, title TEXT, description TEXT, status TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS feedback(id INTEGER PRIMARY KEY AUTOINCREMENT, issue_id INTEGER, text TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS activity(id INTEGER PRIMARY KEY AUTOINCREMENT, issue_id INTEGER, event TEXT, detail TEXT, created_at TEXT);
"""

def connect(path=None):
    p=Path(path or DB_PATH); p.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(p); c.row_factory=sqlite3.Row; c.executescript(SCHEMA); return c

def seed(c):
    if c.execute('SELECT COUNT(*) FROM customers').fetchone()[0]: return
    c.executemany('INSERT INTO customers VALUES(?,?,?,?)',[(1,'Asha Rao','555-0101',300),(2,'Dev Patel','555-0102',150),(3,'Mina Shah','555-0103',500)])
    c.executemany('INSERT INTO agents VALUES(?,?,?)',[(1,'Jordan Lee','North'),(2,'Sam Kim','South')])
    c.executemany('INSERT INTO transactions VALUES(?,?,?,?,?,?)',[(1,1,1,100,'collected','2026-12-01'),(2,2,1,75,'collected','2026-12-02'),(3,3,2,125,'pending','2026-12-03'),(4,1,2,50,'collected','2026-12-04')]); c.commit()

def _redact(value):
    if isinstance(value,dict):
        return {k:('[REDACTED]' if any(s in str(k).lower() for s in ('token','password','secret','authorization','api_key','apikey')) else _redact(v)) for k,v in value.items()}
    if isinstance(value,(list,tuple)): return [_redact(v) for v in value]
    if isinstance(value,str):
        value=re.sub(r'(?i)(gh[pousr]_[A-Za-z0-9_]{20,}|AIza[0-9A-Za-z_-]{20,})','[REDACTED]',value)
        return value[:12000]
    return value

def log(c, issue_id, tool, arguments, result, error=None):
    c.execute('INSERT INTO audit(issue_id,tool,arguments,result,error,created_at) VALUES(?,?,?,?,?,?)',(issue_id,tool,json.dumps(_redact(arguments),default=str),json.dumps(_redact(result),default=str)[:12000],_redact(error),now())); c.commit()

def event(c, issue_id, name, detail=''):
    c.execute('INSERT INTO activity(issue_id,event,detail,created_at) VALUES(?,?,?,?)',(issue_id,name,detail,now())); c.commit()

