import sqlite3
from pathlib import Path
from configs import envParams

def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(envParams.DATABASE.PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    return conn

def init_db() -> None:
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                create_time TEXT NOT NULL,
                update_time TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                ip TEXT UNIQUE NOT NULL,
                pc_status TEXT NOT NULL DEFAULT 'OFF',
                uptime INTEGER NOT NULL DEFAULT 0,
                last_seen TEXT,
                create_time TEXT NOT NULL,
                update_time TEXT NOT NULL
            )
        """)
        
        conn.execute("""
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                actor TEXT NOT NULL,
                action TEXT NOT NULL,
                target TEXT NOT NULL,
                status TEXT NOT NULL,
                message TEXT NOT NULL,
                create_time TEXT NOT NULL
            )
        """)
        
        # create index
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_logs_action_status_id
                ON logs (action, status, id DESC);
        """)
        
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_logs_status_id
                ON logs (status, id DESC);
        """)
        
        
        
        conn.commit()