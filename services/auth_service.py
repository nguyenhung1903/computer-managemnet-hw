from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from typing import Optional
import bcrypt
from core.database import get_connection
from configs import envParams

def has_any_user() -> bool:
    with get_connection() as conn:
        row = conn.execute("SELECT COUNT(*) AS total FROM users").fetchone()
        return row["total"] > 0

def create_initial_user(username: str, password: str) -> bool:
    if has_any_user():
        return False

    now = datetime.now(ZoneInfo(envParams.TIMEZONE)).isoformat()
    hashed_pw = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO users (username, password, create_time, update_time)
            VALUES (?, ?, ?, ?)
            """,
            (username, hashed_pw, now, now),
        )
        conn.commit()
    return True

def authenticate_user(username: str, password: str) -> Optional[str]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT username, password FROM users WHERE username = ?",
            (username,),
        ).fetchone()

    if not row:
        return None
    if not bcrypt.checkpw(password.encode(), row["password"].encode()):
        return None
    return row["username"]