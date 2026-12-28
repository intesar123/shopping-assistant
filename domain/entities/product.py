# what is dataclasses module for? It automatically generates methods like __init__ and __repr__ for classes that store data.
from dataclasses import dataclass


@dataclass
class Product:
    id: int
    name: str
    description: str
    price: float
    isActive: bool
    embedding: list[float] | None = None
    