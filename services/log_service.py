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
    limit: int = 20,
    offset: int = 0,
    action: Optional[str] = None,
    status: Optional[str] = None,
) -> Dict[str, Any]:
    clauses: List[str] = []
    params: List[Any] = []

    if action:
        clauses.append("action = ?")
        params.append(action)
    if status:
        clauses.append("status = ?")
        params.append(status)

    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""

    query = (
        "SELECT id, actor, action, target, status, message, create_time "
        f"FROM logs{where} ORDER BY id DESC LIMIT ? OFFSET ?"
    )

    with get_connection() as conn:
        rows = conn.execute(query, params + [limit + 1, offset]).fetchall()

        total: Optional[int] = None
        count_query = f"SELECT COUNT(*) FROM logs{where}"
        total = conn.execute(count_query, params).fetchone()[0]

    has_more = len(rows) > limit
    items = [dict(row) for row in rows[:limit]]
    next_offset = offset + len(items)

    return {
        "logs": items,
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_more": has_more,
        "next_offset": next_offset if has_more else None,
    }


def clear_logs() -> int:
    with get_connection() as conn:
        cursor = conn.execute("DELETE FROM logs")
        conn.commit()
        return cursor.rowcount