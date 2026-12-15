import re
from fastapi import APIRouter, HTTPException, Response, Depends, status
from pydantic import BaseModel, Field, field_validator
from core.security import create_access_token, require_user
from services.auth_service import authenticate_user, create_initial_user, has_any_user

router = APIRouter()

class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 3:
            raise ValueError("Username must be at least 3 characters long")
        if not re.fullmatch(r"[A-Za-z0-9]+", v):
            raise ValueError("Username must contain only letters and numbers")
        return v

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if not re.search(r"[^A-Za-z0-9\s]", v):
            raise ValueError("Password must contain at least 1 special character")
        return v
class LoginRequest(BaseModel):
    username: str
    password: str

@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(data: RegisterRequest):
    if has_any_user():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="System account has already been initialized",
        )

    username = data.username.strip()
    if len(username) < 3:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Username must be at least 3 non-space characters",
        )

    created = create_initial_user(username, data.password)
    if not created:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Registration is disabled",
        )

    return {"message": "User created successfully"}

@router.post("/login")
async def login(data: LoginRequest, response: Response):
    user = authenticate_user(data.username.strip(), data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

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
    return {"message": "Logged out"}

@router.get("/me")
async def me(username: str = Depends(require_user)):
    return {"username": username}