from domain.entities.product import Product
from domain.repositories.product_repository import IProductRepository


class ProductService:
    def __init__(self, product_repository: IProductRepository) -> None:
        self._product_repository = product_repository

    async def get_by_id(self, product_id: int) -> Product | None:
        return await self._product_repository.get_by_id(product_id)

