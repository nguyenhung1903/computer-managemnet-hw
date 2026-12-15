from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from core.database import get_connection


def add_log(actor: str, action: str, target: str, status: str, message: str) -> None:
    now = datetime.now(timezone.utc).isoformat()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO logs (actor, action, target, status, message, create_time)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (actor, action, target, status, message, now),
        )
        conn.commit()


def get_logs(
    limit: int = 100,
    action: Optional[str] = None,
    status: Optional[str] = None,
) -> List[Dict[str, Any]]:
    query = "SELECT * FROM logs WHERE 1=1"
    params: List[Any] = []

    if action:
        query += " AND action = ?"
        params.append(action)
    if status:
        query += " AND status = ?"
        params.append(status)

    query += " ORDER BY id DESC LIMIT ?"
    params.append(limit)

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def clear_logs() -> int:
    with get_connection() as conn:
        cursor = conn.execute("DELETE FROM logs")
        conn.commit()
        return cursor.rowcount