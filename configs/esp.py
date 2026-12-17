import os
from utils.general import dict_to_namespace

espParams = {
    "STATUS_PATH": "/api/v1/status",
    "POWER": {
        "PATH": "/api/v1/relays/1/press",
        "METHOD": "POST",
        "DURATION": 500,
    },
    "FORCE_OFF": {
        "PATH": "/api/v1/relays/1/press",
        "METHOD": "POST",
        "DURATION": 5000,
    },
    
    "FAN": {
        "PATH": "/api/v1/relays/2",
        "METHOD": "PUT"
    },
    
    "PROBE_TIMEOUT": 0.8,
    "CONTROL_TIMEOUT": 4.0,
}

espParams = dict_to_namespace(espParams)