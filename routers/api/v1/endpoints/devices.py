from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from core.security import require_user
from services.device_service import (
    control_device_power,
    delete_device,
    get_all_devices_live,
    rename_device,
    scan_lan_and_save,
)

router = APIRouter()


class RenameDeviceRequest(BaseModel):
    name: str = Field(min_length=1, max_length=60)


class PowerControlRequest(BaseModel):
    action: Literal["power_on", "software_off", "force_off"] = "power_on"


@router.get("")
async def list_devices(_: str = Depends(require_user)):
    return {"devices": get_all_devices_live()}


@router.post("/scan")
async def scan_devices(_: str = Depends(require_user)):
    return scan_lan_and_save()


@router.post("/{device_id}/power")
async def power_device(
    device_id: int,
    data: PowerControlRequest,
    _: str = Depends(require_user),
):
    if data.action == "software_off":
        # Tạm chờ dịch vụ Socket kết nối tới agent trên PC
        raise HTTPException(
            status_code=503,
            detail="Socket service is not connected yet. Software shutdown is unavailable.",
        )

    relay_action = "force_off" if data.action == "force_off" else "power"
    result = control_device_power(device_id, relay_action)
    if not result.get("ok"):
        raise HTTPException(
            status_code=result.get("status_code", 502),
            detail=result.get("detail", "Power command failed"),
        )
    return result


@router.patch("/{device_id}")
async def update_device_name(
    device_id: int,
    data: RenameDeviceRequest,
    _: str = Depends(require_user),
):
    new_name = data.name.strip()
    if not new_name:
        raise HTTPException(status_code=422, detail="Device name cannot be empty")
    if not rename_device(device_id, new_name):
        raise HTTPException(status_code=404, detail="Device not found")
    return {"id": device_id, "name": new_name}


@router.delete("/{device_id}")
async def remove_device(device_id: int, _: str = Depends(require_user)):
    if not delete_device(device_id):
        raise HTTPException(status_code=404, detail="Device not found")
    return {"message": "Device deleted"}