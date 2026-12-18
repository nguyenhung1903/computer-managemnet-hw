from typing import Literal, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from core.security import require_user
from services.device_service import (
    control_device_power,
    delete_device,
    get_all_devices_live,
    get_device_by_id,
    rename_device,
    scan_lan_and_save,
    control_device_fan,
)
from services.log_service import add_log

from services.socket_service import send_command_to_device

router = APIRouter()


class RenameDeviceRequest(BaseModel):
    name: str = Field(min_length=1, max_length=60)


class PowerControlRequest(BaseModel):
    action: Literal["power_on", "software_off", "force_off"] = "power_on"
    duration: Optional[int] = Field(default=None, ge=100, le=15000)

class FanControlRequest(BaseModel):
    state: Literal["ON", "OFF"]


@router.get("")
async def list_devices(_: str = Depends(require_user)):
    return {"devices": get_all_devices_live()}


@router.post("/scan")
async def scan_devices(username: str = Depends(require_user)):
    result = scan_lan_and_save()
    add_log(
        actor=username,
        action="SCAN_LAN",
        target=result["subnet"],
        status="SUCCESS",
        message=f"Found {result['found_count']} ESP32(s), added {result['new_added']} new",
    )
    return result

@router.post("/{device_id}/power")
async def power_device(
    device_id: int,
    data: PowerControlRequest,
    username: str = Depends(require_user),
):
    device = get_device_by_id(device_id)
    target = f"{device['name']} ({device['ip']})" if device else f"Device #{device_id}"

    # if data.action == "software_off":
        
    #     add_log(username, "SOFTWARE_OFF", target, "FAILED", "Socket service not connected yet")
    #     raise HTTPException(
    #         status_code=503,
    #         detail="Socket service is not connected yet. Software shutdown is unavailable.",
    #     )
    
    if data.action == "software_off":
        sent = await send_command_to_device(
            command={"cmd": "shutdown"},
            device_id=device_id,
            esp_ip=device["ip"] if device else None,
        )
        if not sent:
            add_log(username, "SOFTWARE_OFF", target, "FAILED", "Agent socket is not connected")
            raise HTTPException(
                status_code=503,
                detail="PC agent is not connected via socket. Software shutdown is unavailable.",
            )
        add_log(username, "SOFTWARE_OFF", target, "SUCCESS", "Sent shutdown command via socket")
        return {"ok": True, "ip": device["ip"], "action": "software_off"}

    relay_action = "force_off" if data.action == "force_off" else "power"
    result = control_device_power(device_id, relay_action)
    action_name = data.action.upper()

    if not result.get("ok"):
        add_log(username, action_name, target, "FAILED", result.get("detail", "Power command failed"))
        raise HTTPException(
            status_code=result.get("status_code", 502),
            detail=result.get("detail", "Power command failed"),
        )

    add_log(username, action_name, target, "SUCCESS", f"Sent {data.action} command to ESP32")
    return result

@router.put("/{device_id}/fan")
async def control_fan(
    device_id: int,
    data: FanControlRequest,
    username: str = Depends(require_user),
):
    device = get_device_by_id(device_id)
    target = f"{device['name']} ({device['ip']})" if device else f"Device #{device_id}"
    action_name = f"FAN_{data.state}"

    result = control_device_fan(device_id, data.state)
    if not result.get("ok"):
        add_log(username, action_name, target, "FAILED", result.get("detail", "Fan control failed"))
        raise HTTPException(
            status_code=result.get("status_code", 502),
            detail=result.get("detail", "Fan control failed"),
        )

    add_log(username, action_name, target, "SUCCESS", f"Set Relay 2 fan to {data.state}")
    return result


@router.patch("/{device_id}")
async def update_device_name(
    device_id: int,
    data: RenameDeviceRequest,
    username: str = Depends(require_user),
):
    new_name = data.name.strip()
    if not new_name:
        raise HTTPException(status_code=422, detail="Device name cannot be empty")
    device = get_device_by_id(device_id)
    if not device or not rename_device(device_id, new_name):
        raise HTTPException(status_code=404, detail="Device not found")

    add_log(username, "RENAME", device["ip"], "SUCCESS", f"Renamed '{device['name']}' to '{new_name}'")
    return {"id": device_id, "name": new_name}


@router.delete("/{device_id}")
async def remove_device(device_id: int, username: str = Depends(require_user)):
    device = get_device_by_id(device_id)
    if not device or not delete_device(device_id):
        raise HTTPException(status_code=404, detail="Device not found")

    add_log(username, "DELETE", f"{device['name']} ({device['ip']})", "SUCCESS", "Removed device from database")
    return {"message": "Device deleted"}