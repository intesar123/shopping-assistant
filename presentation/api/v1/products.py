# why APIRouter instead of FastAPI? APIRouter lets us group routes and include them in the main FastAPI app.
from fastapi import APIRouter

from presentation.dependencies.product_dependency import productServiceDep

app = APIRouter(
    prefix="/products",
    tags=["products"],
)


@app.get("/search")
def get_products():
    return ["Hello India", "Hello World"]


@app.get("/{product_id}")
async def get_product(product_id: int, product_service: productServiceDep):
    return await product_service.get_by_id(product_id)
