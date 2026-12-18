import asyncio
import hmac
import json
import logging
import math
import threading
import time
from typing import Any, Dict, Optional

from configs import envParams

logger = logging.getLogger("socket_service")

_lock = threading.Lock()
_metrics_by_esp_ip: Dict[str, Dict[str, Any]] = {}
_metrics_by_device_id: Dict[int, Dict[str, Any]] = {}
_writers_by_esp_ip: Dict[str, asyncio.StreamWriter] = {}
_writers_by_device_id: Dict[int, asyncio.StreamWriter] = {}

_server: Optional[asyncio.base_events.Server] = None


def _empty_metrics() -> Dict[str, Any]:
    return {
        "status": "loading",
        "cpu_info": None,
        "total_ram": None,
        "cpu_load": None,
        "mem_load": None,
        "network_traffic": None,
    }


def _normalize_metrics(payload: Dict[str, Any]) -> Dict[str, Any]:
    raw_cpu_load = payload.get("cpu_load")
    cpu_load: Optional[float] = None
    if (
        isinstance(raw_cpu_load, (int, float))
        and not isinstance(raw_cpu_load, bool)
        and math.isfinite(float(raw_cpu_load))
    ):
        cpu_load = round(float(raw_cpu_load), 1)

    raw_traffic = payload.get("network_traffic")
    network_traffic: Optional[Dict[str, str]] = None
    if isinstance(raw_traffic, dict):
        up = raw_traffic.get("up")
        down = raw_traffic.get("down")
        if up is not None or down is not None:
            network_traffic = {
                "up": str(up) if up is not None else "-",
                "down": str(down) if down is not None else "-",
            }

    cpu_info = payload.get("cpu_info")
    total_ram = payload.get("total_ram")
    mem_load = payload.get("mem_load")

    return {
        "status": "connected",
        "cpu_info": str(cpu_info).strip() if cpu_info is not None else None,
        "total_ram": str(total_ram).strip() if total_ram is not None else None,
        "cpu_load": cpu_load,
        "mem_load": str(mem_load).strip() if mem_load is not None else None,
        "network_traffic": network_traffic,
        "updated_at": time.monotonic(),
    }


def _is_valid_token(payload: Dict[str, Any]) -> bool:
    expected = envParams.SOCKET.AUTH_TOKEN
    if not expected:
        return True
    provided = payload.get("token")
    if not isinstance(provided, str):
        return False
    return hmac.compare_digest(provided, expected)


def _save_metrics(
    esp_ip: Optional[str],
    device_id: Optional[int],
    metrics: Dict[str, Any],
) -> None:
    with _lock:
        if esp_ip:
            _metrics_by_esp_ip[esp_ip] = metrics
        if device_id is not None:
            _metrics_by_device_id[device_id] = metrics


def _clear_connection(
    writer: asyncio.StreamWriter,
    esp_ip: Optional[str],
    device_id: Optional[int],
) -> None:
    if esp_ip and _writers_by_esp_ip.get(esp_ip) is writer:
        del _writers_by_esp_ip[esp_ip]
        with _lock:
            _metrics_by_esp_ip.pop(esp_ip, None)

    if device_id is not None and _writers_by_device_id.get(device_id) is writer:
        del _writers_by_device_id[device_id]
        with _lock:
            _metrics_by_device_id.pop(device_id, None)


def get_socket_metrics(
    device_id: Optional[int] = None,
    esp_ip: Optional[str] = None,
) -> Dict[str, Any]:
    now = time.monotonic()
    entry: Optional[Dict[str, Any]] = None

    with _lock:
        if device_id is not None and device_id in _metrics_by_device_id:
            entry = _metrics_by_device_id[device_id]
        elif esp_ip and esp_ip in _metrics_by_esp_ip:
            entry = _metrics_by_esp_ip[esp_ip]

        if not entry or (now - entry.get("updated_at", 0)) > envParams.SOCKET.TIMEOUT:
            return _empty_metrics()

        return {
            "status": "connected",
            "cpu_info": entry["cpu_info"],
            "total_ram": entry["total_ram"],
            "cpu_load": entry["cpu_load"],
            "mem_load": entry["mem_load"],
            "network_traffic": (
                dict(entry["network_traffic"]) if entry["network_traffic"] else None
            ),
        }


async def send_command_to_device(
    command: Dict[str, Any],
    device_id: Optional[int] = None,
    esp_ip: Optional[str] = None,
) -> bool:
    writer: Optional[asyncio.StreamWriter] = None
    if device_id is not None and device_id in _writers_by_device_id:
        writer = _writers_by_device_id[device_id]
    elif esp_ip and esp_ip in _writers_by_esp_ip:
        writer = _writers_by_esp_ip[esp_ip]

    if not writer or writer.is_closing():
        return False

    try:
        raw = (json.dumps(command) + "\n").encode("utf-8")
        writer.write(raw)
        await writer.drain()
        return True
    except Exception as exc:
        logger.warning("Failed to send command to agent: %s", exc)
        return False


async def _handle_client(
    reader: asyncio.StreamReader,
    writer: asyncio.StreamWriter,
) -> None:
    peer = writer.get_extra_info("peername")
    last_esp_ip: Optional[str] = None
    last_device_id: Optional[int] = None

    logger.info("Agent connected: %s", peer)
    try:
        while True:
            try:
                line = await asyncio.wait_for(
                    reader.readline(),
                    timeout=envParams.SOCKET.TIMEOUT,
                )
            except asyncio.TimeoutError:
                logger.info("Agent timed out: %s", peer)
                break
            except asyncio.LimitOverrunError:
                logger.warning("Agent sent oversized line: %s", peer)
                break

            if not line:
                break

            try:
                payload = json.loads(line.decode("utf-8").strip())
            except (UnicodeDecodeError, json.JSONDecodeError):
                logger.warning("Invalid JSON from agent %s", peer)
                continue

            if not isinstance(payload, dict):
                continue

            if not _is_valid_token(payload):
                logger.warning("Unauthorized agent %s", peer)
                break

            raw_esp_ip = payload.get("esp_ip")
            esp_ip = raw_esp_ip.strip() if isinstance(raw_esp_ip, str) and raw_esp_ip.strip() else last_esp_ip

            raw_device_id = payload.get("device_id")
            if isinstance(raw_device_id, int) and not isinstance(raw_device_id, bool):
                device_id: Optional[int] = raw_device_id
            else:
                device_id = last_device_id

            if not esp_ip and device_id is None:
                logger.warning("Agent %s missing esp_ip and device_id", peer)
                continue

            if last_esp_ip and last_esp_ip != esp_ip:
                _clear_connection(writer, last_esp_ip, None)
            if last_device_id is not None and last_device_id != device_id:
                _clear_connection(writer, None, last_device_id)

            last_esp_ip = esp_ip
            last_device_id = device_id

            if esp_ip:
                _writers_by_esp_ip[esp_ip] = writer
            if device_id is not None:
                _writers_by_device_id[device_id] = writer

            metrics = _normalize_metrics(payload)
            _save_metrics(esp_ip, device_id, metrics)
    except Exception as exc:
        logger.warning("Agent connection error (%s): %s", peer, exc)
    finally:
        _clear_connection(writer, last_esp_ip, last_device_id)
        try:
            writer.close()
            await writer.wait_closed()
        except Exception:
            pass
        logger.info("Agent disconnected: %s", peer)


async def start_socket_server() -> None:
    global _server
    if _server is not None:
        return
    _server = await asyncio.start_server(
        _handle_client,
        host=envParams.SOCKET.HOST,
        port=envParams.SOCKET.PORT,
        limit=envParams.SOCKET.MAX_LINE_BYTES,
    )
    logger.info(
        "Telemetry socket server listening on %s:%s",
        envParams.SOCKET.HOST,
        envParams.SOCKET.PORT,
    )


async def stop_socket_server() -> None:
    global _server
    writers = list(set(_writers_by_esp_ip.values()) | set(_writers_by_device_id.values()))
    for writer in writers:
        try:
            writer.close()
            await writer.wait_closed()
        except Exception:
            pass

    if _server is not None:
        _server.close()
        await _server.wait_closed()
        _server = None

    _writers_by_esp_ip.clear()
    _writers_by_device_id.clear()
    with _lock:
        _metrics_by_esp_ip.clear()
        _metrics_by_device_id.clear()
    logger.info("Telemetry socket server stopped")