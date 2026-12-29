import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from sqlalchemy import create_engine, literal, select, update
from sqlalchemy.dialects import mssql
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
    from infrastructure.persistence.models.product_model import ProductModel, Vector
    from infrastructure.persistence.repositories.sql_product_repository import (
        SQLProductRepository,
    )


class ProductVectorTests(unittest.TestCase):
    def test_embedding_maps_to_nullable_sql_server_vector(self):
        column = ProductModel.__table__.c.embedding
        self.assertEqual(column.type.compile(dialect=mssql.dialect()), "VECTOR(1536)")
        self.assertTrue(column.nullable)

    def test_vector_and_null_round_trip(self):
        with create_engine("sqlite://").connect() as connection:
            for value in ([1.0, -2.5, 0.0], None):
                with self.subTest(value=value):
                    result = connection.execute(
                        select(literal(value, type_=Vector(3)))
                    ).scalar_one()
                    self.assertEqual(result, value)

    def test_vector_update_casts_parameters_for_sql_server(self):
        statement = update(ProductModel).values(embedding=[0.0] * 1536)
        sql = str(statement.compile(dialect=mssql.dialect()))
        self.assertIn("CAST(", sql)
        self.assertIn("AS NVARCHAR(MAX))", sql.upper())


class ProductEmbeddingTests(unittest.IsolatedAsyncioTestCase):
    async def test_embedding_search_orders_non_null_vectors_by_cosine_distance(self):
        session = MagicMock(spec=AsyncSession)
        products = [
            SimpleNamespace(
                id=1, name="Item", description="Details", price=12.0, isActive=True
            )
        ]
        session.execute.return_value = MagicMock()
        session.execute.return_value.scalars.return_value.all.return_value = products
        vector = [0.1] * 1536
        embedding_service = SimpleNamespace(embed_product=AsyncMock(return_value=vector))

        result = await SQLProductRepository(session, embedding_service).search_by_embedding(
            "find cloth"
        )

        embedding_service.embed_product.assert_awaited_once_with("find cloth")
        statement = session.execute.await_args.args[0]
        compiled = statement.compile(dialect=mssql.dialect())
        sql = str(compiled).upper()
        self.assertIn("PRODUCTS.EMBEDDING IS NOT NULL", sql)
        self.assertIn("ORDER BY VECTOR_DISTANCE('COSINE', PRODUCTS.EMBEDDING", sql)
        self.assertIn("AS NVARCHAR(MAX)) AS VECTOR(1536))", sql)
        self.assertNotIn("PRODUCTS.EMBEDDING =", sql)
        self.assertEqual(list(compiled.params.values()), [vector])
        processor = next(iter(compiled._bind_processors.values()))
        self.assertEqual(json.loads(processor(vector)), vector)
        self.assertEqual([(p.id, p.name, p.embedding) for p in result], [(1, "Item", None)])

    async def test_product_embeddings_are_generated_and_saved(self):
        session = MagicMock(spec=AsyncSession)
        products = [
            SimpleNamespace(name="Item", description="Description", embedding=None),
            SimpleNamespace(name="Other", description="Details", embedding=None),
        ]
        session.execute.return_value = MagicMock()
        session.execute.return_value.scalars.return_value.all.return_value = products
        embedding_service = SimpleNamespace(
            embed_product=AsyncMock(side_effect=[[0.1] * 1536, [0.2] * 1536])
        )

        await SQLProductRepository(session, embedding_service).add_embedding()

        self.assertEqual(products[0].embedding, [0.1] * 1536)
        self.assertEqual(products[1].embedding, [0.2] * 1536)
        self.assertEqual(embedding_service.embed_product.await_count, 2)
        session.commit.assert_awaited_once()

    async def test_embedding_failure_does_not_commit(self):
        session = MagicMock(spec=AsyncSession)
        session.execute.return_value = MagicMock()
        session.execute.return_value.scalars.return_value.all.return_value = [
            SimpleNamespace(name="Item", description="Description", embedding=None)
        ]
        embedding_service = SimpleNamespace(
            embed_product=AsyncMock(side_effect=ValueError("provider failure"))
        )

        with self.assertRaisesRegex(ValueError, "provider failure"):
            await SQLProductRepository(session, embedding_service).add_embedding()
        session.commit.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
