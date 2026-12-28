from typing import Protocol

from domain.entities.product import Product


class IProductRepository(Protocol):
    async def get_by_id(self, product_id: int) -> Product | None: ...