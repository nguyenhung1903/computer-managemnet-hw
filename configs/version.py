import os
from utils.general import dict_to_namespace

verParams = {
    "TITLE": "Computer Management",
    "DESCRIPTION": "Centralized LAN workstation monitoring and remote power control system powered by ESP32 relay controllers and real-time telemetry.",
    "VERSION": "2027.01.01",
}

verParams = dict_to_namespace(verParams)