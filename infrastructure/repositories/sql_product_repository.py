from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.product import Product
from domain.repositories.product_repository import IProductRepository
from infrastructure.models.product_model import ProductModel


class SQLProductRepository(IProductRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, product_id: int) -> Product | None:
        db_product = await self._session.get(ProductModel, product_id)
        if db_product is None:
            return None
        return Product(
            id=db_product.id,
            name=db_product.name,
            description=db_product.description,
            price=db_product.price,
        )
