import os
from utils.general import dict_to_namespace

espParams = {
    "STATUS_PATH": "/api/v1/status",
    "POWER": {
        "PATH": "/api/v1/relays/1/press",
        "METHOD": "POST",
    },
    "FORCE_OFF": {
        "PATH": "/api/v1/relays/1/press",
        "METHOD": "POST",
        "TIME": 5000,
    },
    "PROBE_TIMEOUT": 0.8,
    "CONTROL_TIMEOUT": 4.0,
}

espParams = dict_to_namespace(espParams)