from fastapi import APIRouter

from .chat import router as chat_router
from .products import app as products_router

api_router = APIRouter(
    prefix="/api/v1",
    tags=["api v1"],
)
api_router.include_router(products_router)
api_router.include_router(chat_router)