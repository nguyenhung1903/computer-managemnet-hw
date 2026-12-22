from typing import Optional
from fastapi import APIRouter, Depends, Query
from core.security import require_user
from services.log_service import add_log, clear_logs, get_logs

router = APIRouter()


@router.get("")
async def list_logs(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    action: Optional[str] = None,
    status: Optional[str] = None,
    _: str = Depends(require_user),
):
    return get_logs(
        limit=limit,
        offset=offset,
        action=action,
        status=status,
    )


@router.delete("")
async def delete_all_logs(username: str = Depends(require_user)):
    deleted = clear_logs()
    add_log(username, "CLEAR_LOGS", "system", "SUCCESS", f"Cleared {deleted} log entries")
    return {"deleted": deleted}