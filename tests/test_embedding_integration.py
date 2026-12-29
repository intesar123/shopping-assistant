import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient
from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import AsyncSession

with patch.dict(
    "os.environ",
    {
        "SQL_SERVER": "localhost",
        "SQL_PORT": "1433",
        "SQL_DATABASE": "test",
        "SQL_USERNAME": "test",
        "SQL_PASSWORD": "test",
        "SQL_DRIVER": "ODBC Driver 18 for SQL Server",
        "OPENAI_API_KEY": "test",
        "OPENAI_BASE_URL": "https://example.invalid/v1",
        "OPENAI_EMBEDDING_MODEL": "test-model",
        "OPENAI_TIMEOUT": "10",
        "OPENAI_EMBEDDING_DIMENSIONS": "1536",
        "OPENAI_CHAT_KEY": "test-chat",
        "OPENAI_CHAT_URL": "https://chat.example.invalid/v1",
        "OPENAI_CHAT_MODEL": "chat-model",
    },
):
    from infrastructure.ai.product_embedding import OpenAiProductEmbeddingService
    from infrastructure.persistence.database import get_db_session
    from presentation.api.v1.api import api_router
    from presentation.dependencies.product_dependency import get_product_service


class EmbeddingDependencyTests(unittest.TestCase):
    def test_chat_endpoint_uses_shared_client_and_configured_model(self):
        product = SimpleNamespace(
            id=1, name="Shirt", description="Cotton shirt", price=12.0
        )
        service = SimpleNamespace(
            search_by_embedding=AsyncMock(return_value=[product])
        )
        completion = AsyncMock(
            return_value=SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content="A cotton shirt."))]
            )
        )
        chat_client = SimpleNamespace(
            chat=SimpleNamespace(completions=SimpleNamespace(create=completion))
        )
        app = FastAPI()
        app.include_router(api_router)
        app.state.chat_client = chat_client
        app.dependency_overrides[get_product_service] = lambda: service

        with patch("presentation.api.v1.chat.settings", SimpleNamespace(openai_chat_model="chat-model")):
            with TestClient(app) as client:
                response = client.post("/api/v1/chat", json={"question": "cotton clothing"})
                invalid_responses = [
                    client.post("/api/v1/chat", json={"question": "   "}),
                    client.post("/api/v1/chat", json={}),
                    client.post("/api/v1/chat", params={"question": "cotton clothing"}),
                ]

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), "A cotton shirt.")
        self.assertEqual([response.status_code for response in invalid_responses], [422, 422, 422])
        service.search_by_embedding.assert_awaited_once_with("cotton clothing")
        self.assertEqual(completion.await_args.kwargs["model"], "chat-model")
        self.assertIn("Cotton shirt", completion.await_args.kwargs["messages"][1]["content"])

    def test_endpoint_injects_embedding_service_into_repository(self):
        session = MagicMock(spec=AsyncSession)
        session.execute.return_value = MagicMock()
        product = SimpleNamespace(name="Item", description="Details", embedding=None)
        session.execute.return_value.scalars.return_value.all.return_value = [product]
        embedding_service = SimpleNamespace(embed_product=AsyncMock(return_value=[0.1] * 1536))

        async def override_session():
            yield session

        app = FastAPI()
        app.include_router(api_router)
        app.state.embedding_service = embedding_service
        app.dependency_overrides[get_db_session] = override_session

        with TestClient(app) as client:
            response = client.get("/api/v1/products/add-embedding")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(product.embedding, [0.1] * 1536)
        embedding_service.embed_product.assert_awaited_once_with(
            "name: Item description: Details"
        )
        session.commit.assert_awaited_once()


class EmbeddingProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_openai_request_uses_dimensions(self):
        requests = []

        def handle_request(request):
            requests.append(json.loads(request.content))
            return httpx.Response(
                200,
                json={
                    "object": "list",
                    "data": [{"object": "embedding", "embedding": [0.1, 0.2], "index": 0}],
                    "model": "test-model",
                    "usage": {"prompt_tokens": 1, "total_tokens": 1},
                },
            )

        http_client = httpx.AsyncClient(transport=httpx.MockTransport(handle_request))
        client = AsyncOpenAI(
            api_key="test", base_url="https://example.invalid/v1", http_client=http_client
        )
        try:
            service = OpenAiProductEmbeddingService(client, "test-model", 2)
            self.assertEqual(await service.embed_product("Item"), [0.1, 0.2])
            self.assertEqual(requests[0]["dimensions"], 2)
        finally:
            await client.close()

    async def test_empty_provider_response_is_not_a_zero_vector(self):
        service = OpenAiProductEmbeddingService(
            MagicMock(spec=AsyncOpenAI), "test-model", 2
        )
        with patch.object(service, "embed_texts", new_callable=AsyncMock) as embed_texts:
            embed_texts.return_value = SimpleNamespace(vectors=[])
            with self.assertRaisesRegex(ValueError, "returned no vectors"):
                await service.embed_product("Item")


if __name__ == "__main__":
    unittest.main()
