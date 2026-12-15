from fastapi import APIRouter
from .endpoints import auth, devices, logs

router = APIRouter()
router.include_router(auth.router, prefix="/auth", tags=["Auth"])
router.include_router(devices.router, prefix="/devices", tags=["Devices"])
router.include_router(logs.router, prefix="/logs", tags=["logs"])