import os
from utils.general import dict_to_namespace
from dotenv import load_dotenv
load_dotenv()

envParams = {
    "ENV": os.getenv("ENV"), # production / dev
    "APP":{
        "HOST": os.getenv("APP_HOST"),
        "PORT": int(os.getenv("APP_PORT")),
        "DEBUG": bool(os.getenv("APP_DEBUG", False)),
        
        
        "STATIC_DIR": os.getenv("APP_STATIC_DIR"),
        
        "SECRET_KEY": os.getenv("APP_SECRET_KEY"),
        "ALGORITHM": os.getenv("APP_ALGORITHM", "HS256"),
        "ACCESS_TOKEN_EXPIRE_MINUTES": int(os.getenv("APP_ACCESS_TOKEN_EXPIRE_MINUTES", 60)),
    },
    
    "SOCKET": {
        "HOST": os.getenv("SOCKET_HOST"),
        "PORT": os.getenv("SOCKET_PORT"),
        "TIMEOUT": int(os.getenv("SOCKET_TIMEOUT_SEC")),
        "MAX_LINE_BYTES": int(os.getenv("SOCKET_MAX_LINE_BYTES")),
        "AUTH_TOKEN": os.getenv("SOCKET_AUTH_TOKEN"),
    },
    
    "DATABASE": {
        "PATH": os.getenv("DB_PATH"),
    },
    
    "SUBNET": {
        "PC_MANAGEMENT": os.getenv("PC_MANAGEMENT_SUBNET_CIDR", None),
    },
    
    "TIMEZONE": "Asia/Ho_Chi_Minh",
}

envParams = dict_to_namespace(envParams)