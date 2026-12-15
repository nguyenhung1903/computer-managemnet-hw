from typing import Optional
from fastapi import APIRouter, Depends, Query
from core.security import require_user
from services.log_service import add_log, clear_logs, get_logs

router = APIRouter()


@router.get("")
async def list_logs(
    limit: int = Query(default=100, ge=1, le=500),
    action: Optional[str] = None,
    status: Optional[str] = None,
    _: str = Depends(require_user),
):
    return {"logs": get_logs(limit=limit, action=action, status=status)}


@router.delete("")
async def delete_all_logs(username: str = Depends(require_user)):
    deleted = clear_logs()
    add_log(username, "CLEAR_LOGS", "system", "SUCCESS", f"Cleared {deleted} log entries")
    return {"deleted": deleted}