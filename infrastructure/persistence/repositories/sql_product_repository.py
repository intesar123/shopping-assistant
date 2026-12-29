from sqlalchemy import cast, func, literal, literal_column, select
from sqlalchemy.ext.asyncio import AsyncSession

from application.ports.product_embedding import ProductEmbeddingServicePort
from domain.entities.product import Product
from domain.repositories.product_repository import IProductRepository
from infrastructure.persistence.models.product_model import (
    PRODUCT_EMBEDDING_DIMENSIONS,
    ProductModel,
    Vector,
)


class SQLProductRepository(IProductRepository):
    def __init__(
        self, session: AsyncSession, embedding_service: ProductEmbeddingServicePort
    ) -> None:
        self._session = session
        self._embedding_service = embedding_service

    async def get_by_id(self, product_id: int) -> Product | None:
        db_product = await self._session.get(ProductModel, product_id)
        if db_product is None:
            return None
        return Product(
            id=db_product.id,
            name=db_product.name,
            description=db_product.description,
            price=db_product.price,
            isActive=db_product.isActive,
            embedding=db_product.embedding,
        )

    async def search(self, query: str) -> list[Product]:
        result = await self._session.execute(
            select(ProductModel).where(ProductModel.name.ilike(f"%{query}%"))
        )
        return [
            Product(
                id=db_product.id,
                name=db_product.name,
                description=db_product.description,
                price=db_product.price,
                isActive=db_product.isActive,
                embedding=db_product.embedding,
            )
            for db_product in result.scalars().all()
        ]

    async def get_active(self) -> list[Product]:
        result = await self._session.execute(
            select(ProductModel).where(ProductModel.isActive == True)
        )
        if result is None:
            return []
        return [
            Product(
                id=db_product.id,
                name=db_product.name,
                description=db_product.description,
                price=db_product.price,
                isActive=db_product.isActive,
                embedding=db_product.embedding,
            )
            for db_product in result.scalars().all()
        ]
    async def add_embedding(self) -> None:
        result = await self._session.execute(
            select(ProductModel).where(ProductModel.embedding == None)
        )
        for db_product in result.scalars().all():
            db_product.embedding = await self._embedding_service.embed_product(f"name: {db_product.name} description: {db_product.description}")
            self._session.add(db_product)
        await self._session.commit()

    async def search_by_embedding(self, search_text: str) -> list[Product]:
        embedding = await self._embedding_service.embed_product(search_text)
        vector_type = Vector(PRODUCT_EMBEDDING_DIMENSIONS)
        query_vector = cast(literal(embedding, type_=vector_type), vector_type)
        distance = func.vector_distance(
            literal_column("'cosine'"), ProductModel.embedding, query_vector
        )
        result = await self._session.execute(
            select(ProductModel)
            .where(ProductModel.embedding.is_not(None))
            .order_by(distance)
        )
        return [
            Product(
                id=db_product.id,
                name=db_product.name,
                description=db_product.description,
                price=db_product.price,
                isActive=db_product.isActive,
                embedding=None,
            )
            for db_product in result.scalars().all()
        ]
