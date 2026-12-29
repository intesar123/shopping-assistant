# why APIRouter instead of FastAPI? APIRouter lets us group routes and include them in the main FastAPI app.
from fastapi import APIRouter

from presentation.dependencies.product_dependency import productServiceDep

app = APIRouter(
    prefix="/products",
    tags=["products"],
)


@app.get("/search")
async def get_products(query: str, product_service: productServiceDep):
    return await product_service.search(query)


@app.get("/get/{product_id}")
async def get_product(product_id: int, product_service: productServiceDep):
    return await product_service.get_by_id(product_id)

@app.get("/active")
async def get_active_products(product_service: productServiceDep):
    return await product_service.get_active()

@app.get("/add-embedding")
async def add_embedding(product_service: productServiceDep):
    await product_service.add_embedding()
    return {"status": "success"}

@app.get("/search-by-embedding")
async def search_by_embedding(search_text: str, product_service: productServiceDep):
    return await product_service.search_by_embedding(search_text)
