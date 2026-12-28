from openai import AsyncOpenAI

from application.ports.product_embedding import (
    EmbeddingResult,
    ProductEmbeddingServicePort,
)


class OpenAiProductEmbeddingService(ProductEmbeddingServicePort):
    def __init__(self, client: AsyncOpenAI, embedding_model: str,default_dimension: int):
        self.client = client
        self.embedding_model = embedding_model
        self.default_dimension = default_dimension

    async def embed_product(self, data: str, dimension: int | None = None) -> list[float]:
        # what does strip() do?
        # It removes leading and trailing whitespace from the input string.
        cleaned_data = data.strip()
        if not cleaned_data:
            raise ValueError("Input data cannot be empty or whitespace only.")
        result = await self.embed_texts([cleaned_data], batch_size=1, dimension=dimension)
        if not result.vectors:
            raise ValueError("Embedding provider returned no vectors.")
        return result.vectors[0]

    async def embed_texts(self, texts: list[str], * , batch_size: int = 512, dimension: int | None = None) -> EmbeddingResult:
        if not texts:
            return EmbeddingResult(vectors=[], model=self.embedding_model, total_tokens=0)

        cleaned_texts = [text.strip() for text in texts if text.strip()]

        if any(not text for text in cleaned_texts):
            raise ValueError("Input texts cannot contain empty or whitespace only strings.")

        dims = dimension if dimension is not None else self.default_dimension
        vectors: list[list[float]] = []
        total_tokens = 0

        for start in range(0, len(cleaned_texts), batch_size):
            batch = cleaned_texts[start:start + batch_size]
            response = await self.client.embeddings.create(
                model=self.embedding_model,
                input=batch,
                encoding_format="float",
                dimensions=dims,
            )
            ordered = sorted(response.data, key=lambda x: x.index)
            vectors.extend(item.embedding for item in ordered)
            total_tokens += sum(len(text.split()) for text in batch)

        return EmbeddingResult(vectors=vectors, model=response.model, total_tokens=total_tokens)