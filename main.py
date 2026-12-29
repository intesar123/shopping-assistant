from contextlib import AsyncExitStack, asynccontextmanager

from fastapi import FastAPI
from openai import AsyncOpenAI

from infrastructure.ai.product_embedding import OpenAiProductEmbeddingService
from infrastructure.persistence.config import Settings
from presentation.api.v1.api import api_router as api_v1_router

#from presentation.api.v1.products import app as products_app

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Perform any startup actions here
    settings = Settings()
    async with AsyncExitStack() as stack:
        client = AsyncOpenAI(
            api_key=settings.openai_api_key.get_secret_value(),
            base_url=settings.openai_base_url,
            timeout=settings.openai_timeout
        )
        stack.push_async_callback(client.close)
        app.state.embedding_service = OpenAiProductEmbeddingService(client, embedding_model=settings.openai_embedding_model, default_dimension=settings.openai_embedding_dimensions)

        chat_client = AsyncOpenAI(
            api_key=settings.openai_chat_key.get_secret_value(),
            base_url=settings.openai_chat_base_url,
            timeout=settings.openai_timeout,
        )
        stack.push_async_callback(chat_client.close)
        app.state.chat_client = chat_client
        yield
    # Perform any cleanup actions here

app = FastAPI(lifespan=lifespan)
app.include_router(api_v1_router)


#app.mount("/api/v1", products_app)

@app.get("/")       
def read_root():
    return {"message": "Hello World"}