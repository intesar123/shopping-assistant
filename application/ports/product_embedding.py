
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class EmbeddingResult:
    vectors: list[list[float]]
    model: str
    total_tokens: int

class ProductEmbeddingServicePort(ABC):

    @abstractmethod
    async def embed_product(self, data: str, dimension: int | None = None) -> list[float]:
        pass
    @abstractmethod
    async def embed_texts(self, texts: list[str], * , batch_size: int = 512, dimension: int | None = None) -> EmbeddingResult:
        pass