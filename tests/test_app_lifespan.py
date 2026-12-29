import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from pydantic import SecretStr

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
        "OPENAI_CHAT_BASE_URL": "https://chat.example.invalid/v1",
        "OPENAI_CHAT_MODEL": "chat-model",
    },
):
    import main


class AppLifespanTests(unittest.IsolatedAsyncioTestCase):
    async def test_openai_client_uses_configured_base_url(self):
        settings = SimpleNamespace(
            openai_api_key=SecretStr("test"),
            openai_base_url="https://example.invalid/v1",
            openai_timeout=10,
            openai_embedding_model="test-model",
            openai_embedding_dimensions=1536,
            openai_chat_key=SecretStr("test-chat"),
            openai_chat_base_url="https://chat.example.invalid/v1",
            openai_chat_model="chat-model",
        )
        with patch.object(main, "Settings", return_value=settings), patch.object(
            main, "AsyncOpenAI"
        ) as client_factory:
            embedding_client = SimpleNamespace(close=AsyncMock())
            chat_client = SimpleNamespace(close=AsyncMock())
            client_factory.side_effect = [embedding_client, chat_client]
            app = FastAPI()
            async with main.lifespan(app):
                self.assertEqual(client_factory.call_count, 2)
                client_factory.assert_any_call(
                    api_key="test",
                    base_url="https://example.invalid/v1",
                    timeout=10,
                )
                client_factory.assert_any_call(
                    api_key="test-chat",
                    base_url="https://chat.example.invalid/v1",
                    timeout=10,
                )
                self.assertIs(app.state.chat_client, chat_client)
            embedding_client.close.assert_awaited_once()
            chat_client.close.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
