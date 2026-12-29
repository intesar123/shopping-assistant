from domain.entities.product import Product
from domain.repositories.product_repository import IProductRepository


class ProductService:
    def __init__(self, product_repository: IProductRepository) -> None:
        self._product_repository = product_repository

    async def get_by_id(self, product_id: int) -> Product | None:
        return await self._product_repository.get_by_id(product_id)

    async def search(self, query: str) -> list[Product]:
        return await self._product_repository.search(query)
    async def get_active(self) -> list[Product]:
        return await self._product_repository.get_active()
    async def add_embedding(self) -> None:
        await self._product_repository.add_embedding()
    async def search_by_embedding(self, search_text: str) -> list[Product]:
        return await self._product_repository.search_by_embedding(search_text)

