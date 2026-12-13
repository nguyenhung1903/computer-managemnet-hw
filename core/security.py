from datetime import datetime, timedelta, timezone
from typing import Optional
import jwt
from fastapi import Request, HTTPException, status
from configs import envParams

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=envParams.APP.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, envParams.APP.SECRET_KEY, algorithm=envParams.APP.ALGORITHM)

def get_current_user(request: Request) -> Optional[str]:
    auth_header = request.headers.get("Authorization")
    token = None
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ")[1]
    if not token:
        token = request.cookies.get("access_token")

    if not token:
        return None
    try:
        payload = jwt.decode(token, envParams.APP.SECRET_KEY, algorithms=[envParams.APP.ALGORITHM])
        return payload.get("sub")
    except jwt.PyJWTError:
        return None

def require_user(request: Request) -> str:
    user = get_current_user(request)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Please login")
    return user