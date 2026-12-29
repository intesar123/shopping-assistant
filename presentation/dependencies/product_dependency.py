from typing import Annotated

from fastapi import Depends, Request
from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import AsyncSession

from application.ports.product_embedding import ProductEmbeddingServicePort
from application.services.product_service import ProductService
from infrastructure.persistence.database import get_db_session
from infrastructure.persistence.repositories.sql_product_repository import (
    SQLProductRepository,
)

# why Annotated? It lets us attach FastAPI dependency metadata to a type for reuse in route signatures.
sessionDep = Annotated[AsyncSession, Depends(get_db_session)]


async def get_embedding_service(request: Request) -> ProductEmbeddingServicePort:
    return request.app.state.embedding_service


embeddingServiceDep = Annotated[ProductEmbeddingServicePort, Depends(get_embedding_service)]


async def get_product_service(
    session: sessionDep, embedding_service: embeddingServiceDep
) -> ProductService:
    return ProductService(SQLProductRepository(session, embedding_service))


productServiceDep = Annotated[ProductService, Depends(get_product_service)]

async def get_chat_service(request: Request) -> AsyncOpenAI:
    return request.app.state.chat_client

chatServiceDep = Annotated[AsyncOpenAI, Depends(get_chat_service)]