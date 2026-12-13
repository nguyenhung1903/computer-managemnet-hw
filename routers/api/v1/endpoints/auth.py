from fastapi import APIRouter, HTTPException, Response, Depends
from pydantic import BaseModel
from core.security import create_access_token, require_user
from services.auth_service import authenticate_user

router = APIRouter()

class LoginRequest(BaseModel):
    username: str
    password: str

@router.post("/login")
async def login(data: LoginRequest, response: Response):
    user = authenticate_user(data.username, data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Sai tài khoản hoặc mật khẩu")

    token = create_access_token({"sub": user})
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        samesite="lax",
        max_age=3600,
    )
    return {"access_token": token, "token_type": "bearer"}

@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie("access_token")
    return {"message": "Đã đăng xuất"}

@router.get("/me")
async def me(username: str = Depends(require_user)):
    return {"username": username}