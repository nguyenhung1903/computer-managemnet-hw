from fastapi import APIRouter
from .endpoints import auth, devices

router = APIRouter()
router.include_router(auth.router, prefix="/auth", tags=["Auth"])
router.include_router(devices.router, prefix="/devices", tags=["Devices"])