import json
import socket
import time

SERVER_HOST = "127.0.0.1"
SERVER_PORT = 9001
ESP_IP = "192.168.123.113"

with socket.create_connection((SERVER_HOST, SERVER_PORT), timeout=5) as sock:
    while True:
        payload = {
            "esp_ip": ESP_IP,
            "cpu_info": "Intel Core i5-12400 (12T)",
            "total_ram": "16.0 GB",
            "cpu_load": 18.4,
            "mem_load": "6.2 GB",
            "network_traffic": {"up": "125 KB/s", "down": "2.4 MB/s"},
        }
        sock.sendall((json.dumps(payload) + "\n").encode("utf-8"))
        time.sleep(2)