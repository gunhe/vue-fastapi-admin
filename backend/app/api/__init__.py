from fastapi import APIRouter

from .v1 import v1_router
from .plate_recognition.router import plate_router

api_router = APIRouter()
api_router.include_router(v1_router, prefix="/v1")
api_router.include_router(plate_router, prefix="/v101/plate")


__all__ = ["api_router"]
