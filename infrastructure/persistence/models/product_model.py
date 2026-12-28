import json

from sqlalchemy import Float, String, Text, Unicode, cast
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import UserDefinedType

from infrastructure.persistence.database import Base


PRODUCT_EMBEDDING_DIMENSIONS = 1536


class Vector(UserDefinedType[list[float]]):
    cache_ok = True

    def __init__(self, dimensions: int) -> None:
        self.dimensions = dimensions

    def get_col_spec(self, **kw: object) -> str:
        return f"VECTOR({self.dimensions})"

    def bind_expression(self, bindvalue):
        # ODBC may send long batched parameters as NTEXT, which VECTOR rejects.
        return cast(bindvalue, Unicode())

    def bind_processor(self, dialect):
        def process(value):
            return json.dumps(value) if value is not None else None

        return process

    def result_processor(self, dialect, coltype):
        def process(value):
            return json.loads(value) if value is not None else None

        return process


class ProductModel(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text)
    price: Mapped[float] = mapped_column(Float)
    isActive: Mapped[bool] = mapped_column(default=True)
    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(PRODUCT_EMBEDDING_DIMENSIONS), default=None
    )