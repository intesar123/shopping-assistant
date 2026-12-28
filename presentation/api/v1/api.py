from fastapi import APIRouter

from .products import app as products_router

api_router = APIRouter(
    prefix="/api/v1",
    tags=["api v1"],
)
api_router.include_router(products_router)