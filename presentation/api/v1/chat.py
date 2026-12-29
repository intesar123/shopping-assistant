from typing import Annotated

from fastapi import APIRouter
from pydantic import BaseModel, StringConstraints

from application.services.chat_service import answer_question
from infrastructure.persistence.config import settings
from presentation.dependencies.product_dependency import (
    chatServiceDep,
    productServiceDep,
)

router = APIRouter()


class ChatRequest(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


@router.post("/chat")
async def chat(request: ChatRequest, product_service: productServiceDep, client: chatServiceDep):
    return await answer_question(
        question=request.question,
        product_service=product_service,
        client=client,
        model=settings.openai_chat_model,
    )
