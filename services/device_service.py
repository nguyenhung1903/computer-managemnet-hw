import ipaddress
import json
import socket
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from core.database import get_connection
from configs import espParams, envParams
from services.socket_service import get_socket_metrics

def get_local_subnet() -> ipaddress.IPv4Network:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
    except Exception:
        local_ip = "192.168.1.1"
    finally:
        s.close()
    return ipaddress.IPv4Network(f"{local_ip}/24", strict=False)


def probe_esp32(ip: str) -> Optional[Dict[str, Any]]:
    url = f"http://{ip}{espParams.STATUS_PATH}"
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=espParams.PROBE_TIMEOUT) as resp:
            if resp.status != 200:
                return None
            payload = json.loads(resp.read().decode("utf-8"))

        if payload.get("success") is True and isinstance(payload.get("data"), dict):
            data = payload["data"]
            if "pc" in data and "device" in data:
                return data
    except Exception:
        return None
    return None


def scan_lan_and_save() -> Dict[str, Any]:
    # subnet = get_local_subnet()
    if envParams.SUBNET.PC_MANAGEMENT != None:
        subnet = ipaddress.IPv4Network(envParams.SUBNET.PC_MANAGEMENT, strict=False)
    else:
        subnet = get_local_subnet()
        
    hosts = [str(ip) for ip in subnet.hosts()]
    found_devices: List[Dict[str, Any]] = []

    with ThreadPoolExecutor(max_workers=64) as executor:
        future_to_ip = {executor.submit(probe_esp32, ip): ip for ip in hosts}
        for future in as_completed(future_to_ip):
            probed_ip = future_to_ip[future]
            data = future.result()
            if data:
                wifi_ip = data.get("device", {}).get("wifi", {}).get("ip") or probed_ip
                found_devices.append({"ip": wifi_ip, "data": data})

    now = datetime.now(timezone.utc).isoformat()
    new_added = 0

    with get_connection() as conn:
        existing_rows = conn.execute("SELECT ip FROM devices").fetchall()
        existing_ips = {row["ip"] for row in existing_rows}

        for item in found_devices:
            ip = item["ip"]
            pc_status = item["data"].get("pc", {}).get("status", "UNKNOWN")
            uptime = int(item["data"].get("device", {}).get("uptime", 0))

            if ip not in existing_ips:
                last_octet = ip.split(".")[-1]
                default_name = f"PC-{last_octet}"
                conn.execute(
                    """
                    INSERT INTO devices (name, ip, pc_status, uptime, last_seen, create_time, update_time)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (default_name, ip, pc_status, uptime, now, now, now),
                )
                existing_ips.add(ip)
                new_added += 1
            else:
                conn.execute(
                    """
                    UPDATE devices
                    SET pc_status = ?, uptime = ?, last_seen = ?, update_time = ?
                    WHERE ip = ?
                    """,
                    (pc_status, uptime, now, now, ip),
                )
        conn.commit()

    return {
        "subnet": str(subnet),
        "found_count": len(found_devices),
        "new_added": new_added,
    }


def get_all_devices_live() -> List[Dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM devices ORDER BY id ASC").fetchall()

    devices = [dict(row) for row in rows]
    if not devices:
        return []

    live_map: Dict[str, Optional[Dict[str, Any]]] = {}
    with ThreadPoolExecutor(max_workers=20) as executor:
        future_to_ip = {executor.submit(probe_esp32, d["ip"]): d["ip"] for d in devices}
        for future in as_completed(future_to_ip):
            ip = future_to_ip[future]
            live_map[ip] = future.result()

    now = datetime.now(timezone.utc).isoformat()
    results: List[Dict[str, Any]] = []

    with get_connection() as conn:
        for d in devices:
            ip = d["ip"]
            live_data = live_map.get(ip)

            if live_data:
                pc_status = live_data.get("pc", {}).get("status", "UNKNOWN")
                uptime = int(live_data.get("device", {}).get("uptime", 0))
                relays = live_data.get("relays", {})
                wifi_connected = live_data.get("device", {}).get("wifi", {}).get("connected", True)

                conn.execute(
                    """
                    UPDATE devices
                    SET pc_status = ?, uptime = ?, last_seen = ?, update_time = ?
                    WHERE id = ?
                    """,
                    (pc_status, uptime, now, now, d["id"]),
                )
            else:
                pc_status = "UNREACHABLE"
                uptime = d["uptime"]
                relays = {}
                wifi_connected = False

            results.append({
                "id": d["id"],
                "name": d["name"],
                "ip": ip,
                "pc_status": pc_status,
                "uptime": uptime,
                "wifi_connected": wifi_connected,
                "relays": relays,
                "last_seen": now if live_data else d["last_seen"],
                # # Dữ liệu từ Socket Service (tạm để loading)
                # "socket_metrics": {
                #     "status": "loading",
                #     "cpu_info": None,
                #     "total_ram": None,
                #     "cpu_load": None,
                #     "mem_load": None,
                #     "network_traffic": None,
                # },
                
                "socket_metrics": get_socket_metrics(device_id=d["id"], esp_ip=ip),
            })
        conn.commit()

    return results

def get_device_by_id(device_id: int) -> Optional[Dict[str, Any]]:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM devices WHERE id = ?", (device_id,)).fetchone()
    return dict(row) if row else None


def rename_device(device_id: int, new_name: str) -> bool:
    now = datetime.now(timezone.utc).isoformat()
    with get_connection() as conn:
        cursor = conn.execute(
            "UPDATE devices SET name = ?, update_time = ? WHERE id = ?",
            (new_name, now, device_id),
        )
        conn.commit()
        return cursor.rowcount > 0


def delete_device(device_id: int) -> bool:
    with get_connection() as conn:
        cursor = conn.execute("DELETE FROM devices WHERE id = ?", (device_id,))
        conn.commit()
        return cursor.rowcount > 0


def control_device_power(device_id: int, action: str = "power") -> Dict[str, Any]:
    device = get_device_by_id(device_id)
    if not device:
        return {"ok": False, "status_code": 404, "detail": "Device not found"}

    setting_action = espParams.FORCE_OFF if action == "force_off" else espParams.POWER
    url = f"http://{device['ip']}{setting_action.PATH}"
    timeout = max(espParams.CONTROL_TIMEOUT, (setting_action.DURATION / 1000.0) + 3.0)

    try:
        payload = json.dumps({"duration": setting_action.DURATION}).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            method=setting_action.METHOD,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
            try:
                body = json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                body = {"raw": raw}

            if 200 <= resp.status < 300:
                return {"ok": True, "ip": device["ip"], "action": action, "esp32_response": body}
            return {"ok": False, "status_code": 502, "detail": f"ESP32 returned HTTP {resp.status}"}
    except Exception as exc:
        return {"ok": False, "status_code": 502, "detail": f"Failed to reach ESP32 ({device['ip']}): {exc}"}
    
def control_device_fan(device_id: int, state: str) -> Dict[str, Any]:
    device = get_device_by_id(device_id)
    if not device:
        return {"ok": False, "status_code": 404, "detail": "Device not found"}

    target_state = state.upper()
    if target_state not in ("ON", "OFF"):
        return {"ok": False, "status_code": 400, "detail": "Invalid fan state"}

    url = f"http://{device['ip']}{espParams.FAN.PATH}"

    target_state = True if target_state == "ON" else False
    
    try:
        payload = json.dumps({"state": target_state}).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            method=espParams.FAN.METHOD,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )
        
        with urllib.request.urlopen(req, timeout=espParams.CONTROL_TIMEOUT) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
            try:
                body = json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                body = {"raw": raw}
            
            
            
            if 200 <= resp.status < 300:
                return {
                    "ok": True,
                    "ip": device["ip"],
                    "state": target_state,
                    "esp32_response": body,
                }
            return {
                "ok": False,
                "status_code": 502,
                "detail": f"ESP32 returned HTTP {resp.status}",
            }
    except Exception as exc:
        return {
            "ok": False,
            "status_code": 502,
            "detail": f"Failed to reach ESP32 ({device['ip']}): {exc}",
        }