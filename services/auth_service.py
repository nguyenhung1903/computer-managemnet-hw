import bcrypt
from typing import Optional

FAKE_USERS = {
    "admin": bcrypt.hashpw(b"123456", bcrypt.gensalt()).decode()
}

def authenticate_user(username: str, password: str) -> Optional[str]:
    hashed_pw = FAKE_USERS.get(username)
    if not hashed_pw:
        return None
    if not bcrypt.checkpw(password.encode(), hashed_pw.encode()):
        return None
    return username