# http://192.168.123.113/api/v1/status
import requests

url = "http://192.168.123.113/api/v1/status"

try:
    response = requests.get(url, timeout=5)
    response.raise_for_status()  # Raises an error for 4xx/5xx status codes

    # If the endpoint returns JSON:
    print(response.json())
except requests.exceptions.RequestException as e:
    print(f"Request failed: {e}")