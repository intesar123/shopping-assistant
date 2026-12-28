from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from application.services.product_service import ProductService
from infrastructure.database import get_db_session
from infrastructure.repositories.sql_product_repository import SQLProductRepository

# why Annotated? It lets us attach FastAPI dependency metadata to a type for reuse in route signatures.
sessionDep = Annotated[AsyncSession, Depends(get_db_session)]


async def get_product_service(session: sessionDep) -> ProductService:
    return ProductService(SQLProductRepository(session))


productServiceDep = Annotated[ProductService, Depends(get_product_service)]